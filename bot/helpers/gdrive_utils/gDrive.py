import asyncio
import json
import logging
import os
import re
import time
import urllib.parse as urlparse
from functools import wraps
from mimetypes import guess_type
from urllib.parse import parse_qs

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from tenacity import *

from bot import LOGGER
from bot.core.messages import Messages
from bot.helpers.sql_helper import gDriveDB, idsDB
from bot.helpers.utils import humanbytes, time_formatter

# הפחתת רמת הלוגים של חבילות גוגל להימנעות מהצפה
logging.getLogger('googleapiclient.discovery').setLevel(logging.ERROR)
# Suppressed in __init__.py based on LOG_LEVEL
# logging.getLogger('google.auth').setLevel(logging.WARNING)
# logging.getLogger('googleapiclient').setLevel(logging.WARNING)


def async_to_sync(func):
    """מעטפת שממירה פונקציות של API גוגל מסינכרוניות לאסינכרוניות"""

    @wraps(func)
    async def wrapper(*args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: func(*args, **kwargs))

    return wrapper


class GoogleDrive:
    def __init__(self, user_id):
        self.__G_DRIVE_DIR_MIME_TYPE = 'application/vnd.google-apps.folder'
        self.__G_DRIVE_BASE_DOWNLOAD_URL = 'https://drive.google.com/uc?id={}&export=download'
        self.__G_DRIVE_DIR_BASE_DOWNLOAD_URL = 'https://drive.google.com/drive/folders/{}'
        self.__service = self.authorize(gDriveDB.search(user_id))
        self.__parent_id = idsDB.search_parent(user_id)
        self.transferred_size = 0
        self.current_upload_message = None

    def getIdFromUrl(self, link: str):
        """מחלץ את מזהה הקובץ/תיקייה מכתובת URL של Google Drive"""
        if not link:
            raise ValueError('URL ריק')

        if 'folders' in link or 'file' in link:
            regex = r'https://drive\.google\.com/(drive)?/?u?/?\d?/?(mobile)?/?(file)?(folders)?/?d?/([-\w]+)[?+]?/?(w+)?'
            res = re.search(regex, link)
            if res is None:
                raise IndexError('לא נמצא מזהה Google Drive בקישור.')
            return res.group(5)

        try:
            parsed = urlparse.urlparse(link)
            return parse_qs(parsed.query)['id'][0]
        except (KeyError, IndexError):
            raise IndexError('לא נמצא מזהה Google Drive בקישור.')

    @retry(
        wait=wait_exponential(multiplier=2, min=3, max=6),
        stop=stop_after_attempt(5),
        retry=retry_if_exception_type(HttpError),
        before=before_log(LOGGER, logging.DEBUG),
    )
    def getFilesByFolderId(self, folder_id):
        """מקבל את כל הקבצים בתיקייה מסוימת"""
        page_token = None
        q = f"'{folder_id}' in parents"
        files = []

        while True:
            response = (
                self.__service.files()
                .list(
                    supportsAllDrives=True,
                    includeTeamDriveItems=True,
                    q=q,
                    spaces='drive',
                    pageSize=200,
                    fields='nextPageToken, files(id, name, mimeType, size)',
                    pageToken=page_token,
                )
                .execute()
            )

            for file in response.get('files', []):
                files.append(file)

            page_token = response.get('nextPageToken', None)
            if page_token is None:
                break

        return files

    @retry(
        wait=wait_exponential(multiplier=2, min=3, max=6),
        stop=stop_after_attempt(5),
        retry=retry_if_exception_type(HttpError),
        before=before_log(LOGGER, logging.DEBUG),
    )
    def copyFile(self, file_id, dest_id):
        """מעתיק קובץ לתיקיית יעד"""
        body = {'parents': [dest_id]}
        try:
            res = (
                self.__service.files()
                .copy(supportsAllDrives=True, fileId=file_id, body=body)
                .execute()
            )
            return res
        except HttpError as err:
            if err.resp.get('content-type', '').startswith('application/json'):
                reason = json.loads(err.content).get('error').get('errors')[0].get('reason')
                if reason == 'dailyLimitExceeded':
                    raise IndexError('חריגה ממגבלת הקצב היומית')
                elif reason == 'userRateLimitExceeded':
                    raise IndexError('חריגה ממגבלת קצב משתמש')
                else:
                    raise err
            else:
                raise err

    def cloneFolder(self, name, local_path, folder_id, parent_id):
        """שכפול תיקייה מלאה כולל תיקיות משנה"""
        files = self.getFilesByFolderId(folder_id)
        new_id = None

        if len(files) == 0:
            return self.__parent_id

        for file in files:
            if file.get('mimeType') == self.__G_DRIVE_DIR_MIME_TYPE:
                # טיפול בתיקיות
                file_path = os.path.join(local_path, file.get('name'))
                current_dir_id = self.create_directory(file.get('name'))
                new_id = self.cloneFolder(
                    file.get('name'), file_path, file.get('id'), current_dir_id
                )
            else:
                # טיפול בקבצים
                try:
                    self.transferred_size += int(file.get('size') or 0)
                except (TypeError, ValueError):
                    pass
                try:
                    self.copyFile(file.get('id'), parent_id)
                    new_id = parent_id
                except Exception as err:
                    LOGGER.error(f'שגיאה בהעתקת קובץ: {str(err)}')
                    return err

        return new_id

    @retry(
        wait=wait_exponential(multiplier=2, min=3, max=6),
        stop=stop_after_attempt(5),
        retry=retry_if_exception_type(HttpError),
        before=before_log(LOGGER, logging.DEBUG),
    )
    def create_directory(self, directory_name):
        """יוצר תיקייה חדשה ב-Google Drive"""
        file_metadata = {
            'name': directory_name,
            'mimeType': self.__G_DRIVE_DIR_MIME_TYPE,
            'parents': [self.__parent_id],
        }

        file = self.__service.files().create(supportsAllDrives=True, body=file_metadata).execute()

        file_id = file.get('id')
        return file_id

    async def clone(self, link):
        """פונקציה אסינכרונית לשכפול קבצים/תיקיות מ-Google Drive"""
        self.transferred_size = 0

        try:
            file_id = self.getIdFromUrl(link)
        except (IndexError, KeyError, ValueError) as e:
            LOGGER.error(f'שגיאה בקישור Google Drive: {str(e)}')
            return Messages.INVALID_GDRIVE_URL

        try:
            meta = await self._get_file_metadata(file_id)

            if meta.get('mimeType') == self.__G_DRIVE_DIR_MIME_TYPE:
                # טיפול בתיקיות
                dir_id = self.create_directory(meta.get('name'))
                result = await self._clone_folder_async(
                    meta.get('name'), meta.get('name'), meta.get('id'), dir_id
                )
                return Messages.COPIED_SUCCESSFULLY.format(
                    meta.get('name'),
                    self.__G_DRIVE_DIR_BASE_DOWNLOAD_URL.format(dir_id),
                    humanbytes(self.transferred_size),
                )
            else:
                # טיפול בקבצים בודדים
                file = await self._copy_file_async(meta.get('id'), self.__parent_id)
                return Messages.COPIED_SUCCESSFULLY.format(
                    file.get('name'),
                    self.__G_DRIVE_BASE_DOWNLOAD_URL.format(file.get('id')),
                    humanbytes(int(meta.get('size') or 0)),
                )
        except Exception as err:
            if isinstance(err, RetryError):
                LOGGER.info(f'סה״כ ניסיונות: {err.last_attempt.attempt_number}')
                err = err.last_attempt.exception()
            err_msg = str(err).replace('>', '').replace('<', '')
            LOGGER.error(f'שגיאה בשכפול: {err_msg}')
            return f'**שגיאה:** ```{err_msg}```'

    async def _get_file_metadata(self, file_id):
        """מקבל מטא-דאטה של קובץ באופן אסינכרוני"""

        @async_to_sync
        def _get_metadata():
            return (
                self.__service.files()
                .get(supportsAllDrives=True, fileId=file_id, fields='name,id,mimeType,size')
                .execute()
            )

        return await _get_metadata()

    async def _copy_file_async(self, file_id, parent_id):
        """מעתיק קובץ באופן אסינכרוני"""

        @async_to_sync
        def _copy():
            return self.copyFile(file_id, parent_id)

        return await _copy()

    async def _clone_folder_async(self, name, local_path, folder_id, parent_id):
        """גרסה אסינכרונית לשכפול תיקיות"""

        @async_to_sync
        def _clone():
            return self.cloneFolder(name, local_path, folder_id, parent_id)

        return await _clone()

    async def upload_file(
        self,
        file_path: str,
        mimeType: str | None = None,
        message=None,
        display_name: str | None = None,
    ) -> str:
        """
        מעלה קובץ ל-Google Drive עם עדכוני התקדמות בזמן אמת

        Args:
            file_path: נתיב מלא לקובץ המקומי להעלאה
            mimeType: סוג MIME של הקובץ (אופציונלי, יזוהה אוטומטית אם לא צוין)
            message: הודעת טלגרם לעדכון התקדמות (אופציונלי)
            display_name: השם שיוצג ב-Google Drive (אופציונלי, ברירת מחדל: שם הקובץ המקומי)

        Returns:
            הודעת הצלחה עם פרטי הקובץ או הודעת שגיאה
        """
        if not os.path.exists(file_path):
            return f'**שגיאה:** הקובץ {file_path} לא נמצא'

        class UploadTracker:
            def __init__(self, filename, filesize):
                self.filename = filename
                self.filesize = filesize
                self.last_update_time = 0
                self.start_time = time.time()
                self.last_progress = 0

            async def update_message(self, progress):
                now = time.time()
                # עדכון לא יותר מפעם ב-3 שניות
                if now - self.last_update_time < 3:
                    return

                self.last_update_time = now
                elapsed_time = now - self.start_time

                if progress > 0:
                    uploaded_size = self.filesize * (progress / 100)
                    speed = uploaded_size / elapsed_time if elapsed_time > 0 else 0
                    eta = (self.filesize - uploaded_size) / speed if speed > 0 else 0
                    progress_bar = '█' * int(progress / 10) + '░' * (10 - int(progress / 10))

                    progress_message = (
                        f'**⬆️ מעלה ל-Google Drive...**\n'
                        f'**קובץ:** `{self.filename}`\n'
                        f'**גודל:** `{humanbytes(uploaded_size)}` / `{humanbytes(self.filesize)}`\n'
                        f'**מהירות:** `{humanbytes(speed)}/s`\n'
                        f'**זמן נותר:** `{time_formatter(int(eta))}`\n'
                        f'**התקדמות:** `{int(progress)}%`\n'
                        f'`[{progress_bar}]`'
                    )

                    if message:
                        try:
                            await message.edit(progress_message)
                        except Exception as e:
                            LOGGER.warning(f'שגיאה בעדכון הודעת התקדמות: {e}')

        # אתחול מעקב התקדמות
        # אם סופק display_name, השתמש בו; אחרת השתמש בשם הקובץ המקומי
        filename = display_name if display_name else os.path.basename(file_path)
        filesize = os.path.getsize(file_path)
        tracker = UploadTracker(filename, filesize)

        @async_to_sync
        def _upload():
            mime_type = mimeType if mimeType else guess_type(file_path)[0]
            mime_type = mime_type if mime_type else 'text/plain'

            # השתמש בchunksize קטן יותר לעדכונים תכופים יותר
            media_body = MediaFileUpload(
                file_path,
                mimetype=mime_type,
                chunksize=10 * 1024 * 1024,  # 10MB chunks
                resumable=True,
            )

            body = {
                'name': filename,
                'description': 'הועלה באמצעות טלגרם בוט',
                'mimeType': mime_type,
                'parents': [self.__parent_id],
            }

            LOGGER.info(f'מעלה: {file_path}')

            # יצירת בקשת העלאה
            request = self.__service.files().create(
                body=body, media_body=media_body, fields='id', supportsAllDrives=True
            )

            response = None
            progress = 0

            # עדכון התקדמות בבלוקים
            while response is None:
                status, response = request.next_chunk()
                if status:
                    new_progress = int(status.progress() * 100)
                    if new_progress != progress:
                        progress = new_progress
                        # שמירת ערך ההתקדמות כדי שהלולאה האסינכרונית תוכל לגשת אליו
                        self.upload_progress = progress

            file_id = response.get('id')
            return file_id

        # התחלת תהליך העלאה במקביל
        upload_task = asyncio.create_task(_upload())

        # בקרה על עדכוני התקדמות במקביל להעלאה
        if message:
            self.upload_progress = 0
            while not upload_task.done():
                await tracker.update_message(self.upload_progress)
                await asyncio.sleep(1)

        try:
            # המתנה להשלמת ההעלאה
            file_id = await upload_task

            # הכנת הודעת סיכום
            result = Messages.UPLOADED_SUCCESSFULLY.format(
                filename,
                self.__G_DRIVE_BASE_DOWNLOAD_URL.format(file_id),
                file_id,
                humanbytes(filesize),
            )

            return result

        except HttpError as err:
            if err.resp.get('content-type', '').startswith('application/json'):
                reason = json.loads(err.content).get('error').get('errors')[0].get('reason')
                if reason in ('userRateLimitExceeded', 'dailyLimitExceeded'):
                    return Messages.RATE_LIMIT_EXCEEDED_MESSAGE
                else:
                    return f'**שגיאה:** {reason}'
            return f'**שגיאה:** ```{str(err).replace(">", "").replace("<", "")}```'

        except Exception as e:
            LOGGER.error(f'שגיאה בהעלאה: {str(e)}')
            return f'**שגיאה:** ```{str(e)}```'

    async def checkFolderLink(self, link: str):
        """בודק אם הקישור הוא לתיקייה תקפה"""
        try:
            file_id = self.getIdFromUrl(link)
        except (IndexError, KeyError, ValueError):
            return False, Messages.INVALID_GDRIVE_URL

        @async_to_sync
        def _check():
            try:
                file = (
                    self.__service.files()
                    .get(supportsAllDrives=True, fileId=file_id, fields='mimeType')
                    .execute()
                )

                if str(file.get('mimeType')) == self.__G_DRIVE_DIR_MIME_TYPE:
                    return True, file_id
                else:
                    return False, Messages.NOT_FOLDER_LINK
            except HttpError as err:
                if err.resp.get('content-type', '').startswith('application/json'):
                    reason = json.loads(err.content).get('error').get('errors')[0].get('reason')
                    if 'notFound' in reason:
                        return False, Messages.FILE_NOT_FOUND_MESSAGE.format(file_id)
                    else:
                        return (
                            False,
                            f'**שגיאה:** ```{str(err).replace(">", "").replace("<", "")}```',
                        )
                return False, f'**שגיאה:** ```{str(err)}```'

        return await _check()

    async def delete_file(self, link: str):
        """מוחק קובץ/תיקייה מ-Google Drive"""
        try:
            file_id = self.getIdFromUrl(link)
        except (IndexError, KeyError, ValueError):
            return Messages.INVALID_GDRIVE_URL

        @async_to_sync
        def _delete():
            try:
                self.__service.files().delete(fileId=file_id, supportsAllDrives=True).execute()
                return {'success': True, 'message': Messages.DELETED_SUCCESSFULLY.format(file_id)}
            except HttpError as err:
                if err.resp.get('content-type', '').startswith('application/json'):
                    reason = json.loads(err.content).get('error').get('errors')[0].get('reason')
                    if 'notFound' in reason:
                        return {
                            'success': False,
                            'message': Messages.FILE_NOT_FOUND_MESSAGE.format(file_id),
                        }
                    elif 'insufficientFilePermissions' in reason:
                        return {
                            'success': False,
                            'message': Messages.INSUFFICIENT_PERMISSONS.format(file_id),
                        }
                    else:
                        return {
                            'success': False,
                            'message': f'**שגיאה:** ```{str(err).replace(">", "").replace("<", "")}```',
                        }
                return {'success': False, 'message': f'**שגיאה:** ```{str(err)}```'}

        result = await _delete()
        return result.get('message')

    async def emptyTrash(self):
        """מרוקן את סל המחזור ב-Google Drive"""

        @async_to_sync
        def _empty_trash():
            try:
                self.__service.files().emptyTrash().execute()
                return {'success': True, 'message': Messages.EMPTY_TRASH}
            except HttpError as err:
                return {
                    'success': False,
                    'message': f'**שגיאה:** ```{str(err).replace(">", "").replace("<", "")}```',
                }

        result = await _empty_trash()
        return result.get('message')

    def authorize(self, creds):
        """יוצר ומתאים שירות Google Drive API"""
        return build('drive', 'v3', credentials=creds, cache_discovery=False)
