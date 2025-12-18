import logging

from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.messages import Messages
from bot.core.validators import extract_id_from_gdrive_url
from bot.plugins.filters import CustomFilters
from bot.services.auth import create_credential_store
from bot.services.storage.delete_service import DeleteService

LOGGER = logging.getLogger(__name__)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.Delete)
    & CustomFilters.auth_users
)
async def _delete(client, message):
    user_id = message.from_user.id
    link = await _extract_link_from_message(message)

    if link is None:
        await _send_missing_link_error(message)
        return

    await _perform_delete_operation(user_id, link, message)


async def _extract_link_from_message(message) -> str | None:
    """Extract Google Drive link from message or reply."""
    if _has_command_argument(message):
        return message.command[1]

    if _has_reply_with_url(message):
        return _extract_url_from_reply(message)

    return None


def _has_command_argument(message) -> bool:
    """Check if message has command argument."""
    return len(message.command) > 1


def _has_reply_with_url(message) -> bool:
    """Check if message has reply with URL entities."""
    return (
        message.reply_to_message
        and hasattr(message.reply_to_message, 'entities')
        and message.reply_to_message.entities
    )


def _extract_url_from_reply(message) -> str | None:
    """Extract URL from reply message entities."""
    entities = message.reply_to_message.entities

    if len(entities) > 1 and hasattr(entities[1], 'url'):
        return entities[1].url

    if entities and hasattr(entities[0], 'url'):
        return entities[0].url

    return None


async def _send_missing_link_error(message) -> None:
    """Send error message when link is missing."""
    await message.reply_text(Messages.PROVIDE_GDRIVE_URL.format(BotCommands.Delete[0]), quote=True)


async def _perform_delete_operation(user_id: int, link: str, message) -> None:
    """Execute the delete operation with proper error handling."""
    sent_message = await message.reply_text('🕵️**Checking Link...**', quote=True)
    LOGGER.info(f'Delete:{user_id}: {link}')

    try:
        result_message = await _execute_delete(user_id, link)
        await sent_message.edit(result_message)
    except Exception as e:
        await _handle_delete_error(e, sent_message)


async def _execute_delete(user_id: int, link: str) -> str:
    """Execute delete using modern services."""
    credential_store = create_credential_store()
    delete_service = await DeleteService.create_for_user(user_id, credential_store)

    if delete_service is None:
        return Messages.WENT_WRONG

    file_id = extract_id_from_gdrive_url(link)
    success = await delete_service.delete_file(file_id)

    return _format_delete_result(success)


def _format_delete_result(success: bool) -> str:
    """Format delete operation result message."""
    if success:
        return '✅ **File deleted successfully!**'
    return '❌ **File not found or already deleted**'


async def _handle_delete_error(error: Exception, sent_message) -> None:
    """Handle errors during delete operation."""
    LOGGER.error(f'Delete error: {error}', exc_info=True)
    await sent_message.edit(Messages.WENT_WRONG)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.EmptyTrash)
    & CustomFilters.auth_users
)
async def _emptyTrash(client, message):
    user_id = message.from_user.id
    await _perform_empty_trash_operation(user_id, message)


async def _perform_empty_trash_operation(user_id: int, message) -> None:
    """Execute empty trash operation."""
    LOGGER.info(f'EmptyTrash: {user_id}')

    try:
        result_message = await _execute_empty_trash(user_id)
        await message.reply_text(result_message, quote=True)
    except Exception as e:
        await _handle_empty_trash_error(e, message)


async def _execute_empty_trash(user_id: int) -> str:
    """Execute empty trash using modern services."""
    credential_store = create_credential_store()
    delete_service = await DeleteService.create_for_user(user_id, credential_store)

    if delete_service is None:
        return Messages.WENT_WRONG

    success = await delete_service.empty_trash()
    return _format_empty_trash_result(success)


def _format_empty_trash_result(success: bool) -> str:
    """Format empty trash operation result message."""
    if success:
        return '✅ **Trash emptied successfully!**'
    return '❌ **Failed to empty trash**'


async def _handle_empty_trash_error(error: Exception, message) -> None:
    """Handle errors during empty trash operation."""
    LOGGER.error(f'Empty trash error: {error}', exc_info=True)
    await message.reply_text(Messages.WENT_WRONG, quote=True)
