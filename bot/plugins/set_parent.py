from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.context import get_user_lang
from bot.core.logger import LOGGER
from bot.core.messages import Messages
from bot.core.validators import extract_id_from_gdrive_url

# SESSION import removed - using factory function for CredentialStore
from bot.plugins.filters import CustomFilters
from bot.repositories import ParentFolderRepository
from bot.services.auth import create_credential_store
from bot.services.storage.google_drive_client import GoogleDriveClient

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
    lang = get_user_lang(user_id)
    from bot.helpers.sql_helper import SESSION

    parent_repo = ParentFolderRepository(SESSION)

    if not _has_command_argument(message):
        await _show_current_parent(user_id, parent_repo, message, lang)
        return

    link = _extract_link_from_command(message)

    if _is_clear_command(link):
        await _handle_clear_parent(user_id, parent_repo, message, lang)
        return

    await _handle_set_parent(user_id, link, parent_repo, message, lang)


def _has_command_argument(message) -> bool:
    """Check if message has command argument."""
    return len(message.command) > 1


def _extract_link_from_command(message) -> str:
    """Extract link/command from message."""
    return str(message.command[1])


def _is_clear_command(link: str) -> bool:
    """Check if command is to clear parent folder."""
    return link.lower() == 'clear'


async def _show_current_parent(
    user_id: int, parent_repo: ParentFolderRepository, message, lang: str
) -> None:
    """Display current parent folder setting."""
    parent_id = parent_repo.get(user_id)
    display_id = parent_id if parent_id else 'not set'
    await message.reply_text(
        Messages.current_parent(display_id, lang=lang),
        quote=True,
    )


async def _handle_clear_parent(
    user_id: int, parent_repo: ParentFolderRepository, message, lang: str
) -> None:
    """Clear parent folder setting."""
    parent_repo.delete(user_id)
    await message.reply_text(Messages.parent_clear_success(lang=lang), quote=True)
    LOGGER.info(f'ParentCleared:{user_id}')


async def _handle_set_parent(
    user_id: int, link: str, parent_repo: ParentFolderRepository, message, lang: str
) -> None:
    """Handle setting new parent folder."""
    sent_message = await message.reply_text(Messages.checking_link(lang=lang), quote=True)

    try:
        result_message = await _execute_set_parent(user_id, link, parent_repo, lang)
        await sent_message.edit(result_message)
    except IndexError:
        await sent_message.edit(Messages.invalid_gdrive_url(lang=lang))
    except Exception as e:
        await _handle_set_parent_error(e, sent_message, lang)


async def _execute_set_parent(
    user_id: int, link: str, parent_repo: ParentFolderRepository, lang: str
) -> str:
    """Execute set parent folder using modern services."""
    file_id = extract_id_from_gdrive_url(link)
    is_valid_folder = await _check_if_folder(user_id, file_id)

    if not is_valid_folder:
        return Messages.not_folder_link(lang=lang)

    parent_repo.save(user_id, file_id)
    LOGGER.info(f'SetParent:{user_id}: {file_id}')

    return Messages.parent_set_success(file_id, lang=lang)


async def _check_if_folder(user_id: int, file_id: str) -> bool:
    """Check if the file ID is a folder."""
    credential_store = create_credential_store()
    credentials = await credential_store.get(user_id)

    if credentials is None:
        return False

    client = GoogleDriveClient(credentials=credentials)
    metadata = await client.get_file_metadata(file_id=file_id, fields='mimeType')

    return metadata.get('mimeType') == FOLDER_MIME_TYPE


async def _handle_set_parent_error(error: Exception, sent_message, lang: str) -> None:
    """Handle errors during set parent operation."""
    LOGGER.error(f'SetParent error: {error}', exc_info=True)
    await sent_message.edit(Messages.went_wrong(lang=lang))
