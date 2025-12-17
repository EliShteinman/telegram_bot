import logging

from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.messages import Messages
from bot.helpers.gdrive_utils import GoogleDrive
from bot.helpers.sql_helper import SESSION
from bot.plugins.filters import CustomFilters
from bot.repositories import ParentFolderRepository

LOGGER = logging.getLogger(__name__)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.SetFolder)
    & CustomFilters.auth_users
)
async def _set_parent(client, message):
    """
    הגדרת תיקיית אב ב-Google Drive או הצגת התיקייה הנוכחית או ניקוי הגדרה קיימת.
    """
    user_id = message.from_user.id
    parent_repo = ParentFolderRepository(SESSION)
    if len(message.command) > 1:
        link = message.command[1]
        # בדיקה האם נדרש לנקות את התיקייה (בדיקה מדויקת יותר)
        if link.lower() == 'clear':
            parent_repo.delete(user_id)
            await message.reply_text(Messages.PARENT_CLEAR_SUCCESS, quote=True)
            LOGGER.info(f'ParentCleared:{user_id}')
        else:
            sent_message = await message.reply_text('🕵️**בודק את הקישור...**', quote=True)
            gdrive = GoogleDrive(user_id)
            try:
                result, file_id = await gdrive.checkFolderLink(link)
                if result:
                    parent_repo.save(user_id, file_id)
                    LOGGER.info(f'SetParent:{user_id}: {file_id}')
                    await sent_message.edit(
                        Messages.PARENT_SET_SUCCESS.format(file_id, BotCommands.SetFolder[0])
                    )
                else:
                    await sent_message.edit(file_id)
            except IndexError:
                await sent_message.edit(Messages.INVALID_GDRIVE_URL)
            except Exception as e:
                LOGGER.error(f'SetParent error: {e}')
                await sent_message.edit(f'**שגיאה:** ```{str(e)}```')
    else:
        # הצגת התיקייה הנוכחית
        parent_id = parent_repo.get(user_id)
        await message.reply_text(
            Messages.CURRENT_PARENT.format(
                parent_id if parent_id else 'לא מוגדר', BotCommands.SetFolder[0]
            ),
            quote=True,
        )
