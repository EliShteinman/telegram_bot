import os
import sys
import signal
import logging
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
def signal_handler(signal, frame):
    LOGGER.info('בוט עצר (קיבל אות סיום)!')
    sys.exit(0)

if __name__ == "__main__":
    # וידוא שתיקיית ההורדות קיימת
    if not os.path.isdir(DOWNLOAD_DIRECTORY):
        os.makedirs(DOWNLOAD_DIRECTORY)

    # הגדרת טיפול באותות סיום
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # הגדרת הפלאגינים
    plugins = dict(
        root="bot/plugins"
    )

    # יצירת והפעלת הלקוח
    try:
        app = Client(
            "G-DriveBot",
            bot_token=BOT_TOKEN,
            api_id=APP_ID,
            api_hash=API_HASH,
            plugins=plugins,
            parse_mode="HTML",  # הפעלת פורמט HTML להודעות
            workdir=DOWNLOAD_DIRECTORY
        )
        LOGGER.info('מתחיל את הבוט!')
        app.run()
    except Exception as e:
        LOGGER.error(f'שגיאה בהפעלת הבוט: {e}')
    finally:
        LOGGER.info('הבוט עצר!')
