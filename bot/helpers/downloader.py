import os
import time
import wget
import glob
import shutil
import asyncio
from typing import Tuple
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
        message: אובייקט הודעת טלגרם לעדכוני סטטוס (אופציונלי)

    Returns:
        טאפל של (הצלחה [bool], נתיב לקובץ או הודעת שגיאה [str])
    """
    # בדיקת תקינות הקלט
    if not url or not isinstance(url, str):
        return False, "URL לא תקין"

    if not os.path.exists(dl_path):
        try:
            os.makedirs(dl_path, exist_ok=True)
        except Exception as e:
            return False, f"שגיאה ביצירת תיקיית יעד: {str(e)}"

    # יצירת שם קובץ מה-URL (אם לא סופק)
    filename = safe_filename(os.path.basename(url.split('?')[0]) or "downloaded_file")
    file_path = os.path.join(dl_path, filename)

    # מחלקה לעדכון התקדמות
    class ProgressTracker:
        def __init__(self, message, filename):
            self.message = message
            self.filename = filename
            self.last_update_time = 0
            self.start_time = time.time()
            self.latest_data = None  # לשמירת הנתונים האחרונים

        async def update_progress(self, total, recvd, ratio, rate, eta):
            now = time.time()
            # שמירת הנתונים האחרונים
            self.latest_data = (total, recvd, ratio, rate, eta)
            # עדכון לא יותר מפעם ב-10 שניות
            if now - self.last_update_time > 10:
                self.last_update_time = now
                progress_bar = "█" * int(ratio * 10) + "░" * (10 - int(ratio * 10))
                try:
                    if self.message:
                        await self.message.edit(
                            f"**⬇️ מוריד...**\n"
                            f"**קובץ:** `{self.filename}`\n"
                            f"**גודל:** `{humanbytes(recvd)}` / `{humanbytes(total)}`\n"
                            f"**מהירות:** `{humanbytes(rate)}/s`\n"
                            f"**זמן נותר:** `{time_formatter(int(eta))}`\n"
                            f"**התקדמות:** `{int(ratio*100)}%`\n"
                            f"`[{progress_bar}]`"
                        )
                except Exception as e:
                    LOGGER.warning(f"שגיאה בעדכון התקדמות: {e}")

        async def final_update(self):
            """עדכון סופי עם הנתונים האחרונים שנאספו"""
            if self.latest_data and self.message:
                total, recvd, ratio, rate, eta = self.latest_data
                progress_bar = "█" * int(ratio * 10) + "░" * (10 - int(ratio * 10))
                try:
                    await self.message.edit(
                        f"**⬇️ מוריד... (סיכום)**\n"
                        f"**קובץ:** `{self.filename}`\n"
                        f"**גודל:** `{humanbytes(recvd)}` / `{humanbytes(total)}`\n"
                        f"**מהירות:** `{humanbytes(rate)}/s`\n"
                        f"**זמן נותר:** `{time_formatter(int(eta))}`\n"
                        f"**התקדמות:** `{int(ratio*100)}%`\n"
                        f"`[{progress_bar}]`"
                    )
                except Exception as e:
                    LOGGER.warning(f"שגיאה בעדכון סופי: {e}")

    # ניסיון להורדה עם SmartDL
    try:
        tracker = ProgressTracker(message, filename)
        dl = SmartDL(url, file_path, progress_bar=False, timeout=7200)  # 2 שעות טיים-אאוט

        if message:
            # הוספת hook לעדכון התקדמות – יוצר משימה אסינכרונית שמפעילה את update_progress
            dl.add_progress_hook(lambda p: asyncio.create_task(
                tracker.update_progress(
                    p.total_size, p.downloaded, p.progress/100, p.speed, p.eta
                )
            ))

        LOGGER.info(f'מוריד: {url} אל {file_path}')
        # הרצת dl.start() באופן לא חוסם
        await asyncio.get_event_loop().run_in_executor(None, dl.start)
        # קריאה לעדכון סופי לפני החזרת התוצאה
        await tracker.final_update()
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
        if message:
            await message.edit(f"**⬇️ מוריד עם wget...**\n**URL:** `{url}`\n\n(לא ניתן להציג התקדמות בזמן אמת)")
        filename = await asyncio.get_event_loop().run_in_executor(
            None, lambda: wget.download(url, out=dl_path, bar=None)
        )
        return True, os.path.join(dl_path, filename)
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
        message: אובייקט הודעת טלגרם לעדכוני סטטוס

    Returns:
        טאפל של (הצלחה [bool], נתיב לקובץ או הודעת שגיאה [str])
    """
    if not link or not isinstance(link, str):
        return False, "קישור לא תקין"

    if not os.path.exists(DOWNLOAD_DIRECTORY):
        try:
            os.makedirs(DOWNLOAD_DIRECTORY, exist_ok=True)
        except Exception as e:
            return False, f"שגיאה ביצירת תיקיית הורדות: {str(e)}"

    class YTLogger:
        def __init__(self, message):
            self.message = message
            self.last_update = 0
            self.filename = ""
            self.download_speed = ""
            self.eta = ""
            self.file_size = ""
            self.percent = 0

        def debug(self, msg):
            pass

        def warning(self, msg):
            pass

        def error(self, msg):
            LOGGER.error(msg)

    async def progress_hook(d):
        if message and d['status'] == 'downloading':
            now = time.time()
            if now - ytlogger.last_update < 10:  # עדכון כל 10 שניות
                return

            ytlogger.last_update = now
            ytlogger.filename = d.get('filename', '').split('/')[-1]
            ytlogger.download_speed = d.get('_speed_str', '?')
            ytlogger.eta = d.get('_eta_str', '?')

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
                    f"**כותרת:** `{d.get('info_dict', {}).get('title', 'לא זמין')}`\n"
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
            'progress_hooks': [lambda d: asyncio.create_task(progress_hook(d))],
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
            'progress_hooks': [lambda d: asyncio.create_task(progress_hook(d))],
        }

    ytdl_opts.update({
        'retries': 3,
        'fragment_retries': 10,
        'continuedl': True,
    })

    with yt_dlp.YoutubeDL(ytdl_opts) as ytdl:
        try:
            LOGGER.info(f'מוריד מ-YouTube: {link}')
            if message:
                await message.edit(f"**🔍 מכין להורדה מ-YouTube...**\n**URL:** `{link}`")
            start_time = time.time()
            meta = await asyncio.get_event_loop().run_in_executor(
                None, lambda: ytdl.extract_info(link, download=True)
            )
            end_time = time.time()

            if meta:
                LOGGER.info(f'הורדה הושלמה ב-{end_time - start_time:.2f} שניות')
                if 'entries' in meta and len(meta['entries']) > 0:
                    for entry in meta['entries']:
                        if entry:
                            file_path = ytdl.prepare_filename(entry)
                            modified_path = convert_filename_if_needed(file_path, audio_only)
                            if os.path.exists(modified_path):
                                return True, modified_path
                            elif os.path.exists(file_path):
                                return True, file_path
                    return False, "לא ניתן למצוא את הקבצים שהורדו"
                else:
                    downloaded_path = ytdl.prepare_filename(meta)
                    modified_path = convert_filename_if_needed(downloaded_path, audio_only)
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
        base_path = os.path.splitext(file_path)[0]
        mp3_path = f"{base_path}.mp3"
        if os.path.exists(mp3_path):
            return mp3_path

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
        if os.path.isfile(file_path) and os.stat(file_path).st_mtime < now - days_old * 86400:
            try:
                os.remove(file_path)
                count += 1
                LOGGER.info(f"נמחק קובץ ישן: {file_path}")
            except Exception as e:
                LOGGER.error(f"שגיאה במחיקת קובץ {file_path}: {e}")

    return count
