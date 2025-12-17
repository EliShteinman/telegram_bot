import asyncio
import html
import logging
import os
import shutil
from os import execl
from sys import executable

from pyrogram import Client, filters
from pyrogram.errors import FloodWait, RPCError

from bot import DOWNLOAD_DIRECTORY, SUDO_USERS
from bot.core.config import settings

LOGGER = logging.getLogger(__name__)


@Client.on_message(
    filters.private & filters.incoming & filters.command(['log']) & filters.user(SUDO_USERS),
    group=2,
)
async def _send_log(client, message):
    """שולח את קובץ היומן למשתמש מורשה"""
    log_file = str(settings.LOG_FILE)

    # בדיקה אם קובץ היומן קיים
    if not os.path.exists(log_file):
        await message.reply_text(f'❌ **קובץ היומן לא נמצא!**\n__נתיב: {log_file}__', quote=True)
        return

    try:
        # שולח הודעת מצב
        status_message = await message.reply_text('📤 **שולח את קובץ היומן...**', quote=True)

        # שליחת הקובץ
        with open(log_file, 'rb') as f:
            await client.send_document(
                message.chat.id, document=f, file_name=f.name, reply_to_message_id=message.id
            )
        LOGGER.info(f'Log file sent to {message.from_user.id}')

        # עדכון הודעת המצב
        await status_message.edit('✅ **קובץ היומן נשלח בהצלחה!**')

    except FloodWait as e:
        LOGGER.warning(f'FloodWait error: {e.x} seconds')
        await message.reply_text(f'⚠️ **התגלתה הגבלת קצב. יש לחכות {e.x} שניות**', quote=True)
        await asyncio.sleep(e.x)
    except RPCError as e:
        LOGGER.error(f'RPC Error: {e}')
        await message.reply_text(f'❌ **שגיאת API:** `{html.escape(str(e))}`', quote=True)
    except Exception as e:
        LOGGER.error(f'Unexpected error: {e}')
        await message.reply_text(f'❌ **שגיאה לא צפויה:** `{html.escape(str(e))}`', quote=True)


@Client.on_message(
    filters.private & filters.incoming & filters.command(['restart']) & filters.user(SUDO_USERS),
    group=2,
)
async def _restart(client, message):
    """מאפשר הפעלה מחדש של הבוט למשתמשים מורשים"""
    restart_message = await message.reply_text('🔄 **מפעיל מחדש את הבוט...**', quote=True)

    try:
        # מחיקת תיקיית ההורדות אם היא קיימת
        if os.path.exists(DOWNLOAD_DIRECTORY):
            shutil.rmtree(DOWNLOAD_DIRECTORY)
            LOGGER.info('Deleted DOWNLOAD_DIRECTORY successfully.')

        # יצירת תיקייה חדשה
        os.makedirs(DOWNLOAD_DIRECTORY, exist_ok=True)
        LOGGER.info('Created new DOWNLOAD_DIRECTORY.')

        await restart_message.edit('♻️ **הבוט מופעל מחדש בהצלחה!**')
        LOGGER.info(f'{message.from_user.id}: Restarting...')

        # הפעלה מחדש של הבוט
        execl(executable, executable, '-m', 'bot')

    except Exception as e:
        LOGGER.error(f'Restart error: {e}')
        await restart_message.edit(f'❌ **שגיאה בהפעלה מחדש:** `{html.escape(str(e))}`')
