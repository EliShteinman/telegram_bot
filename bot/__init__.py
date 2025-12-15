import logging
import os

# Configurable logging level from environment (default: INFO)
# Supports: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()
NUMERIC_LOG_LEVEL = getattr(logging, LOG_LEVEL, logging.INFO)

logging.basicConfig(
    level=NUMERIC_LOG_LEVEL,
    handlers=[logging.FileHandler('log.txt'), logging.StreamHandler()],
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
LOGGER = logging.getLogger(__name__)

# Reduce noise from libraries (unless DEBUG mode)
if NUMERIC_LOG_LEVEL > logging.DEBUG:
    logging.getLogger('pyrogram').setLevel(logging.WARNING)
    logging.getLogger('googleapiclient').setLevel(logging.WARNING)
    logging.getLogger('google.auth').setLevel(logging.WARNING)
else:
    # In DEBUG mode, allow library logs but still filter some noise
    logging.getLogger('pyrogram').setLevel(logging.INFO)
    logging.getLogger('urllib3').setLevel(logging.INFO)

LOGGER.info(f'Logging initialized at level: {LOG_LEVEL}')


ENV = bool(os.environ.get('ENV', False))
try:
    if ENV:
        BOT_TOKEN = os.environ.get('BOT_TOKEN')
        APP_ID = int(os.environ.get('APP_ID', 0))
        API_HASH = os.environ.get('API_HASH')
        DATABASE_URL = os.environ.get('DATABASE_URL')
        SUDO_USERS = os.environ.get('SUDO_USERS', '')
        SUPPORT_CHAT_LINK = os.environ.get('SUPPORT_CHAT_LINK', '')
        DOWNLOAD_DIRECTORY = os.environ.get('DOWNLOAD_DIRECTORY', './downloads/')
        G_DRIVE_CLIENT_ID = os.environ.get('G_DRIVE_CLIENT_ID')
        G_DRIVE_CLIENT_SECRET = os.environ.get('G_DRIVE_CLIENT_SECRET')
    else:
        from bot.config import config

        BOT_TOKEN = config.BOT_TOKEN
        APP_ID = config.APP_ID
        API_HASH = config.API_HASH
        DATABASE_URL = config.DATABASE_URL
        SUDO_USERS = config.SUDO_USERS
        SUPPORT_CHAT_LINK = config.SUPPORT_CHAT_LINK
        DOWNLOAD_DIRECTORY = config.DOWNLOAD_DIRECTORY
        G_DRIVE_CLIENT_ID = config.G_DRIVE_CLIENT_ID
        G_DRIVE_CLIENT_SECRET = config.G_DRIVE_CLIENT_SECRET

    # המרת רשימת המשתמשים המורשים למספרים
    if SUDO_USERS and isinstance(SUDO_USERS, str):
        SUDO_USERS = list(set(int(x) for x in SUDO_USERS.split()))
    else:
        SUDO_USERS = []

    # הסרת כפילויות
    SUDO_USERS = list(set(SUDO_USERS))

except Exception as e:
    LOGGER.error(f'שגיאה בטעינת הגדרות: {e}')
    exit(1)
