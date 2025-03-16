import os
import asyncio
import mimetypes  # הוספת ספריה לזיהוי סוגי קבצים
from time import sleep, time
from pyrogram import Client, filters
from bot.helpers.sql_helper import gDriveDB, idsDB
from bot.helpers.utils import CustomFilters, humanbytes, safe_filename, time_formatter
from bot.helpers.downloader import download_file, utube_dl
from bot.helpers.gdrive_utils import GoogleDrive
from bot import DOWNLOAD_DIRECTORY, LOGGER
from bot.config import Messages, BotCommands
from pyrogram.errors import FloodWait, RPCError

@Client.on_message(filters.private & filters.incoming & filters.text & (filters.command(BotCommands.Download) | filters.regex('^(ht|f)tp*')) & CustomFilters.auth_users)
async def _download(client, message):
    """טיפול בהורדת קבצים מקישורים ישירים"""
    user_id = message.from_user.id
    if not message.media:
        sent_message = await message.reply_text('🕵️**בודק קישור...**', quote=True)
        if message.command:
            link = message.command[1]
        else:
            link = message.text
        if 'drive.google.com' in link:
            await sent_message.edit(Messages.CLONING.format(link))
            LOGGER.info(f'Copy:{user_id}: {link}')
            msg = await GoogleDrive(user_id).clone(link)
            await sent_message.edit(msg)
        # הוספת בדיקה לקישורי יוטיוב והעברתם לפונקציה המתאימה
        elif 'youtube.com' in link or 'youtu.be' in link:
            LOGGER.info(f'YouTube:{user_id}: {link}')
            await sent_message.edit(Messages.DOWNLOADING.format(link))
            # השתמש בפונקציית utube_dl במקום הורדה רגילה
            result, file_path = await utube_dl(link, False, sent_message)
            if result:
                file_size = os.path.getsize(file_path)
                await sent_message.edit(Messages.DOWNLOADED_SUCCESSFULLY.format(
                    os.path.basename(file_path), humanbytes(file_size)))

                # העלאה ל-Google Drive
                gdrive = GoogleDrive(user_id)
                # זיהוי מימטייפ לפי סיומת הקובץ
                mime_type = mimetypes.guess_type(file_path)[0]
                if not mime_type:
                    ext = os.path.splitext(file_path)[1].lower()
                    if ext in ['.mp4', '.mkv', '.webm']:
                        mime_type = 'video/mp4'
                    elif ext in ['.mp3', '.m4a', '.wav']:
                        mime_type = 'audio/mpeg'
                    else:
                        mime_type = 'application/octet-stream'

                msg = await gdrive.upload_file(file_path, mimeType=mime_type, message=sent_message)
                await sent_message.edit(msg)

                # מחיקת הקובץ לאחר העלאה מוצלחת
                LOGGER.info(f'מוחק: {file_path}')
                os.remove(file_path)
            else:
                await sent_message.edit(Messages.DOWNLOAD_ERROR.format(file_path, link))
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
                    dl_path = DOWNLOAD_DIRECTORY

                LOGGER.info(f'Download:{user_id}: {link}')
                await sent_message.edit(Messages.DOWNLOADING.format(link))

                # העברת אובייקט ההודעה לאפשר עדכוני התקדמות בזמן אמת
                result, file_path = await download_file(link, dl_path, sent_message)
                if result:
                    file_size = os.path.getsize(file_path)
                    await sent_message.edit(Messages.DOWNLOADED_SUCCESSFULLY.format(
                        os.path.basename(file_path), humanbytes(file_size)))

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

                    # העלאה ל-Google Drive עם עדכוני התקדמות
                    gdrive = GoogleDrive(user_id)
                    # העבר את סוג הקובץ המזוהה
                    msg = await gdrive.upload_file(file_path, mimeType=mime_type, message=sent_message)
                    await sent_message.edit(msg)

                    # מחיקת הקובץ לאחר העלאה מוצלחת
                    LOGGER.info(f'מוחק: {file_path}')
                    os.remove(file_path)
                else:
                    await sent_message.edit(Messages.DOWNLOAD_ERROR.format(file_path, link))
            except FloodWait as e:
                await sent_message.edit(f"**⚠️ הגבלת קצב: המתן {e.x} שניות**")
                await asyncio.sleep(e.x)
            except Exception as e:
                LOGGER.error(f"שגיאה בהורדה: {e}")
                await sent_message.edit(f"**❌ שגיאה לא צפויה:** ```{str(e)}```")

@Client.on_message(filters.private & filters.incoming & (filters.document | filters.audio | filters.video | filters.photo) & CustomFilters.auth_users)
async def _telegram_file(client, message):
    """טיפול בקבצים שנשלחים ישירות בטלגרם"""
    user_id = message.from_user.id
    sent_message = await message.reply_text('🕵️**בודק קובץ...**', quote=True)

    try:
        # בדיקת סוג הקובץ
        if message.document:
            file = message.document
        elif message.video:
            file = message.video
        elif message.audio:
            file = message.audio
        elif message.photo:
            file = message.photo[-1]  # בחר בתמונה באיכות הגבוהה ביותר
            file.file_name = f"IMG-{user_id}-{message.id}.png"
            file.mime_type = "image/png"
        else:
            await sent_message.edit("**❌ סוג קובץ לא נתמך**")
            return

        # עדכון לגבי הקובץ שמתקבל
        try:
            file_size = file.file_size
        except:
            file_size = 0

        await sent_message.edit(Messages.DOWNLOAD_TG_FILE.format(
            getattr(file, 'file_name', f"File-{user_id}"),
            humanbytes(file_size),
            getattr(file, 'mime_type', "unknown/type")))
        LOGGER.info(f'Download:{user_id}: {file.file_id}')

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
                percentage = int(current * 100 / total)
                progress_bar = "█" * int(percentage/10) + "░" * (10 - int(percentage/10))

                # חישוב מהירות ממוצעת
                elapsed_time = now - start_time
                if elapsed_time > 0:
                    speed = current / elapsed_time
                    eta = (total - current) / speed if speed > 0 else 0

                    try:
                        await sent_message.edit(
                            f"**⬇️ מוריד מטלגרם...**\n"
                            f"**קובץ:** `{getattr(file, 'file_name', 'Unknown')}`\n"
                            f"**גודל:** `{humanbytes(current)}` / `{humanbytes(total)}`\n"
                            f"**מהירות:** `{humanbytes(speed)}/s`\n"
                            f"**זמן נותר:** `{time_formatter(int(eta))}`\n"
                            f"**התקדמות:** `{percentage}%`\n"
                            f"`[{progress_bar}]`"
                        )
                    except Exception as e:
                        LOGGER.warning(f"שגיאה בעדכון התקדמות הורדה מטלגרם: {e}")

        # הורדת הקובץ מטלגרם עם התקדמות
        file_path = await message.download(
            file_name=os.path.join(DOWNLOAD_DIRECTORY, getattr(file, 'file_name', f"File-{user_id}")),
            progress=progress_callback
        )

        await sent_message.edit(Messages.DOWNLOADED_SUCCESSFULLY.format(
            os.path.basename(file_path), humanbytes(os.path.getsize(file_path))))

        # העלאה ל-Google Drive עם עדכוני התקדמות
        gdrive = GoogleDrive(user_id)
        msg = await gdrive.upload_file(file_path, mimeType=getattr(file, 'mime_type', None), message=sent_message)
        await sent_message.edit(msg)

        # מחיקת הקובץ המקומי
        LOGGER.info(f'מוחק: {file_path}')
        os.remove(file_path)

    except FloodWait as e:
        await sent_message.edit(f"**⚠️ הגבלת קצב: המתן {e.x} שניות**")
        await asyncio.sleep(e.x)
    except RPCError as e:
        LOGGER.error(f"שגיאת RPC: {e}")
        await sent_message.edit(Messages.WENT_WRONG)
    except Exception as e:
        LOGGER.error(f"שגיאה לא צפויה: {e}")
        await sent_message.edit(f"**❌ שגיאה:** ```{str(e)}```")

@Client.on_message(filters.incoming & filters.private & filters.command(BotCommands.YtDl) & CustomFilters.auth_users)
async def _ytdl(client, message):
    """הורדת סרטונים מיוטיוב ומקורות דומים"""
    user_id = message.from_user.id
    if len(message.command) > 1:
        sent_message = await message.reply_text('🕵️**בודק קישור...**', quote=True)
        link = message.command[1]
        audio_only = False

        # בדיקה אם היוזר ביקש רק אודיו
        if len(message.command) > 2 and message.command[2].lower() in ['audio', 'mp3', 'שמע', 'אודיו']:
            audio_only = True

        LOGGER.info(f'YTDL:{user_id}: {link} (audio_only={audio_only})')
        await sent_message.edit(Messages.DOWNLOADING.format(link))

        try:
            # שימוש בפונקציית utube_dl עם תמיכה בעדכוני התקדמות
            result, file_path = await utube_dl(link, audio_only, sent_message)
            if result:
                file_size = os.path.getsize(file_path)
                await sent_message.edit(Messages.DOWNLOADED_SUCCESSFULLY.format(
                    os.path.basename(file_path), humanbytes(file_size)))

                # זיהוי סוג הקובץ לפי הסיומת
                mime_type = None
                if audio_only:
                    mime_type = 'audio/mpeg'
                else:
                    ext = os.path.splitext(file_path)[1].lower()
                    if ext in ['.mp4', '.mkv', '.webm']:
                        mime_type = 'video/mp4'

                # העלאה ל-Google Drive עם עדכוני התקדמות
                gdrive = GoogleDrive(user_id)
                msg = await gdrive.upload_file(file_path, mimeType=mime_type, message=sent_message)
                await sent_message.edit(msg)

                # מחיקת הקובץ המקומי
                LOGGER.info(f'מוחק: {file_path}')
                os.remove(file_path)
            else:
                await sent_message.edit(Messages.DOWNLOAD_ERROR.format(file_path, link))

        except FloodWait as e:
            await sent_message.edit(f"**⚠️ הגבלת קצב: המתן {e.x} שניות**")
            await asyncio.sleep(e.x)
        except Exception as e:
            LOGGER.error(f"שגיאת YTDL: {e}")
            await sent_message.edit(f"**❌ שגיאה:** ```{str(e)}```")
    else:
        await message.reply_text(Messages.PROVIDE_YTDL_LINK, quote=True)
