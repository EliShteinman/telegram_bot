import os
import time
import wget
import glob
import shutil
import asyncio
import concurrent.futures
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

        async def update_progress(self, total, recvd, ratio, rate, eta):
            now = time.time()
            # עדכון לא יותר מפעם ב-5 שניות כדי למנוע הצפת API טלגרם
            if now - self.last_update_time > 5:
                self.last_update_time = now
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

        # בדיקה אם הפונקציה קיימת לפני השימוש בה
        if hasattr(dl, 'add_progress_hook'):
            dl.add_progress_hook(lambda p: asyncio.create_task(
                tracker.update_progress(p.total_size, p.downloaded, p.progress/100, p.speed, p.eta)
            ))
        else:
            LOGGER.warning("גרסת SmartDL לא תומכת בעדכוני התקדמות")

        LOGGER.info(f'מוריד: {url} אל {file_path}')
        # הרצה של dl.start() באופן לא חוסם
        with concurrent.futures.ThreadPoolExecutor() as pool:
            await asyncio.get_event_loop().run_in_executor(pool, dl.start)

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
        with concurrent.futures.ThreadPoolExecutor() as pool:
            filename = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: wget.download(url, out=dl_path, bar=None)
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

    # משתנים לעדכוני התקדמות
    last_update_time = time.time()
    start_time = time.time()
    progress_info = {
        "filename": "",
        "download_speed": "",
        "eta": "",
        "file_size": "",
        "percent": 0,
        "title": ""
    }

    # פונקציה לעדכון התקדמות
    async def update_progress_message():
        try:
            if message and progress_info["percent"] > 0:
                progress_bar = "█" * int(progress_info["percent"]/10) + "░" * (10 - int(progress_info["percent"]/10))
                await message.edit(
                    f"**⬇️ מוריד מ-YouTube...**\n"
                    f"**כותרת:** `{progress_info['title']}`\n"
                    f"**קובץ:** `{progress_info['filename']}`\n"
                    f"**גודל:** `{progress_info['file_size']}`\n"
                    f"**מהירות:** `{progress_info['download_speed']}`\n"
                    f"**זמן נותר:** `{progress_info['eta']}`\n"
                    f"**התקדמות:** `{int(progress_info['percent'])}%`\n"
                    f"`[{progress_bar}]`"
                )
        except Exception as e:
            LOGGER.warning(f"שגיאה בעדכון התקדמות YouTube: {e}")

    # hook לעדכון התקדמות
    def progress_hook(d):
        nonlocal last_update_time

        if d['status'] == 'downloading':
            now = time.time()
            # עדכון לא יותר מפעם ב-5 שניות
            if now - last_update_time < 5:
                return

            last_update_time = now
            progress_info["filename"] = d.get('filename', '').split('/')[-1]
            progress_info["download_speed"] = d.get('_speed_str', '?')
            progress_info["eta"] = d.get('_eta_str', '?')
            progress_info["title"] = d.get('info_dict', {}).get('title', 'לא זמין')

            # חישוב אחוזים והתקדמות
            if d.get('total_bytes'):
                percent = d['downloaded_bytes'] / d['total_bytes'] * 100
                progress_info["file_size"] = f"{humanbytes(d['downloaded_bytes'])} / {humanbytes(d['total_bytes'])}"
            elif d.get('total_bytes_estimate'):
                percent = d['downloaded_bytes'] / d['total_bytes_estimate'] * 100
                progress_info["file_size"] = f"{humanbytes(d['downloaded_bytes'])} / ~{humanbytes(d['total_bytes_estimate'])}"
            else:
                percent = 0
                progress_info["file_size"] = humanbytes(d.get('downloaded_bytes', 0))

            progress_info["percent"] = percent

            # יצירת משימה אסינכרונית לעדכון ההודעה
            asyncio.run_coroutine_threadsafe(update_progress_message(), asyncio.get_event_loop())

    # בחירת האפשרויות לפי סוג ההורדה
    if audio_only:
        ytdl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_DIRECTORY, '%(title).150s.%(ext)s'),
            'format': 'bestaudio/best',
            'noplaylist': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [progress_hook],
        }
    else:
        ytdl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_DIRECTORY, '%(title).150s.%(ext)s'),
            'format': 'bestvideo+bestaudio/best',
            'noplaylist': True,
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4'
            }],
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [progress_hook],
        }

    # הוספת הוראות התמודדות עם שגיאות
    ytdl_opts.update({
        'retries': 3,  # ניסיונות חוזרים במקרה של כישלון
        'fragment_retries': 10,  # ניסיונות חוזרים לחלקי הורדות
        'continuedl': True,  # המשך הורדות חלקיות
    })

    # שימוש בקלאס YoutubeDL
    try:
        LOGGER.info(f'מוריד מYouTube: {link}')
        if message:
            await message.edit(f"**🔍 מכין להורדה מ-YouTube...**\n**URL:** `{link}`")

        # הפעלת yt-dlp בתהליך נפרד שלא יחסום את הבוט
        with concurrent.futures.ThreadPoolExecutor() as pool:
            # קריאה להורדה בתהליך נפרד
            with yt_dlp.YoutubeDL(ytdl_opts) as ytdl:
                # הורדה בלי לחסום את הבוט
                meta = await asyncio.get_event_loop().run_in_executor(
                    pool, lambda: ytdl.extract_info(link, download=True)
                )

            LOGGER.info(f'הורדה הושלמה - מחפש את הקובץ')

            if meta:
                # טיפול במקרים של רשימות השמעה
                if 'entries' in meta and len(meta['entries']) > 0:
                    # בדיקה אם זו רשימה עם ערך אחד לפחות
                    for entry in meta['entries']:
                        if entry:
                            # שימוש במטה-דאטה מהערך הראשון שהתקבל
                            file_path = os.path.join(DOWNLOAD_DIRECTORY, f"{safe_filename(entry.get('title', 'video'))}")

                            # בדיקת קיום הקובץ עם או בלי סיומת
                            if audio_only:
                                file_path = file_path + '.mp3'
                            else:
                                file_path = file_path + '.mp4'

                            # חיפוש לפי דפוס שם + סיומת
                            matching_files = glob.glob(f"{os.path.splitext(file_path)[0]}.*")
                            if matching_files:
                                actual_file = matching_files[0]
                                LOGGER.info(f'נמצא קובץ: {actual_file}')

                                if message:
                                    await message.edit(f"**✅ הורדת יוטיוב הושלמה!**\n**קובץ:** `{os.path.basename(actual_file)}`")

                                return True, actual_file

                    # אם לא נמצאו קבצים, חפש בגלובלי
                    all_files = glob.glob(os.path.join(DOWNLOAD_DIRECTORY, '*'))
                    newest_file = max(all_files, key=os.path.getctime, default=None)

                    if newest_file:
                        LOGGER.info(f'נמצא הקובץ החדש ביותר: {newest_file}')
                        return True, newest_file

                    return False, "לא ניתן למצוא את הקבצים שהורדו"
                else:
                    # טיפול בסרטון בודד
                    title = safe_filename(meta.get('title', 'video'))
                    if audio_only:
                        file_path = os.path.join(DOWNLOAD_DIRECTORY, f"{title}.mp3")
                    else:
                        file_path = os.path.join(DOWNLOAD_DIRECTORY, f"{title}.mp4")

                    # חיפוש הקובץ לפי תבנית שם
                    matching_files = glob.glob(f"{os.path.splitext(file_path)[0]}.*")
                    if matching_files:
                        actual_file = matching_files[0]
                        LOGGER.info(f'נמצא קובץ: {actual_file}')

                        if message:
                            await message.edit(f"**✅ הורדת יוטיוב הושלמה!**\n**קובץ:** `{os.path.basename(actual_file)}`")

                        return True, actual_file
                    else:
                        # חיפוש הקובץ החדש ביותר בספריה
                        all_files = glob.glob(os.path.join(DOWNLOAD_DIRECTORY, '*'))
                        newest_file = max(all_files, key=os.path.getctime, default=None)

                        if newest_file:
                            LOGGER.info(f'נמצא הקובץ החדש ביותר: {newest_file}')
                            return True, newest_file

                        return False, "משהו השתבש! אין קובץ וידאו בשרת."
            else:
                return False, "לא הצלחתי לחלץ מידע מהקישור."
    except DownloadError as e:
        LOGGER.error(f"שגיאת YouTube-DL: {str(e)}")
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
