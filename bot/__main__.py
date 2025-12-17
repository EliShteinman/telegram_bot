import asyncio
import logging
import os
import signal
import sys

from pyrogram import Client
from pyrogram.types import BotCommand

from bot import API_HASH, APP_ID, BOT_TOKEN, DOWNLOAD_DIRECTORY

# Logger for this module (configured by bot.core.logger)
LOGGER = logging.getLogger(__name__)


# Handle process termination signals
def signal_handler(sig, frame):
    LOGGER.info('Bot stopped (received termination signal)')
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# וידוא שתיקיית ההורדות קיימת
if not os.path.isdir(DOWNLOAD_DIRECTORY):
    os.makedirs(DOWNLOAD_DIRECTORY)

plugins = dict(root='bot/plugins')


async def main():
    try:
        app = Client(
            'G-DriveBot',
            bot_token=BOT_TOKEN,
            api_id=APP_ID,
            api_hash=API_HASH,
            plugins=plugins,
            workdir=DOWNLOAD_DIRECTORY,
        )

        # התחלת הלקוח
        await app.start()

        # הגדרת רשימת הפקודות לבוט עם אובייקטי BotCommand
        commands = [
            BotCommand('start', 'התחלת השימוש בבוט'),
            BotCommand('help', 'מידע ועזרה'),
            BotCommand('download', 'הורדת קבצים מקישורים ישירים'),
            BotCommand('ytdl', 'הורדת סרטונים מיוטיוב'),
            BotCommand('auth', 'אימות לחשבון Google Drive'),
            BotCommand('revoke', 'ביטול הרשאה לחשבון Google Drive'),
            BotCommand('setfolder', 'הגדרת תיקייה מותאמת אישית'),
            BotCommand('delete', 'מחיקת קבצים ב-Google Drive'),
            BotCommand('emptytrash', 'ריקון אשפת Google Drive'),
            BotCommand('copy', 'שכפול קבצים ב-Google Drive'),
            BotCommand('log', 'קבלת קובץ היומן'),
            BotCommand('restart', 'הפעלה מחדש של הבוט'),
        ]
        await app.set_bot_commands(commands)
        LOGGER.info('Bot commands configured successfully')
        LOGGER.info('Starting the bot')

        # החזקת הבוט פעיל עד לקבלת אות סיום
        await asyncio.get_running_loop().create_future()
        await app.stop()
    except Exception as e:
        LOGGER.error(f'Error during bot execution: {e}')
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
