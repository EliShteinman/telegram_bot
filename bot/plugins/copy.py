from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.context import get_user_lang
from bot.core.logger import LOGGER
from bot.core.messages import Messages
from bot.core.validators import extract_id_from_gdrive_url, is_gdrive_link
from bot.helpers.sql_helper import SESSION
from bot.plugins.filters import CustomFilters
from bot.repositories.parent_folder_repository import ParentFolderRepository
from bot.services.auth import create_credential_store
from bot.services.storage.clone_service import CloneService


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.Clone)
    & CustomFilters.auth_users
)
async def _clone(client, message):
    user_id = message.from_user.id
    lang = get_user_lang(user_id)

    if not _has_link_argument(message):
        await _send_missing_link_error(message, lang)
        return

    link = _extract_link_from_command(message)

    if not _is_valid_gdrive_link(link):
        await _send_invalid_link_error(message, lang)
        return

    await _perform_clone_operation(user_id, link, message, lang)


def _has_link_argument(message) -> bool:
    """Check if message has link argument."""
    return len(message.command) > 1


async def _send_missing_link_error(message, lang: str) -> None:
    """Send error message when link is missing."""
    await message.reply_text(
        Messages.provide_gdrive_url(BotCommands.Clone[0], lang=lang), quote=True
    )


def _extract_link_from_command(message) -> str:
    """Extract and clean link from command."""
    return str(message.command[1]).strip()


def _is_valid_gdrive_link(link: str) -> bool:
    """Validate if link is a Google Drive URL."""
    return is_gdrive_link(link)


async def _send_invalid_link_error(message, lang: str) -> None:
    """Send error message for invalid Google Drive link."""
    await message.reply_text(Messages.invalid_gdrive_url(lang=lang), quote=True)


async def _perform_clone_operation(user_id: int, link: str, message, lang: str) -> None:
    """Execute the clone operation with proper error handling."""
    LOGGER.info(f'Copy:{user_id}: {link}')
    sent_message = await message.reply_text(Messages.cloning(link, lang=lang), quote=True)

    try:
        result_message = await _execute_clone(user_id, link, lang)
        await sent_message.edit(result_message)
    except Exception as e:
        await _handle_clone_error(e, sent_message, lang)


async def _execute_clone(user_id: int, link: str, lang: str) -> str:
    """Execute clone using modern services."""
    credential_store = create_credential_store()
    clone_service = await CloneService.create_for_user(user_id, credential_store)

    if clone_service is None:
        return Messages.went_wrong(lang=lang)

    return await _clone_file_or_folder(clone_service, link, user_id, lang)


async def _clone_file_or_folder(
    clone_service: CloneService, link: str, user_id: int, lang: str
) -> str:
    """Clone file or folder based on the link."""
    file_id = extract_id_from_gdrive_url(link)
    parent_repo = ParentFolderRepository(SESSION)
    parent_id = parent_repo.get(user_id) or 'root'

    result = await clone_service.clone_file(file_id=file_id, dest_parent_id=parent_id)

    return Messages.clone_success(result.name, result.id, lang=lang)


async def _handle_clone_error(error: Exception, sent_message, lang: str) -> None:
    """Handle errors during clone operation."""
    LOGGER.error(f'Clone error: {error}', exc_info=True)
    await sent_message.edit(Messages.went_wrong(lang=lang))
