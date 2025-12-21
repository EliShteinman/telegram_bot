import asyncio
import html
import mimetypes  # הוספת ספריה לזיהוי סוגי קבצים
import os
import uuid
from datetime import datetime
from time import time

from pyrogram import Client, filters
from pyrogram.errors import FloodWait, RPCError
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from bot import DOWNLOAD_DIRECTORY
from bot.controllers.download_controller import DownloadController
from bot.core.constants import BotCommands
from bot.core.context import get_user_lang
from bot.core.formatting import humanbytes, time_formatter
from bot.core.logger import LOGGER
from bot.core.messages import Messages
from bot.core.progress import calculate_percentage, calculate_speed_and_eta, create_progress_bar
from bot.core.validators import safe_filename
from bot.helpers.sql_helper import SESSION
from bot.plugins.filters import CustomFilters
from bot.repositories.parent_folder_repository import ParentFolderRepository
from bot.services.downloaders import DownloadManager, HttpDownloader, YoutubeDownloader
from bot.services.downloaders.youtube_downloader import get_youtube_formats


def _get_controller() -> DownloadController:
    """Factory function to create DownloadController instance."""
    parent_repo = ParentFolderRepository(SESSION)
    return DownloadController(parent_repo=parent_repo)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.text
    & (filters.command(BotCommands.Download) | filters.regex('^(ht|f)tp*'))
    & CustomFilters.auth_users
)
async def _download(client, message):
    """טיפול בהורדת קבצים מקישורים ישירים"""
    user_id = message.from_user.id
    lang = get_user_lang(user_id)

    if not message.media:
        sent_message = await message.reply_text(Messages.checking_link(lang=lang), quote=True)
        link = message.command[1] if message.command else message.text
        if 'drive.google.com' in link:
            await sent_message.edit(Messages.cloning(link, lang=lang))
            LOGGER.info(f'Copy:{user_id}: {link}')
            controller = _get_controller()
            msg = await controller.handle_clone(user_id, link)
            await sent_message.edit(msg)
        # הוספת בדיקה לקישורי יוטיוב והעברתם לפונקציה המתאימה
        elif 'youtube.com' in link or 'youtu.be' in link:
            LOGGER.info(f'YouTube:{user_id}: {link}')
            # במקום לנסות להוריד ישירות, מעבירים לפונקציית ytdl
            await _ytdl(client, message)
            return
        else:
            try:
                if '|' in link:
                    link, filename = link.split('|')
                    link = link.strip()
                    filename = safe_filename(filename.strip())
                    dl_path = os.path.join(DOWNLOAD_DIRECTORY, filename)
                else:
                    link = link.strip()
                    filename = safe_filename(os.path.basename(link))
                    dl_path = str(DOWNLOAD_DIRECTORY)

                LOGGER.info(f'Download:{user_id}: {link}')
                await sent_message.edit(Messages.downloading(link, lang=lang))

                # Create download manager with available downloaders
                download_manager = DownloadManager(
                    [
                        HttpDownloader(),
                    ]
                )

                # Execute download
                download_result = await download_manager.download(link, dl_path)

                if download_result.success:
                    file_path = str(download_result.file_path)
                    display_name = download_result.display_name or os.path.basename(file_path)
                    file_size = await asyncio.to_thread(os.path.getsize, file_path)
                    await sent_message.edit(
                        Messages.downloaded_successfully(
                            display_name, humanbytes(file_size), lang=lang
                        )
                    )

                    # זיהוי סוג הקובץ על פי הסיומת
                    mime_type = mimetypes.guess_type(file_path)[0]
                    if mime_type is None:
                        # אם לא זוהה סוג, ננסה לזהות לפי סיומת הקובץ
                        ext = os.path.splitext(file_path)[1].lower()
                        if ext in ['.mp4', '.avi', '.mkv', '.mov']:
                            mime_type = 'video/mp4'
                        elif ext in ['.mp3', '.wav', '.ogg']:
                            mime_type = 'audio/mpeg'
                        elif ext in ['.jpg', '.jpeg', '.png']:
                            mime_type = 'image/jpeg' if ext in ['.jpg', '.jpeg'] else 'image/png'
                        elif ext in ['.pdf']:
                            mime_type = 'application/pdf'
                        else:
                            mime_type = 'application/octet-stream'  # ברירת מחדל בינארית

                    # העלאה ל-Google Drive עם עדכוני התקדמות (using display_name)
                    controller = _get_controller()
                    msg = await controller.handle_upload(
                        user_id, file_path, display_name, mime_type, sent_message
                    )
                    await sent_message.edit(msg)

                    # Delete file after successful upload
                    LOGGER.info(f'Deleting temporary file: {file_path}')
                    await asyncio.to_thread(os.remove, file_path)
                else:
                    error_msg = download_result.error_message or 'Unknown error'
                    await sent_message.edit(Messages.download_error(error_msg, link, lang=lang))
            except FloodWait as e:
                await sent_message.edit(Messages.rate_limit_wait(e.value, lang=lang))
                await asyncio.sleep(e.value)
            except Exception as e:
                LOGGER.error(f'Download error: {e}')
                await sent_message.edit(Messages.unexpected_error(html.escape(str(e)), lang=lang))


@Client.on_message(
    filters.private
    & filters.incoming
    & (filters.document | filters.audio | filters.video | filters.photo)
    & CustomFilters.auth_users
)
async def _telegram_file(client: Client, message) -> None:
    """
    טיפול בקבצים שנשלחים ישירות בטלגרם

    פתרון race condition: משתמש ב-UUID לשמות קבצים מקומיים ייחודיים,
    תוך שמירת שם התצוגה המקורי ל-Google Drive
    """
    user_id: int = message.from_user.id
    lang = get_user_lang(user_id)

    LOGGER.debug(f'_telegram_file called: user_id={user_id}, message_id={message.id}')
    sent_message = await message.reply_text(Messages.checking_file(lang=lang), quote=True)

    try:
        # בדיקת סוג הקובץ וזיהוי סוג המדיה
        media_type = 'File'  # ברירת מחדל
        if message.document:
            file = message.document
            media_type = 'Document'
        elif message.video:
            file = message.video
            media_type = 'Video'
        elif message.audio:
            file = message.audio
            media_type = 'Audio'
        elif message.photo:
            file = message.photo[-1]  # בחר בתמונה באיכות הגבוהה ביותר
            media_type = 'Photo'
            # צילום אין לו תמיד file_name, נוסיף אחד אם חסר
            if not hasattr(file, 'file_name') or not file.file_name:
                file.file_name = None
            if not hasattr(file, 'mime_type') or not file.mime_type:
                file.mime_type = 'image/jpeg'
        else:
            await sent_message.edit(Messages.unsupported_file_type(lang=lang))
            return

        # DEBUG: Log raw file attributes from Telegram API
        raw_filename = getattr(file, 'file_name', None)
        raw_mime = getattr(file, 'mime_type', None)
        raw_size = getattr(file, 'file_size', 0)
        LOGGER.debug(
            f'Incoming Telegram File:\n'
            f'Name: {raw_filename}\n'
            f'Size: {humanbytes(raw_size)} ({raw_size} bytes)\n'
            f'ID: {file.file_id}\n'
            f'Mime: {raw_mime if raw_mime else "N/A"}\n'
            f'Type: {media_type}'
        )

        # עדכון לגבי הקובץ שמתקבל
        try:
            file_size = file.file_size
        except AttributeError:
            file_size = 0

        # שמירת שם התצוגה המקורי - NEVER use defaults here
        original_filename = getattr(file, 'file_name', None)

        # Display temporary name in UI (will be replaced with final name later)
        display_temp_name = original_filename if original_filename else f'{media_type}-{user_id}'
        await sent_message.edit(
            Messages.download_tg_file(
                display_temp_name,
                humanbytes(file_size),
                getattr(file, 'mime_type', 'unknown/type'),
                lang=lang,
            )
        )
        LOGGER.info(f'Download:{user_id}: {file.file_id}')

        # בדיקה אם שם הקובץ חסר או לא משמעותי
        # Telegram לפעמים מחזיר "Default_Name" או שמות כלליים דומים
        is_meaningful_name = False
        if original_filename and original_filename.strip():
            filename_lower = original_filename.lower().strip()
            # Check for generic patterns (case-insensitive, partial matches)
            is_generic = (
                'default' in filename_lower
                or 'index' in filename_lower  # Common auto-generated name
                or filename_lower in ('file', 'unnamed', 'untitled', 'document')
                or filename_lower.startswith('file_')
                or filename_lower.startswith('doc_')
            )
            is_meaningful_name = not is_generic
            if is_generic:
                LOGGER.debug(f'Detected generic filename: {repr(original_filename)}')
        else:
            LOGGER.debug('Filename is None or empty')

        if not is_meaningful_name:
            # יצירת שם דינמי מבוסס timestamp וסוג מדיה (עם מיקרו-שניות למניעת התנגשויות)
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S-%f')

            # קביעת סיומת קובץ לפי MIME type
            mime_type = getattr(file, 'mime_type', '')
            if media_type == 'Photo':
                ext = '.jpg'
            elif media_type == 'Video':
                ext = '.mp4' if 'mp4' in mime_type else '.mkv'
            elif media_type == 'Audio':
                ext = '.mp3' if 'mpeg' in mime_type else '.m4a'
            else:
                # נסה לזהות מה-MIME type
                ext_guess = mimetypes.guess_extension(mime_type) if mime_type else None
                ext = ext_guess if ext_guess else '.bin'  # ברירת מחדל אם לא הצלחנו לזהות

            original_filename = f'{media_type}_{timestamp}_{user_id}{ext}'
            LOGGER.info(f'Generated dynamic filename for user {user_id}: {original_filename}')

        # Ensure original_filename is never None at this point
        if not original_filename:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S-%f')
            original_filename = f'{media_type}_{timestamp}_{user_id}.bin'

        # יצירת שם קובץ ייחודי מקומי כדי למנוע התנגשויות (race conditions)
        file_extension = os.path.splitext(original_filename)[1] or ''
        unique_local_filename = f'{uuid.uuid4().hex}{file_extension}'
        LOGGER.debug(
            f'Filename mapping: local={unique_local_filename}, display={original_filename}'
        )

        # יצירת משתנים לעדכוני התקדמות
        start_time = time()
        last_update_time = time()

        # הוספת מידע על התקדמות הורדה מטלגרם
        async def progress_callback(current, total):
            nonlocal last_update_time  # שימוש במשתנה החיצוני

            now = time()
            # עדכון לא יותר מפעם ב-5 שניות
            if now - last_update_time < 5:
                return

            last_update_time = now

            if total > 0:
                percentage = calculate_percentage(current, total)
                progress_bar = create_progress_bar(percentage)
                speed, eta = calculate_speed_and_eta(current, total, start_time, now)

                # DEBUG: Log progress attempt
                LOGGER.debug(
                    f'Telegram download progress: {percentage}% '
                    f'({humanbytes(current)}/{humanbytes(total)}) '
                    f'Speed: {humanbytes(speed)}/s, ETA: {time_formatter(int(eta))}'
                )

                try:
                    await sent_message.edit(
                        Messages.download_progress_telegram(
                            filename=original_filename,
                            current_size=humanbytes(current),
                            total_size=humanbytes(total),
                            speed=humanbytes(speed),
                            eta=time_formatter(int(eta)),
                            percent=str(percentage),
                            progress_bar=progress_bar,
                            lang=lang,
                        )
                    )
                    LOGGER.debug('Telegram download UI update successful')
                except Exception as e:
                    LOGGER.error(f'Error updating Telegram download progress: {e}', exc_info=True)

        # הורדת הקובץ מטלגרם עם שם מקומי ייחודי
        LOGGER.info(
            f'Starting download for user {user_id}: {original_filename} ({humanbytes(file_size)})'
        )
        file_path = await message.download(
            file_name=os.path.join(DOWNLOAD_DIRECTORY, unique_local_filename),
            progress=progress_callback,
        )
        LOGGER.info(f'Download completed: {file_path}')

        file_size = await asyncio.to_thread(os.path.getsize, file_path)
        await sent_message.edit(
            Messages.downloaded_successfully(original_filename, humanbytes(file_size), lang=lang)
        )

        # העלאה ל-Google Drive עם שם התצוגה המקורי
        LOGGER.info(f'Starting Google Drive upload for user {user_id}: {original_filename}')
        controller = _get_controller()
        msg = await controller.handle_upload(
            user_id,
            file_path,
            original_filename,
            getattr(file, 'mime_type', None),
            sent_message,
        )
        await sent_message.edit(msg)
        LOGGER.info(f'Upload completed successfully for user {user_id}: {original_filename}')

        # מחיקת הקובץ המקומי
        LOGGER.debug(f'Deleting local file: {file_path}')
        await asyncio.to_thread(os.remove, file_path)
        LOGGER.debug(f'Local file deleted: {file_path}')

    except FloodWait as e:
        LOGGER.warning(
            f'FloodWait encountered for user {user_id}: waiting {e.value} seconds',
            extra={'user_id': user_id, 'wait_time': e.value},
        )
        await sent_message.edit(Messages.rate_limit_wait(e.value, lang=lang))
        await asyncio.sleep(e.value)
    except RPCError as e:
        LOGGER.error(
            f'RPC error for user {user_id}: {e}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(e).__name__},
        )
        await sent_message.edit(Messages.went_wrong(lang=lang))
    except Exception as e:
        LOGGER.error(
            f'Unexpected error in _telegram_file for user {user_id}: {e}',
            exc_info=True,
            extra={
                'user_id': user_id,
                'filename': original_filename if 'original_filename' in locals() else 'unknown',
            },
        )
        await sent_message.edit(Messages.generic_error(html.escape(str(e)), lang=lang))


@Client.on_message(
    filters.incoming
    & filters.private
    & filters.command(BotCommands.YtDl)
    & CustomFilters.auth_users
)
async def _ytdl(client, message):
    """הורדת סרטונים מיוטיוב ומקורות דומים"""
    user_id = message.from_user.id
    lang = get_user_lang(user_id)

    if len(message.command) > 1 or ('youtu' in message.text):
        # קבל את הקישור מהפקודה או מהטקסט עצמו
        if len(message.command) > 1:
            link = message.command[1]
        else:
            # חילוץ הקישור מהטקסט המלא
            words = message.text.split()
            for word in words:
                if 'youtu' in word:
                    link = word
                    break
            else:
                await message.reply_text(Messages.provide_ytdl_link(lang=lang), quote=True)
                return

        sent_message = await message.reply_text(Messages.checking_link(lang=lang), quote=True)

        try:
            # קבל את הפורמטים הזמינים ללא הורדה
            formats = await get_youtube_formats(link, sent_message)
            if not formats:
                await sent_message.edit(Messages.youtube_info_failed(lang=lang))
                return

            # בנה תפריט פורמטים
            video_formats = []
            audio_formats = []

            # מיין פורמטים לפי סוג
            for fmt in formats:
                if fmt.get('vcodec') != 'none' and fmt.get('acodec') != 'none':
                    # פורמט וידאו מלא (וידאו+אודיו)
                    resolution = fmt.get('resolution', 'unknown')
                    ext = fmt.get('ext', 'mp4')
                    size = fmt.get('filesize_approx', 0) or fmt.get('filesize', 0)
                    format_id = fmt.get('format_id', '')

                    if size > 0:
                        size_str = humanbytes(size)
                        video_formats.append(
                            {
                                'format_id': format_id,
                                'text': f'📹 {resolution} ({ext}) - {size_str}',
                                'resolution': resolution,
                                'size': size,
                            }
                        )

                elif fmt.get('acodec') != 'none' and fmt.get('vcodec') == 'none':
                    # פורמט אודיו בלבד
                    ext = fmt.get('ext', 'mp3')
                    size = fmt.get('filesize_approx', 0) or fmt.get('filesize', 0)
                    format_id = fmt.get('format_id', '')
                    abr = fmt.get('abr', 0)

                    if size > 0:
                        size_str = humanbytes(size)
                        audio_formats.append(
                            {
                                'format_id': format_id,
                                'text': f'🎵 {abr}kbps ({ext}) - {size_str}',
                                'abr': abr,
                                'size': size,
                            }
                        )

            # מיין את הפורמטים לפי רזולוציה/איכות
            video_formats = sorted(video_formats, key=lambda x: x['size'], reverse=True)[
                :4
            ]  # 4 איכויות וידאו גבוהות ביותר
            audio_formats = sorted(audio_formats, key=lambda x: x['size'], reverse=True)[
                :2
            ]  # 2 איכויות אודיו גבוהות ביותר

            # יצירת כפתורים
            keyboard = []

            # כפתורי וידאו
            for fmt in video_formats:
                keyboard.append(
                    [
                        InlineKeyboardButton(
                            text=fmt['text'],
                            callback_data=f'ytdl_{user_id}_{fmt["format_id"]}_{message.id}',
                        )
                    ]
                )

            # כפתורי שמע
            for fmt in audio_formats:
                keyboard.append(
                    [
                        InlineKeyboardButton(
                            text=fmt['text'],
                            callback_data=f'ytdl_audio_{user_id}_{fmt["format_id"]}_{message.id}',
                        )
                    ]
                )

            # כפתור המיטבי אוטומטית
            keyboard.append(
                [
                    InlineKeyboardButton(
                        text=Messages.best_quality_auto(lang=lang),
                        callback_data=f'ytdl_best_{user_id}_best_{message.id}',
                    )
                ]
            )

            # הוסף כפתור ביטול
            keyboard.append(
                [
                    InlineKeyboardButton(
                        text=Messages.cancel_button(lang=lang),
                        callback_data=f'ytdl_cancel_{user_id}_{message.id}',
                    )
                ]
            )

            # עדכון ההודעה עם כפתורים
            await sent_message.edit(
                Messages.video_found(
                    formats[0].get('title', 'N/A'),
                    time_formatter(formats[0].get('duration', 0)),
                    lang=lang,
                ),
                reply_markup=InlineKeyboardMarkup(keyboard),
            )

        except Exception as e:
            LOGGER.error(f'Error fetching YouTube video info: {e}')
            await sent_message.edit(Messages.generic_error(str(e), lang=lang))
    else:
        await message.reply_text(Messages.provide_ytdl_link(lang=lang), quote=True)


# טיפול בלחיצות על כפתורים
@Client.on_callback_query(filters.regex(r'^ytdl_'))
async def youtube_callback(client, callback_query: CallbackQuery):
    callback_data = (
        callback_query.data.decode('utf-8')
        if isinstance(callback_query.data, bytes)
        else callback_query.data
    )
    data = callback_data.split('_')

    # בדיקה אם זה כפתור מיוחד
    if data[1] in ['best', 'audio', 'cancel']:
        cb_type = data[1]
        user_id = int(data[2])
        format_id: str = 'best' if cb_type == 'best' else data[3] if len(data) > 3 else 'best'
    else:  # פורמט רגיל
        cb_type = 'normal'
        user_id = int(data[1])
        format_id = data[2] if len(data) > 2 else 'best'

    # Get user language early for error messages
    lang = get_user_lang(user_id)

    # בדיקה שהמשתמש הוא מי שהתחיל את ההורדה
    if callback_query.from_user.id != user_id:
        await callback_query.answer(Messages.not_your_video(lang=lang), show_alert=True)
        return

    # בדיקה אם זה ביטול
    if cb_type == 'cancel':
        await callback_query.message.edit(Messages.download_cancelled(lang=lang))
        await callback_query.answer(Messages.request_cancelled(lang=lang))
        return

    # מצב שמע בלבד
    audio_only = cb_type == 'audio'

    # עדכון הודעה
    await callback_query.message.edit(
        Messages.starting_download_format(
            Messages.format_type_audio(lang=lang)
            if audio_only
            else Messages.format_type_video(lang=lang),
            lang=lang,
        )
    )

    # הורדת הסרטון בפורמט הנבחר
    try:
        # חילוץ הקישור מההודעה
        full_text = callback_query.message.text
        reply_to = callback_query.message.reply_to_message

        if 'נמצא סרטון' in full_text:
            # נסה למצוא את הקישור בהודעת המקור
            if reply_to and reply_to.text:
                words = reply_to.text.split()
                link = None
                for word in words:
                    if 'youtu' in word:
                        link = word
                        break
                if not link and len(words) > 1:
                    link = words[1]  # אם לא מצאנו קישור יוטיוב, קח את המילה השנייה כברירת מחדל
            else:
                # אם אין הודעת מקור, נצטרך להתמודד עם זה
                await callback_query.message.edit(Messages.youtube_link_not_found(lang=lang))
                return
        else:
            link = callback_query.message.reply_to_message.text.split(' ')[1]

        LOGGER.info(f'Downloading YouTube in format {format_id} (audio only: {audio_only})')

        # יצירת משתנים לעדכוני התקדמות
        start_time = time()
        last_update_time = time()

        # פונקציית callback לעדכוני התקדמות
        async def youtube_progress_callback(current, total):
            nonlocal last_update_time

            now = time()
            # עדכון לא יותר מפעם ב-5 שניות
            if now - last_update_time < 5:
                return

            last_update_time = now

            if total > 0:
                percentage = calculate_percentage(current, total)
                progress_bar = create_progress_bar(percentage)
                speed, eta = calculate_speed_and_eta(current, total, start_time, now)

                # DEBUG: Log calculated progress stats
                LOGGER.debug(
                    f'YouTube download progress: {percentage}% '
                    f'({humanbytes(current)}/{humanbytes(total)}) '
                    f'Speed: {humanbytes(speed)}/s, ETA: {time_formatter(int(eta))}'
                )

                format_type = (
                    Messages.format_type_audio(lang=lang)
                    if audio_only
                    else Messages.format_type_video(lang=lang)
                )

                try:
                    await callback_query.message.edit(
                        Messages.download_progress_youtube(
                            format_type=format_type,
                            current_size=humanbytes(current),
                            total_size=humanbytes(total),
                            speed=humanbytes(speed),
                            eta=time_formatter(int(eta)),
                            percent=str(percentage),
                            progress_bar=progress_bar,
                            lang=lang,
                        )
                    )
                    LOGGER.debug('YouTube download UI update successful')
                except Exception as e:
                    LOGGER.warning(f'Error updating YouTube download progress: {e}')

        # הורדת הסרטון עם הפורמט שנבחר
        youtube_downloader = YoutubeDownloader(download_dir=str(DOWNLOAD_DIRECTORY))
        download_result = await youtube_downloader.download(
            url=str(link) if link else '',
            destination=str(DOWNLOAD_DIRECTORY),
            progress_callback=youtube_progress_callback,
            audio_only=audio_only,
            format_id=format_id,
        )

        if download_result.success:
            file_path = str(download_result.file_path)
            display_name = download_result.display_name or os.path.basename(file_path)

            # העלה לגוגל דרייב (using display_name)
            mime_type = 'audio/mpeg' if audio_only else 'video/mp4'
            controller = _get_controller()
            msg = await controller.handle_upload(
                user_id, file_path, display_name, mime_type, callback_query.message
            )
            await callback_query.message.edit(msg)

            # Delete local file
            await asyncio.to_thread(os.remove, file_path)
            LOGGER.info(f'Deleted temporary file: {file_path}')
        else:
            error_msg = download_result.error_message or 'Unknown error'
            await callback_query.message.edit(Messages.youtube_download_error(error_msg, lang=lang))

    except Exception as e:
        LOGGER.error(f'YouTube download error: {e}')
        await callback_query.message.edit(Messages.youtube_download_error(str(e), lang=lang))
