import asyncio
import concurrent.futures
import glob
import logging
import os
import threading
import time
from urllib.error import HTTPError

import wget
import yt_dlp
from pySmartDL import SmartDL
from yt_dlp.utils import DownloadError

from bot import DOWNLOAD_DIRECTORY
from bot.core.formatting import humanbytes, time_formatter
from bot.core.validators import safe_filename

LOGGER = logging.getLogger(__name__)


async def download_file(url: str, dl_path: str, message=None) -> tuple[bool, str]:
    """
    מוריד קובץ מקישור ישיר עם עדכוני התקדמות בזמן אמת

    Args:
        url: כתובת הקישור להורדה
        dl_path: נתיב מלא לתיקיית היעד
        message: אובייקט ההודעה מטלגרם לעדכוני סטטוס (אופציונלי)

    Returns:
        טאפל של (הצלחה [bool], נתיב לקובץ או הודעת שגיאה [str])
    """
    # בדיקת תקינות הפרמטרים
    if not url or not isinstance(url, str):
        return False, 'URL לא תקין'

    if not os.path.exists(dl_path):
        try:
            os.makedirs(dl_path, exist_ok=True)
        except Exception as e:
            return False, f'שגיאה ביצירת תיקיית יעד: {str(e)}'

    # יצירת שם קובץ מהURL אם לא סופק
    filename = safe_filename(os.path.basename(url.split('?')[0]) or 'downloaded_file')
    file_path = os.path.join(dl_path, filename)

    # מחלקה לעדכון התקדמות
    class ProgressTracker:
        def __init__(self):
            self.last_update_time = 0
            self.start_time = time.time()

        async def update_progress(self, total, recvd, ratio, rate, eta):
            now = time.time()
            # עדכון לא יותר מפעם ב-5 שניות כדי למנוע הצפת API טלגרם
            if now - self.last_update_time > 5:
                self.last_update_time = now
                progress_bar = '█' * int(ratio * 10) + '░' * (10 - int(ratio * 10))

                try:
                    if message:
                        await message.edit(
                            f'**⬇️ מוריד...**\n'
                            f'**קובץ:** `{filename}`\n'
                            f'**גודל:** `{humanbytes(recvd)}` / `{humanbytes(total)}`\n'
                            f'**מהירות:** `{humanbytes(rate)}/s`\n'
                            f'**זמן נותר:** `{time_formatter(int(eta))}`\n'
                            f'**התקדמות:** `{int(ratio * 100)}%`\n'
                            f'`[{progress_bar}]`'
                        )
                except Exception as e:
                    LOGGER.warning(f'שגיאה בעדכון התקדמות: {e}')

    # ניסיון להורדה עם SmartDL
    try:
        tracker = ProgressTracker()
        dl = SmartDL(url, file_path, progress_bar=False, timeout=7200)  # 2 שעות טיים-אאוט

        # בדיקה אם הפונקציה קיימת לפני השימוש בה
        if hasattr(dl, 'add_progress_hook'):
            dl.add_progress_hook(
                lambda p: asyncio.create_task(
                    tracker.update_progress(
                        p.total_size, p.downloaded, p.progress / 100, p.speed, p.eta
                    )
                )
            )
        else:
            LOGGER.warning('גרסת SmartDL לא תומכת בעדכוני התקדמות')

        LOGGER.info(f'מוריד: {url} אל {file_path}')
        # הרצה של dl.start() באופן לא חוסם
        with concurrent.futures.ThreadPoolExecutor() as pool:
            await asyncio.get_event_loop().run_in_executor(pool, dl.start)

        # עדכון סופי לאחר סיום ההורדה
        if message and dl.isSuccessful():
            await message.edit(
                f'**✅ הורדה הושלמה!**\n'
                f'**קובץ:** `{filename}`\n'
                f'**גודל:** `{humanbytes(os.path.getsize(dl.get_dest()))}`\n'
                f'**זמן:** `{time_formatter(int(time.time() - tracker.start_time))}`'
            )

        return True, dl.get_dest()
    except HTTPError as error:
        LOGGER.warning(f'שגיאת HTTP בהורדה עם SmartDL: {error}')
        # מעבר אוטומטי ל-wget
    except Exception as error:
        LOGGER.warning(f'שגיאה בהורדה עם SmartDL: {error}')
        # מעבר אוטומטי ל-wget

    # ניסיון להורדה עם wget כגיבוי
    try:
        LOGGER.info(f'מנסה להוריד עם wget: {url}')
        # שימוש בפרמטר quiet כדי למנוע הדפסות מיותרות
        if message:
            await message.edit(
                f'**⬇️ מוריד עם wget...**\n**URL:** `{url}`\n\n(לא ניתן להציג התקדמות בזמן אמת)'
            )

        # הרצה של wget באופן לא חוסם
        start_time = time.time()
        with concurrent.futures.ThreadPoolExecutor() as pool:
            filename = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: wget.download(url, out=dl_path, bar=None)
            )

        file_path = os.path.join(dl_path, filename)
        if message and os.path.exists(file_path):
            await message.edit(
                f'**✅ הורדה הושלמה!**\n'
                f'**קובץ:** `{filename}`\n'
                f'**גודל:** `{humanbytes(os.path.getsize(file_path))}`\n'
                f'**זמן:** `{time_formatter(int(time.time() - start_time))}`'
            )

        return True, file_path
    except HTTPError as error:
        return False, f'שגיאה בהורדה: {str(error)}'
    except Exception as error:
        return False, f'שגיאה לא צפויה בהורדה: {str(error)}'


async def get_youtube_formats(link: str, message=None) -> list:
    """
    מחזיר את הפורמטים הזמינים לקישור יוטיוב ללא הורדה

    Args:
        link: קישור לסרטון
        message: אובייקט הודעה לעדכון סטטוס (אופציונלי)

    Returns:
        רשימה של פורמטים זמינים או רשימה ריקה במקרה של שגיאה
    """
    if message:
        await message.edit('🔍 **מאחזר מידע על הסרטון...**')

    # אפשרויות לבדיקת הפורמטים בלבד
    ytdl_opts = {
        'noplaylist': True,
        'nocheckcertificate': True,
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,  # רק מידע, לא הורדה
    }

    try:
        with concurrent.futures.ThreadPoolExecutor() as pool:
            with yt_dlp.YoutubeDL(ytdl_opts) as ytdl:
                # הרץ באופן אסינכרוני
                info_dict = await asyncio.get_event_loop().run_in_executor(
                    pool, lambda: ytdl.extract_info(link, download=False)
                )

                if info_dict:
                    formats = info_dict.get('formats', [])
                    # הוסף מידע נוסף לכל פורמט
                    for fmt in formats:
                        fmt['title'] = info_dict.get('title', 'Unknown')
                        fmt['duration'] = info_dict.get('duration', 0)
                        fmt['thumbnail'] = info_dict.get('thumbnail')
                    return formats
                else:
                    return []

    except Exception as e:
        LOGGER.error(f'שגיאה באיחזור פורמטים: {e}')
        if message:
            await message.edit(f'**❌ שגיאה באיחזור מידע:** `{str(e)}`')
        return []


async def utube_dl(
    link: str, audio_only: bool = False, message=None, format_id: str = 'best'
) -> tuple[bool, str]:
    """
    מוריד סרטונים מיוטיוב ושירותים תומכים אחרים עם עדכוני התקדמות

    Args:
        link: קישור לסרטון או לרשימת השמעה
        audio_only: אם True, יוריד רק את השמע בפורמט mp3
        message: אובייקט ההודעה מטלגרם לעדכוני סטטוס
        format_id: מזהה הפורמט הספציפי להורדה (ברירת מחדל "best")

    Returns:
        טאפל של (הצלחה [bool], נתיב לקובץ או הודעת שגיאה [str])
    """
    # בדיקת תקינות הקישור
    if not link or not isinstance(link, str):
        return False, 'קישור לא תקין'

    # יצירת תיקיית היעד אם לא קיימת
    if not os.path.exists(DOWNLOAD_DIRECTORY):
        try:
            os.makedirs(DOWNLOAD_DIRECTORY, exist_ok=True)
        except Exception as e:
            return False, f'שגיאה ביצירת תיקיית הורדות: {str(e)}'

    # משתנים לעדכוני התקדמות - משותפים בין threads
    progress_data = {
        'last_update': time.time(),
        'filename': '',
        'download_speed': '',
        'eta': '',
        'file_size': '',
        'percent': 0,
        'title': '',
        'status': 'מכין',
        'needs_update': False,
    }

    # הפעלת thread נפרד לעדכוני התקדמות
    stop_event = threading.Event()

    async def progress_updater():
        last_msg_time = 0
        while not stop_event.is_set():
            try:
                now = time.time()
                if progress_data['needs_update'] and now - last_msg_time > 5:
                    last_msg_time = now
                    progress_data['needs_update'] = False

                    if message and progress_data['percent'] > 0:
                        progress_bar = '█' * int(progress_data['percent'] / 10) + '░' * (
                            10 - int(progress_data['percent'] / 10)
                        )
                        await message.edit(
                            f'**⬇️ מוריד מ-YouTube...**\n'
                            f'**כותרת:** `{progress_data["title"]}`\n'
                            f'**קובץ:** `{progress_data["filename"]}`\n'
                            f'**גודל:** `{progress_data["file_size"]}`\n'
                            f'**מהירות:** `{progress_data["download_speed"]}`\n'
                            f'**זמן נותר:** `{progress_data["eta"]}`\n'
                            f'**התקדמות:** `{int(progress_data["percent"])}%`\n'
                            f'`[{progress_bar}]`'
                        )
                # המתנה קצרה כדי לא להעמיס על המעבד
                await asyncio.sleep(1)
            except Exception as e:
                LOGGER.warning(f'שגיאה בעדכון התקדמות YouTube: {e}')
                await asyncio.sleep(5)  # המתנה ארוכה יותר במקרה של שגיאה

    # הפעלת task לעדכוני התקדמות
    updater_task = asyncio.create_task(progress_updater())

    # hook לעדכון התקדמות - גישה בטוחה לחלוטין מthread משני
    def progress_hook(d):
        if d['status'] == 'downloading':
            now = time.time()
            # עדכון לא יותר מפעם בשנייה בזיכרון
            if now - progress_data['last_update'] < 1:
                return

            progress_data['last_update'] = now
            progress_data['filename'] = d.get('filename', '').split('/')[-1]
            progress_data['download_speed'] = d.get('_speed_str', '?')
            progress_data['eta'] = d.get('_eta_str', '?')
            progress_data['title'] = d.get('info_dict', {}).get('title', 'לא זמין')
            progress_data['status'] = 'מוריד'

            # חישוב אחוזים והתקדמות
            if d.get('total_bytes'):
                percent = d['downloaded_bytes'] / d['total_bytes'] * 100
                progress_data['file_size'] = (
                    f'{humanbytes(d["downloaded_bytes"])} / {humanbytes(d["total_bytes"])}'
                )
            elif d.get('total_bytes_estimate'):
                percent = d['downloaded_bytes'] / d['total_bytes_estimate'] * 100
                progress_data['file_size'] = (
                    f'{humanbytes(d["downloaded_bytes"])} / ~{humanbytes(d["total_bytes_estimate"])}'
                )
            else:
                percent = 0
                progress_data['file_size'] = humanbytes(d.get('downloaded_bytes', 0))

            progress_data['percent'] = percent
            progress_data['needs_update'] = True

    # הגדרת אופציות yt-dlp לפי סוג ההורדה - עם תיקון להורדה ישירה כ-MP4
    if audio_only:
        ytdl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_DIRECTORY, '%(title).150s.%(ext)s'),
            'format': format_id if format_id != 'best' else 'bestaudio[ext=m4a]/bestaudio',
            'noplaylist': True,
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }
            ],
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [progress_hook],
        }
    else:
        ytdl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_DIRECTORY, '%(title).150s.%(ext)s'),
            'format': format_id
            if format_id != 'best'
            else 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'merge_output_format': 'mp4',
            'noplaylist': True,
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [progress_hook],
        }

    # הוספת הוראות התמודדות עם שגיאות
    ytdl_opts.update(
        {
            'retries': 3,  # ניסיונות חוזרים במקרה של כישלון
            'fragment_retries': 10,  # ניסיונות חוזרים לחלקי הורדות
            'continuedl': True,  # המשך הורדות חלקיות
        }
    )

    try:
        LOGGER.info(f'מוריד מYouTube: {link}')
        if message:
            await message.edit(f'**🔍 מכין להורדה מ-YouTube...**\n**URL:** `{link}`')

        # הפעלת yt-dlp בתהליך נפרד שלא יחסום את הבוט
        with concurrent.futures.ThreadPoolExecutor() as pool:
            # קריאה להורדה בתהליך נפרד
            with yt_dlp.YoutubeDL(ytdl_opts) as ytdl:
                meta = await asyncio.get_event_loop().run_in_executor(
                    pool, lambda: ytdl.extract_info(link, download=True)
                )

        LOGGER.info('הורדה הושלמה - מחפש את הקובץ')

        result = False
        file_path = ''

        # חיפוש הקובץ שהורדנו
        if meta:
            # טיפול במקרים של רשימות השמעה
            if 'entries' in meta and len(meta['entries']) > 0:
                for entry in meta['entries']:
                    if entry:
                        title = safe_filename(entry.get('title', 'video'))
                        if audio_only:
                            file_path = os.path.join(DOWNLOAD_DIRECTORY, f'{title}.mp3')
                        else:
                            file_path = os.path.join(DOWNLOAD_DIRECTORY, f'{title}.mp4')

                        matching_files = glob.glob(f'{os.path.splitext(file_path)[0]}.*')
                        if matching_files:
                            actual_file = matching_files[0]
                            LOGGER.info(f'נמצא קובץ: {actual_file}')
                            result = True
                            file_path = actual_file
                            break

                if not result:
                    all_files = glob.glob(os.path.join(DOWNLOAD_DIRECTORY, '*'))
                    if all_files:
                        newest_file = max(all_files, key=os.path.getctime)
                        LOGGER.info(f'נמצא הקובץ החדש ביותר: {newest_file}')
                        result = True
                        file_path = newest_file
            else:
                title = safe_filename(meta.get('title', 'video'))
                if audio_only:
                    file_path = os.path.join(DOWNLOAD_DIRECTORY, f'{title}.mp3')
                else:
                    file_path = os.path.join(DOWNLOAD_DIRECTORY, f'{title}.mp4')

                matching_files = glob.glob(f'{os.path.splitext(file_path)[0]}.*')
                if matching_files:
                    actual_file = matching_files[0]
                    LOGGER.info(f'נמצא קובץ: {actual_file}')
                    result = True
                    file_path = actual_file
                else:
                    all_files = glob.glob(os.path.join(DOWNLOAD_DIRECTORY, '*'))
                    if all_files:
                        newest_file = max(all_files, key=os.path.getctime)
                        LOGGER.info(f'נמצא הקובץ החדש ביותר: {newest_file}')
                        result = True
                        file_path = newest_file

        # עצירת thread העדכון
        stop_event.set()
        try:
            updater_task.cancel()
            await asyncio.sleep(0.5)  # המתנה קצרה לסיום ה-task
        except:
            pass

        # עדכון הודעה סופי
        if result and message:
            await message.edit(
                f'**✅ הורדת יוטיוב הושלמה!**\n**קובץ:** `{os.path.basename(file_path)}`'
            )
            return True, file_path
        elif not result:
            await message.edit('**❌ לא נמצא קובץ שהורד**\n**שגיאה:** לא ניתן לאתר את הקובץ שהורד')
            return False, 'לא ניתן למצוא את הקבצים שהורדו'
        else:
            return result, file_path

    except DownloadError as e:
        # עצירת thread העדכון
        stop_event.set()
        try:
            updater_task.cancel()
        except:
            pass
        LOGGER.error(f'שגיאת YouTube-DL: {str(e)}')
        return False, f'שגיאה בהורדה: {str(e)}'
    except Exception as e:
        # עצירת thread העדכון
        stop_event.set()
        try:
            updater_task.cancel()
        except:
            pass
        LOGGER.error(f'שגיאה לא צפויה: {str(e)}')
        return False, f'שגיאה לא צפויה: {str(e)}'


def convert_filename_if_needed(file_path: str, audio_only: bool) -> str:
    """
    מחפש את הקובץ המתאים בהתאם לסוג ההורדה (וידאו או אודיו)

    Args:
        file_path: נתיב הקובץ המקורי שצפוי להיווצר
        audio_only: אם הורדנו רק אודיו

    Returns:
        נתיב הקובץ הסופי בפורמט הנכון
    """
    if audio_only:
        # במקרה של הורדת אודיו, yt-dlp יוצר קובץ mp3 במקום הקובץ המקורי
        base_path = os.path.splitext(file_path)[0]
        mp3_path = f'{base_path}.mp3'
        if os.path.exists(mp3_path):
            return mp3_path

    # במקרה של וידאו, בדוק אם יש קובץ mp4
    if file_path.endswith('.webm') or file_path.endswith('.mkv'):
        mp4_path = os.path.splitext(file_path)[0] + '.mp4'
        if os.path.exists(mp4_path):
            return mp4_path

    return file_path


def clean_downloads(days_old: int = 1) -> int:
    """
    מנקה הורדות ישנות מתיקיית ההורדות

    Args:
        days_old: גיל הקבצים בימים שיש למחוק

    Returns:
        מספר הקבצים שנמחקו
    """
    if not os.path.exists(DOWNLOAD_DIRECTORY):
        return 0

    now = time.time()
    count = 0

    for file_path in glob.glob(os.path.join(DOWNLOAD_DIRECTORY, '*')):
        # בדיקת גיל הקובץ
        if os.path.isfile(file_path) and os.stat(file_path).st_mtime < now - days_old * 86400:
            try:
                os.remove(file_path)
                count += 1
                LOGGER.info(f'נמחק קובץ ישן: {file_path}')
            except Exception as e:
                LOGGER.error(f'שגיאה במחיקת קובץ {file_path}: {e}')

    return count
