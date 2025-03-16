import os
import sys
import signal
import logging
import asyncio
from pyrogram import Client
from pyrogram.types import BotCommand
from bot import (
    APP_ID,
    API_HASH,
    BOT_TOKEN,
    DOWNLOAD_DIRECTORY
)

# הגדרת לוגר מתקדמת יותר
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("log.txt"),
        logging.StreamHandler()
    ]
)
LOGGER = logging.getLogger(__name__)
logging.getLogger("pyrogram").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

# טיפול באותות סיום תהליך
def signal_handler(sig, frame):
    LOGGER.info('בוט עצר (קיבל אות סיום)!')
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# וידוא שתיקיית ההורדות קיימת
if not os.path.isdir(DOWNLOAD_DIRECTORY):
    os.makedirs(DOWNLOAD_DIRECTORY)

plugins = dict(
    root="bot/plugins"
)

async def main():
    try:
        app = Client(
            "G-DriveBot",
            bot_token=BOT_TOKEN,
            api_id=APP_ID,
            api_hash=API_HASH,
            plugins=plugins,
            workdir=DOWNLOAD_DIRECTORY
        )

        # התחלת הלקוח
        await app.start()

        # הגדרת רשימת הפקודות לבוט עם אובייקטי BotCommand
        commands = [
            BotCommand("start", "התחלת השימוש בבוט"),
            BotCommand("help", "מידע ועזרה"),
            BotCommand("download", "הורדת קבצים מקישורים ישירים"),
            BotCommand("ytdl", "הורדת סרטונים מיוטיוב"),
            BotCommand("auth", "אימות לחשבון Google Drive"),
            BotCommand("revoke", "ביטול הרשאה לחשבון Google Drive"),
            BotCommand("setfolder", "הגדרת תיקייה מותאמת אישית"),
            BotCommand("delete", "מחיקת קבצים ב-Google Drive"),
            BotCommand("emptytrash", "ריקון אשפת Google Drive"),
            BotCommand("copy", "שכפול קבצים ב-Google Drive"),
            BotCommand("log", "קבלת קובץ היומן"),
            BotCommand("restart", "הפעלה מחדש של הבוט")
        ]
        await app.set_bot_commands(commands)
        LOGGER.info("פקודות הבוט הוגדרו בהצלחה")
        LOGGER.info('מתחיל את הבוט!')

        # החזקת הבוט פעיל עד לקבלת אות סיום
        await asyncio.get_running_loop().create_future()
        await app.stop()
    except Exception as e:
        LOGGER.error(f"שגיאה במהלך הרצת הבוט: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
