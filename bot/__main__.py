import os
import sys
import signal
import logging
import asyncio
from pyrogram import Client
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

        # התחלת הלקוח (client)
        await app.start()

        # הגדרת רשימת הפקודות לבוט (Auto-complete)
        commands = [
            ("start", "התחלת השימוש בבוט"),
            ("help", "מידע ועזרה"),
            ("download", "הורדת קבצים מקישורים ישירים"),
            ("ytdl", "הורדת סרטונים מיוטיוב"),
            ("auth", "אימות לחשבון Google Drive"),
            ("revoke", "ביטול הרשאה לחשבון Google Drive"),
            ("setfolder", "הגדרת תיקייה מותאמת אישית"),
            ("delete", "מחיקת קבצים ב-Google Drive"),
            ("emptyTrash", "ריקון אשפת Google Drive"),
            ("copy", "שכפול קבצים ב-Google Drive"),
            ("log", "קבלת קובץ היומן"),
            ("restart", "הפעלה מחדש של הבוט")
        ]
        result = await app.set_bot_commands(commands)
        LOGGER.info(f"פקודות הבוט הוגדרו בהצלחה: {result}")
        LOGGER.info('מתחיל את הבוט!')

        # החזקת הבוט פעיל (idle) עד לקבלת אות סיום
        await app.idle()
        await app.stop()
    except Exception as e:
        LOGGER.error(f"שגיאה במהלך הרצת הבוט: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
