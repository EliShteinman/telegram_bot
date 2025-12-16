import logging

from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.messages import Messages
from bot.helpers.gdrive_utils import GoogleDrive
from bot.plugins.filters import CustomFilters

LOGGER = logging.getLogger(__name__)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.Clone)
    & CustomFilters.auth_users
)
async def _clone(client, message):
    user_id = message.from_user.id
    if len(message.command) > 1:
        link = message.command[1].strip()  # הסרת רווחים מיותרים מהקישור

        # בדיקה בסיסית אם הקישור הוא של Google Drive
        if 'drive.google.com' not in link:
            message.reply_text(Messages.INVALID_GDRIVE_URL, quote=True)
            return

        LOGGER.info(f'Copy:{user_id}: {link}')
        sent_message = message.reply_text(Messages.CLONING.format(link), quote=True)

        try:
            # ביצוע פעולת השכפול עם טיפול בשגיאות
            msg = GoogleDrive(user_id).clone(link)
            sent_message.edit(msg)
        except Exception as e:
            LOGGER.error(f'Clone error: {e}')
            sent_message.edit(Messages.WENT_WRONG)
    else:
        # אם לא סופק קישור, נשלח הודעת שגיאה
        message.reply_text(Messages.PROVIDE_GDRIVE_URL.format(BotCommands.Clone[0]), quote=True)
