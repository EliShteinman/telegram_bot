import os
import time
import wget
import glob
import shutil
import asyncio
from typing import Tuple, Optional, Union
import yt_dlp
from pySmartDL import SmartDL
from urllib.error import HTTPError
from yt_dlp.utils import DownloadError
from bot import DOWNLOAD_DIRECTORY, LOGGER
from bot.helpers.utils import safe_filename, humanbytes, time_formatter


async def download_file(url: str, dl_path: str, message=None) -> Tuple[bool, str]:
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
        return False, "URL לא תקין"

    if not os.path.exists(dl_path):
        try:
            os.makedirs(dl_path, exist_ok=True)
        except Exception as e:
            return False, f"שגיאה ביצירת תיקיית יעד: {str(e)}"

    # יצירת שם קובץ מהURL אם לא סופק
    filename = safe_filename(os.path.basename(url.split('?')[0]) or "downloaded_file")
    file_path = os.path.join(dl_path, filename)

    # מחלקה לעדכון התקדמות
    class ProgressTracker:
        def __init__(self):
            self.last_update_time = 0
            self.start_time = time.time()
            self.total_size = 0
            self.downloaded = 0

        async def update_progress(self, total, recvd, ratio, rate, eta):
            now = time.time()
            # עדכון לא יותר מפעם ב-5 שניות כדי למנוע הצפת API טלגרם
            if now - self.last_update_time > 5:
                self.last_update_time = now
                self.total_size = total
                self.downloaded = recvd
                progress_bar = "█" * int(ratio * 10) + "░" * (10 - int(ratio * 10))

                try:
                    if message:
                        await message.edit(
                            f"**⬇️ מוריד...**\n"
                            f"**קובץ:** `{filename}`\n"
                            f"**גודל:** `{humanbytes(recvd)}` / `{humanbytes(total)}`\n"
                            f"**מהירות:** `{humanbytes(rate)}/s`\n"
                            f"**זמן נותר:** `{time_formatter(int(eta))}`\n"
                            f"**התקדמות:** `{int(ratio*100)}%`\n"
                            f"`[{progress_bar}]`"
                        )
                except Exception as e:
                    LOGGER.warning(f"שגיאה בעדכון התקדמות: {e}")

    # ניסיון להורדה עם SmartDL
    try:
        tracker = ProgressTracker()
        dl = SmartDL(url, file_path, progress_bar=False, timeout=7200)  # 2 שעות טיים-אאוט

        if message:
            # בדיקה אם קיימת המתודה add_progress_hook לפני השימוש
            if hasattr(dl, 'add_progress_hook'):
                dl.add_progress_hook(lambda p: asyncio.create_task(
                    tracker.update_progress(p.total_size, p.downloaded, p.progress/100, p.speed, p.eta)
                ))
            else:
                LOGGER.warning("גרסת SmartDL הנוכחית לא תומכת בעדכוני התקדמות")

        LOGGER.info(f'מוריד: {url} אל {file_path}')
        # הרצה של dl.start() באופן לא חוסם
        await asyncio.get_event_loop().run_in_executor(None, dl.start)

        # עדכון סופי לאחר סיום ההורדה
        if message and dl.isSuccessful():
            await message.edit(
                f"**✅ הורדה הושלמה!**\n"
                f"**קובץ:** `{filename}`\n"
                f"**גודל:** `{humanbytes(os.path.getsize(dl.get_dest()))}`\n"
                f"**זמן:** `{time_formatter(int(time.time() - tracker.start_time))}`"
            )

        return True, dl.get_dest()
    except HTTPError as error:
        LOGGER.warning(f"שגיאת HTTP בהורדה עם SmartDL: {error}")
        # מעבר אוטומטי ל-wget
    except Exception as error:
        LOGGER.warning(f"שגיאה בהורדה עם SmartDL: {error}")
        # מעבר אוטומטי ל-wget

    # ניסיון להורדה עם wget כגיבוי
    try:
        LOGGER.info(f'מנסה להוריד עם wget: {url}')
        # שימוש בפרמטר quiet כדי למנוע הדפסות מיותרות
        if message:
            await message.edit(f"**⬇️ מוריד עם wget...**\n**URL:** `{url}`\n\n(לא ניתן להציג התקדמות בזמן אמת)")

        # הרצה של wget באופן לא חוסם
        start_time = time.time()
        filename = await asyncio.get_event_loop().run_in_executor(
            None, lambda: wget.download(url, out=dl_path, bar=None)
        )

        file_path = os.path.join(dl_path, filename)
        if message and os.path.exists(file_path):
            await message.edit(
                f"**✅ הורדה הושלמה!**\n"
                f"**קובץ:** `{filename}`\n"
                f"**גודל:** `{humanbytes(os.path.getsize(file_path))}`\n"
                f"**זמן:** `{time_formatter(int(time.time() - start_time))}`"
            )

        return True, file_path
    except HTTPError as error:
        return False, f"שגיאה בהורדה: {str(error)}"
    except Exception as error:
        return False, f"שגיאה לא צפויה בהורדה: {str(error)}"


async def utube_dl(link: str, audio_only: bool = False, message=None) -> Tuple[bool, str]:
    """
    מוריד סרטונים מיוטיוב ושירותים תומכים אחרים עם עדכוני התקדמות

    Args:
        link: קישור לסרטון או לרשימת השמעה
        audio_only: אם True, יוריד רק את השמע בפורמט mp3
        message: אובייקט ההודעה מטלגרם לעדכוני סטטוס

    Returns:
        טאפל של (הצלחה [bool], נתיב לקובץ או הודעת שגיאה [str])
    """
    # בדיקת תקינות הקישור
    if not link or not isinstance(link, str):
        return False, "קישור לא תקין"

    # יצירת תיקיית היעד אם לא קיימת
    if not os.path.exists(DOWNLOAD_DIRECTORY):
        try:
            os.makedirs(DOWNLOAD_DIRECTORY, exist_ok=True)
        except Exception as e:
            return False, f"שגיאה ביצירת תיקיית הורדות: {str(e)}"

    # מחלקת Logger לyt-dlp - כאן הפונקציות debug, warning, error נדרשות
    # כי YouTube-DL מחפש אותן באובייקט Logger שאנחנו מעבירים לו
    class YTLogger:
        def __init__(self, message):
            self.message = message
            self.last_update = 0
            self.filename = ""
            self.download_speed = ""
            self.eta = ""
            self.file_size = ""
            self.percent = 0
            self.title = ""

        def debug(self, msg):
            # YouTube-DL קורא לזה עם מידע על התקדמות
            if msg.startswith('[download]') and 'ETA' in msg:
                # ניתן לחלץ מידע נוסף ממחרוזת הדיבאג אם נרצה
                pass

        def warning(self, msg):
            # YouTube-DL קורא לזה עם אזהרות
            LOGGER.warning(msg)

        def error(self, msg):
            # YouTube-DL קורא לזה עם שגיאות
            LOGGER.error(msg)

    # הפונקציה להפעלת עדכון התקדמות באופן בטוח
    def safe_task_creator(coro):
        try:
            loop = asyncio.get_running_loop()
            if loop and loop.is_running():
                return loop.create_task(coro)
            else:
                # אם אין לולאה פעילה, נריץ סינכרוני
                LOGGER.warning("אין לולאת אירועים פעילה לעדכוני התקדמות")
                return None
        except RuntimeError:
            LOGGER.warning("אין לולאת אירועים פעילה לעדכוני התקדמות")
            return None

    # hook לעדכון התקדמות - מופעל על ידי yt-dlp
    async def progress_hook(d):
        if message and d['status'] == 'downloading':
            now = time.time()
            # עדכון לא יותר מפעם ב-5 שניות
            if now - ytlogger.last_update < 5:
                return

            ytlogger.last_update = now
            ytlogger.filename = d.get('filename', '').split('/')[-1]
            ytlogger.download_speed = d.get('_speed_str', '?')
            ytlogger.eta = d.get('_eta_str', '?')
            ytlogger.title = d.get('info_dict', {}).get('title', 'לא זמין')

            # חישוב אחוזים והתקדמות
            if d.get('total_bytes'):
                percent = d['downloaded_bytes'] / d['total_bytes'] * 100
                ytlogger.file_size = f"{humanbytes(d['downloaded_bytes'])} / {humanbytes(d['total_bytes'])}"
            elif d.get('total_bytes_estimate'):
                percent = d['downloaded_bytes'] / d['total_bytes_estimate'] * 100
                ytlogger.file_size = f"{humanbytes(d['downloaded_bytes'])} / ~{humanbytes(d['total_bytes_estimate'])}"
            else:
                percent = 0
                ytlogger.file_size = humanbytes(d.get('downloaded_bytes', 0))

            ytlogger.percent = percent

            try:
                progress_bar = "█" * int(percent/10) + "░" * (10 - int(percent/10))
                await message.edit(
                    f"**⬇️ מוריד מ-YouTube...**\n"
                    f"**כותרת:** `{ytlogger.title}`\n"
                    f"**קובץ:** `{ytlogger.filename}`\n"
                    f"**גודל:** `{ytlogger.file_size}`\n"
                    f"**מהירות:** `{ytlogger.download_speed}`\n"
                    f"**זמן נותר:** `{ytlogger.eta}`\n"
                    f"**התקדמות:** `{int(ytlogger.percent)}%`\n"
                    f"`[{progress_bar}]`"
                )
            except Exception as e:
                LOGGER.warning(f"שגיאה בעדכון התקדמות YouTube: {e}")

    ytlogger = YTLogger(message)

    # לא להשתמש בlambda עם asyncio.create_task בהוק של yt-dlp
    def sync_progress_hook(d):
        if d['status'] == 'downloading':
            # הרץ את הפונקציה האסינכרונית באופן מסונכרן אם המצב מתאים
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    loop.create_task(progress_hook(d))
            except Exception as e:
                LOGGER.warning(f"שגיאה בהוק התקדמות: {e}")

    # בחירת האפשרויות לפי סוג ההורדה
    if audio_only:
        ytdl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_DIRECTORY, '%(title).150s.%(ext)s'),
            'format': 'bestaudio/best',
            'logger': ytlogger,
            'noplaylist': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [sync_progress_hook],
        }
    else:
        ytdl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_DIRECTORY, '%(title).150s.%(ext)s'),
            'format': 'bestvideo+bestaudio/best',
            'logger': ytlogger,
            'noplaylist': True,
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4'
            }],
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [sync_progress_hook],
        }

    # הוספת הוראות התמודדות עם שגיאות
    ytdl_opts.update({
        'retries': 3,  # ניסיונות חוזרים במקרה של כישלון
        'fragment_retries': 10,  # ניסיונות חוזרים לחלקי הורדות
        'continuedl': True,  # המשך הורדות חלקיות
    })

    with yt_dlp.YoutubeDL(ytdl_opts) as ytdl:
        try:
            LOGGER.info(f'מוריד מYouTube: {link}')
            if message:
                await message.edit(f"**🔍 מכין להורדה מ-YouTube...**\n**URL:** `{link}`")

            start_time = time.time()

            # נסה להריץ את extract_info באופן סינכרוני (בלוקינג) לטיפול בבעיית לולאת האירועים
            meta = ytdl.extract_info(link, download=True)

            end_time = time.time()

            if meta:
                LOGGER.info(f'הורדה הושלמה ב-{end_time - start_time:.2f} שניות')

                # טיפול במקרים של רשימות השמעה
                if 'entries' in meta and len(meta['entries']) > 0:
                    downloaded_paths = []
                    for entry in meta['entries']:
                        if entry:
                            # השתמש רק בערך הראשון אם הרשימה מכילה ערך אחד או יותר
                            file_path = ytdl.prepare_filename(entry)
                            modified_path = convert_filename_if_needed(file_path, audio_only)
                            if os.path.exists(modified_path):
                                return True, modified_path
                            elif os.path.exists(file_path):
                                return True, file_path

                    return False, "לא ניתן למצוא את הקבצים שהורדו"
                else:
                    # טיפול בסרטון בודד
                    downloaded_path = ytdl.prepare_filename(meta)
                    modified_path = convert_filename_if_needed(downloaded_path, audio_only)

                    if message:
                        await message.edit(f"**✅ הורדת יוטיוב הושלמה!**\n**קובץ:** `{os.path.basename(modified_path or downloaded_path)}`")

                    if os.path.exists(modified_path):
                        return True, modified_path
                    elif os.path.exists(downloaded_path):
                        return True, downloaded_path
                    else:
                        return False, "משהו השתבש! אין קובץ וידאו בשרת."
            else:
                return False, "לא הצלחתי לחלץ מידע מהקישור."
        except DownloadError as e:
            return False, f"שגיאה בהורדה: {str(e)}"
        except Exception as e:
            LOGGER.error(f"שגיאה לא צפויה: {str(e)}")
            return False, f"שגיאה לא צפויה: {str(e)}"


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
        mp3_path = f"{base_path}.mp3"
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
                LOGGER.info(f"נמחק קובץ ישן: {file_path}")
            except Exception as e:
                LOGGER.error(f"שגיאה במחיקת קובץ {file_path}: {e}")

    return count
