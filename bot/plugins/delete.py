from pyrogram import Client, filters

from bot.core.constants import BotCommands
from bot.core.context import get_user_lang
from bot.core.logger import LOGGER
from bot.core.messages import Messages
from bot.core.validators import extract_id_from_gdrive_url
from bot.plugins.filters import CustomFilters
from bot.services.auth import create_credential_store
from bot.services.storage.delete_service import DeleteService


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.Delete)
    & CustomFilters.auth_users
)
async def _delete(client, message):
    user_id = message.from_user.id
    lang = get_user_lang(user_id)
    link = await _extract_link_from_message(message)

    if link is None:
        await _send_missing_link_error(message, lang)
        return

    await _perform_delete_operation(user_id, link, message, lang)


async def _extract_link_from_message(message) -> str | None:
    """Extract Google Drive link from message or reply."""
    if _has_command_argument(message):
        return str(message.command[1])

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
        return str(entities[1].url)

    if entities and hasattr(entities[0], 'url'):
        return str(entities[0].url)

    return None


async def _send_missing_link_error(message, lang: str) -> None:
    """Send error message when link is missing."""
    await message.reply_text(
        Messages.provide_gdrive_url(BotCommands.Delete[0], lang=lang), quote=True
    )


async def _perform_delete_operation(user_id: int, link: str, message, lang: str) -> None:
    """Execute the delete operation with proper error handling."""
    sent_message = await message.reply_text(Messages.checking_link(lang=lang), quote=True)
    LOGGER.info(f'Delete:{user_id}: {link}')

    try:
        result_message = await _execute_delete(user_id, link, lang)
        await sent_message.edit(result_message)
    except Exception as e:
        await _handle_delete_error(e, sent_message, lang)


async def _execute_delete(user_id: int, link: str, lang: str) -> str:
    """Execute delete using modern services."""
    credential_store = create_credential_store()
    delete_service = await DeleteService.create_for_user(user_id, credential_store)

    if delete_service is None:
        return Messages.went_wrong(lang=lang)

    file_id = extract_id_from_gdrive_url(link)
    success = await delete_service.delete_file(file_id)

    return _format_delete_result(success, lang)


def _format_delete_result(success: bool, lang: str) -> str:
    """Format delete operation result message."""
    if success:
        return Messages.deleted_successfully('file', lang=lang)
    return Messages.file_not_found_message('file', lang=lang)


async def _handle_delete_error(error: Exception, sent_message, lang: str) -> None:
    """Handle errors during delete operation."""
    LOGGER.error(f'Delete error: {error}', exc_info=True)
    await sent_message.edit(Messages.went_wrong(lang=lang))


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.EmptyTrash)
    & CustomFilters.auth_users
)
async def _empty_trash(client, message):
    user_id = message.from_user.id
    lang = get_user_lang(user_id)
    await _perform_empty_trash_operation(user_id, message, lang)


async def _perform_empty_trash_operation(user_id: int, message, lang: str) -> None:
    """Execute empty trash operation."""
    LOGGER.info(f'EmptyTrash: {user_id}')

    try:
        result_message = await _execute_empty_trash(user_id, lang)
        await message.reply_text(result_message, quote=True)
    except Exception as e:
        await _handle_empty_trash_error(e, message, lang)


async def _execute_empty_trash(user_id: int, lang: str) -> str:
    """Execute empty trash using modern services."""
    credential_store = create_credential_store()
    delete_service = await DeleteService.create_for_user(user_id, credential_store)

    if delete_service is None:
        return Messages.went_wrong(lang=lang)

    success = await delete_service.empty_trash()
    return _format_empty_trash_result(success, lang)


def _format_empty_trash_result(success: bool, lang: str) -> str:
    """Format empty trash operation result message."""
    if success:
        return Messages.empty_trash(lang=lang)
    return Messages.went_wrong(lang=lang)


async def _handle_empty_trash_error(error: Exception, message, lang: str) -> None:
    """Handle errors during empty trash operation."""
    LOGGER.error(f'Empty trash error: {error}', exc_info=True)
    await message.reply_text(Messages.went_wrong(lang=lang), quote=True)
