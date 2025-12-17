import html
import logging

from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.messages import Messages
from bot.core.validators import extract_id_from_gdrive_url
# SESSION import removed - using factory function for CredentialStore
from bot.plugins.filters import CustomFilters
from bot.repositories import ParentFolderRepository
from bot.services.auth import create_credential_store
from bot.services.storage.google_drive_client import GoogleDriveClient

LOGGER = logging.getLogger(__name__)

FOLDER_MIME_TYPE = 'application/vnd.google-apps.folder'


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.SetFolder)
    & CustomFilters.auth_users
)
async def _set_parent(client, message):
    """Set parent folder in Google Drive or show current folder or clear setting."""
    user_id = message.from_user.id
    parent_repo = ParentFolderRepository(SESSION)

    if not _has_command_argument(message):
        await _show_current_parent(user_id, parent_repo, message)
        return

    link = _extract_link_from_command(message)

    if _is_clear_command(link):
        await _handle_clear_parent(user_id, parent_repo, message)
        return

    await _handle_set_parent(user_id, link, parent_repo, message)


def _has_command_argument(message) -> bool:
    """Check if message has command argument."""
    return len(message.command) > 1


def _extract_link_from_command(message) -> str:
    """Extract link/command from message."""
    return message.command[1]


def _is_clear_command(link: str) -> bool:
    """Check if command is to clear parent folder."""
    return link.lower() == 'clear'


async def _show_current_parent(user_id: int, parent_repo: ParentFolderRepository, message) -> None:
    """Display current parent folder setting."""
    parent_id = parent_repo.get(user_id)
    display_id = parent_id if parent_id else 'לא מוגדר'
    await message.reply_text(
        Messages.CURRENT_PARENT.format(display_id, BotCommands.SetFolder[0]),
        quote=True,
    )


async def _handle_clear_parent(user_id: int, parent_repo: ParentFolderRepository, message) -> None:
    """Clear parent folder setting."""
    parent_repo.delete(user_id)
    await message.reply_text(Messages.PARENT_CLEAR_SUCCESS, quote=True)
    LOGGER.info(f'ParentCleared:{user_id}')


async def _handle_set_parent(
    user_id: int, link: str, parent_repo: ParentFolderRepository, message
) -> None:
    """Handle setting new parent folder."""
    sent_message = await message.reply_text('🕵️**בודק את הקישור...**', quote=True)

    try:
        result_message = await _execute_set_parent(user_id, link, parent_repo)
        await sent_message.edit(result_message)
    except IndexError:
        await sent_message.edit(Messages.INVALID_GDRIVE_URL)
    except Exception as e:
        await _handle_set_parent_error(e, sent_message)


async def _execute_set_parent(user_id: int, link: str, parent_repo: ParentFolderRepository) -> str:
    """Execute set parent folder using modern services."""
    file_id = extract_id_from_gdrive_url(link)
    is_valid_folder = await _check_if_folder(user_id, file_id)

    if not is_valid_folder:
        return Messages.NOT_FOLDER_LINK

    parent_repo.save(user_id, file_id)
    LOGGER.info(f'SetParent:{user_id}: {file_id}')

    return Messages.PARENT_SET_SUCCESS.format(file_id, BotCommands.SetFolder[0])


async def _check_if_folder(user_id: int, file_id: str) -> bool:
    """Check if the file ID is a folder."""
    credential_store = create_credential_store()
    credentials = await credential_store.get(user_id)

    if credentials is None:
        return False

    client = GoogleDriveClient(credentials=credentials)
    metadata = await client.get_file_metadata(file_id=file_id, fields='mimeType')

    return metadata.get('mimeType') == FOLDER_MIME_TYPE


async def _handle_set_parent_error(error: Exception, sent_message) -> None:
    """Handle errors during set parent operation."""
    LOGGER.error(f'SetParent error: {error}', exc_info=True)
    await sent_message.edit(f'**שגיאה:** `{html.escape(str(error))}`')
