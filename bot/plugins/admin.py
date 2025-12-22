"""
Admin Plugin - Thin handlers for administrative commands.

Registers Pyrogram handlers for admin-only commands and delegates
business logic to AdminController.
"""

import asyncio
import html
from pathlib import Path

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot import DOWNLOAD_DIRECTORY, SUDO_USERS
from bot.controllers.admin_controller import AdminController
from bot.core.config import settings
from bot.core.context import get_user_lang
from bot.core.logger import LOGGER, is_debug_enabled, set_logging_level
from bot.core.messages import Messages

# Initialize controller
_admin_controller = AdminController(
    settings=settings,
    download_dir=Path(DOWNLOAD_DIRECTORY),
    logger=LOGGER,
)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(['log', 'logs'])
    & filters.user(SUDO_USERS),  # type: ignore[arg-type]
    group=2,
)
async def send_log_handler(client: Client, message: Message) -> None:
    """Handler for /log command - shows log selection menu."""
    lang = get_user_lang(message.from_user.id)

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(Messages.log_app_button(lang=lang), callback_data='log_app'),
                InlineKeyboardButton(
                    Messages.log_error_button(lang=lang), callback_data='log_errors'
                ),
            ]
        ]
    )

    await message.reply_text(
        Messages.log_selection(lang=lang),
        quote=True,
        reply_markup=keyboard,
    )


# Callback query filter for log selection
log_callback_filter = filters.create(lambda _, __, query: query.data.startswith('log_'))


@Client.on_callback_query(log_callback_filter & filters.user(SUDO_USERS))  # type: ignore[arg-type]
async def handle_log_selection(client: Client, callback_query) -> None:
    """Handle log file selection callback."""
    lang = get_user_lang(callback_query.from_user.id)
    log_type = callback_query.data.split('_')[1]  # 'app' or 'errors'
    log_file = 'logs/app.log' if log_type == 'app' else 'logs/errors.log'

    # Answer callback to remove loading state
    await callback_query.answer()

    # Check if log file exists (wrapped in executor to avoid blocking)
    log_path = Path(log_file)
    if not await asyncio.to_thread(log_path.exists):
        await callback_query.message.edit_text(Messages.log_not_found(log_file, lang=lang))
        return

    try:
        # Send the log file (Pyrogram accepts path string, no need to open file)
        status_msg = await callback_query.message.edit_text(Messages.log_sending(lang=lang))
        await client.send_document(
            callback_query.message.chat.id,
            document=str(log_path),
            file_name=log_path.name,
            reply_to_message_id=callback_query.message.id,
        )
        await status_msg.edit(Messages.log_sent_success(lang=lang))
        LOGGER.info(
            f'Log file sent: {log_type} to user {callback_query.from_user.id}',
            extra={'log_type': log_type, 'user_id': callback_query.from_user.id},
        )
    except Exception as e:
        LOGGER.error(f'Error sending log file: {e}', exc_info=True)
        await callback_query.message.edit_text(Messages.log_error(html.escape(str(e)), lang=lang))


@Client.on_message(
    filters.private & filters.incoming & filters.command(['restart']) & filters.user(SUDO_USERS),  # type: ignore[arg-type]
    group=2,
)
async def restart_handler(client: Client, message: Message) -> None:
    """Handler for /restart command - restarts bot for authorized users."""
    lang = get_user_lang(message.from_user.id)
    restart_msg = await message.reply_text(Messages.restart_in_progress(lang=lang), quote=True)

    try:
        await _execute_restart(message, restart_msg, lang)
    except Exception as e:
        await _handle_restart_error(restart_msg, e, lang)


async def _execute_restart(message: Message, status_msg: Message, lang: str) -> None:
    """Execute bot restart."""
    if not _admin_controller.prepare_restart():
        raise RuntimeError('Failed to prepare for restart')

    await status_msg.edit(Messages.restart_success(lang=lang))
    _admin_controller.execute_restart(message.from_user.id)


async def _handle_restart_error(status_msg: Message, error: Exception, lang: str) -> None:
    """Handle restart error."""
    _admin_controller.log_restart_error(error)
    await status_msg.edit(Messages.restart_error(html.escape(str(error)), lang=lang))


@Client.on_message(
    filters.private & filters.incoming & filters.command(['debug']) & filters.user(SUDO_USERS),  # type: ignore[arg-type]
    group=2,
)
async def debug_status_handler(client: Client, message: Message) -> None:
    """Handler for /debug command - shows debug status with toggle button."""
    lang = get_user_lang(message.from_user.id)
    debug_enabled = is_debug_enabled()

    status_text = (
        Messages.debug_status_active(lang=lang)
        if debug_enabled
        else Messages.debug_status_inactive(lang=lang)
    )
    button_text = (
        Messages.debug_toggle_disable(lang=lang)
        if debug_enabled
        else Messages.debug_toggle_enable(lang=lang)
    )

    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton(button_text, callback_data='debug_toggle')]]
    )

    await message.reply_text(status_text, quote=True, reply_markup=keyboard)


# Callback query filter for debug toggle
debug_callback_filter = filters.create(lambda _, __, query: query.data == 'debug_toggle')


@Client.on_callback_query(debug_callback_filter & filters.user(SUDO_USERS))  # type: ignore[arg-type]
async def handle_debug_toggle(client: Client, callback_query) -> None:
    """Handle debug toggle callback."""
    lang = get_user_lang(callback_query.from_user.id)

    # Answer callback to remove loading state
    await callback_query.answer()

    try:
        # Toggle debug mode
        current_state = is_debug_enabled()
        new_state = not current_state
        set_logging_level(debug=new_state)

        # Update message with new status
        status_text = (
            Messages.debug_status_active(lang=lang)
            if new_state
            else Messages.debug_status_inactive(lang=lang)
        )
        button_text = (
            Messages.debug_toggle_disable(lang=lang)
            if new_state
            else Messages.debug_toggle_enable(lang=lang)
        )

        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton(button_text, callback_data='debug_toggle')]]
        )

        await callback_query.message.edit_text(status_text, reply_markup=keyboard)

        # Log the change
        action = 'enabled' if new_state else 'disabled'
        LOGGER.info(
            f'Debug mode {action} by user {callback_query.from_user.id}',
            extra={'user_id': callback_query.from_user.id, 'debug_enabled': new_state},
        )
    except Exception as e:
        LOGGER.error(f'Error toggling debug mode: {e}', exc_info=True)
        await callback_query.message.edit_text(Messages.debug_error(html.escape(str(e)), lang=lang))
