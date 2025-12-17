import logging

from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.messages import Messages
from bot.core.validators import extract_id_from_gdrive_url, is_gdrive_link
# SESSION import removed - using factory function for CredentialStore
from bot.plugins.filters import CustomFilters
from bot.repositories.parent_folder_repository import ParentFolderRepository
from bot.services.auth import create_credential_store
from bot.services.storage.clone_service import CloneService

LOGGER = logging.getLogger(__name__)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.Clone)
    & CustomFilters.auth_users
)
async def _clone(client, message):
    user_id = message.from_user.id

    if not _has_link_argument(message):
        await _send_missing_link_error(message)
        return

    link = _extract_link_from_command(message)

    if not _is_valid_gdrive_link(link):
        await _send_invalid_link_error(message)
        return

    await _perform_clone_operation(user_id, link, message)


def _has_link_argument(message) -> bool:
    """Check if message has link argument."""
    return len(message.command) > 1


async def _send_missing_link_error(message) -> None:
    """Send error message when link is missing."""
    await message.reply_text(Messages.PROVIDE_GDRIVE_URL.format(BotCommands.Clone[0]), quote=True)


def _extract_link_from_command(message) -> str:
    """Extract and clean link from command."""
    return message.command[1].strip()


def _is_valid_gdrive_link(link: str) -> bool:
    """Validate if link is a Google Drive URL."""
    return is_gdrive_link(link)


async def _send_invalid_link_error(message) -> None:
    """Send error message for invalid Google Drive link."""
    await message.reply_text(Messages.INVALID_GDRIVE_URL, quote=True)


async def _perform_clone_operation(user_id: int, link: str, message) -> None:
    """Execute the clone operation with proper error handling."""
    LOGGER.info(f'Copy:{user_id}: {link}')
    sent_message = await message.reply_text(Messages.CLONING.format(link), quote=True)

    try:
        result_message = await _execute_clone(user_id, link)
        await sent_message.edit(result_message)
    except Exception as e:
        await _handle_clone_error(e, sent_message)


async def _execute_clone(user_id: int, link: str) -> str:
    """Execute clone using modern services."""
    credential_store = create_credential_store()
    clone_service = await CloneService.create_for_user(user_id, credential_store)

    if clone_service is None:
        return Messages.WENT_WRONG

    return await _clone_file_or_folder(clone_service, link, user_id)


async def _clone_file_or_folder(clone_service: CloneService, link: str, user_id: int) -> str:
    """Clone file or folder based on the link."""
    file_id = extract_id_from_gdrive_url(link)
    parent_repo = ParentFolderRepository(SESSION)
    parent_id = parent_repo.get(user_id) or 'root'

    result = await clone_service.clone_file(file_id=file_id, dest_parent_id=parent_id)

    return f'✅ **Successfully cloned!**\n\n📄 **Name:** {result.name}\n🆔 **ID:** {result.id}'


async def _handle_clone_error(error: Exception, sent_message) -> None:
    """Handle errors during clone operation."""
    LOGGER.error(f'Clone error: {error}', exc_info=True)
    await sent_message.edit(Messages.WENT_WRONG)
