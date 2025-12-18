"""
Admin Plugin - Thin handlers for administrative commands.

Registers Pyrogram handlers for admin-only commands and delegates
business logic to AdminController.
"""

import html
import logging
from pathlib import Path

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot import DOWNLOAD_DIRECTORY, SUDO_USERS
from bot.controllers.admin_controller import AdminController
from bot.core.config import settings
from bot.core.logger import set_logging_level

LOGGER = logging.getLogger(__name__)

# Initialize controller
_admin_controller = AdminController(
    settings=settings,
    download_dir=Path(DOWNLOAD_DIRECTORY),
    logger=LOGGER,
)


@Client.on_message(
    filters.private & filters.incoming & filters.command(['log', 'logs']) & filters.user(SUDO_USERS),
    group=2,
)
async def send_log_handler(client: Client, message: Message) -> None:
    """Handler for /log command - shows log selection menu."""
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton('📄 App Log', callback_data='log_app'),
                InlineKeyboardButton('❌ Error Log', callback_data='log_errors'),
            ]
        ]
    )

    await message.reply_text(
        '**📊 Log File Selection**\n__Choose which log file to download:__',
        quote=True,
        reply_markup=keyboard,
    )


# Callback query filter for log selection
log_callback_filter = filters.create(lambda _, __, query: query.data.startswith('log_'))


@Client.on_callback_query(log_callback_filter & filters.user(SUDO_USERS))
async def handle_log_selection(client: Client, callback_query) -> None:
    """Handle log file selection callback."""
    log_type = callback_query.data.split('_')[1]  # 'app' or 'errors'
    log_file = 'logs/app.log' if log_type == 'app' else 'logs/errors.log'

    # Answer callback to remove loading state
    await callback_query.answer()

    # Check if log file exists
    if not Path(log_file).exists():
        await callback_query.message.edit_text(
            f'❌ **Log file not found!**\n__Path: {log_file}__'
        )
        return

    try:
        # Send the log file
        status_msg = await callback_query.message.edit_text('📤 **Sending log file...**')
        with open(log_file, 'rb') as f:
            await client.send_document(
                callback_query.message.chat.id,
                document=f,
                file_name=Path(log_file).name,
                reply_to_message_id=callback_query.message.id,
            )
        await status_msg.edit('✅ **Log file sent successfully!**')
        LOGGER.info(
            f'Log file sent: {log_type} to user {callback_query.from_user.id}',
            extra={'log_type': log_type, 'user_id': callback_query.from_user.id},
        )
    except Exception as e:
        LOGGER.error(f'Error sending log file: {e}', exc_info=True)
        await callback_query.message.edit_text(
            f'❌ **Error:** `{html.escape(str(e))}`'
        )


@Client.on_message(
    filters.private & filters.incoming & filters.command(['restart']) & filters.user(SUDO_USERS),
    group=2,
)
async def restart_handler(client: Client, message: Message) -> None:
    """Handler for /restart command - restarts bot for authorized users."""
    restart_msg = await message.reply_text('🔄 **מפעיל מחדש את הבוט...**', quote=True)

    try:
        await _execute_restart(message, restart_msg)
    except Exception as e:
        await _handle_restart_error(restart_msg, e)


async def _execute_restart(message: Message, status_msg: Message) -> None:
    """Execute bot restart."""
    if not _admin_controller.prepare_restart():
        raise RuntimeError('Failed to prepare for restart')

    await status_msg.edit('♻️ **הבוט מופעל מחדש בהצלחה!**')
    _admin_controller.execute_restart(message.from_user.id)


async def _handle_restart_error(status_msg: Message, error: Exception) -> None:
    """Handle restart error."""
    _admin_controller.log_restart_error(error)
    await status_msg.edit(
        f'❌ **שגיאה בהפעלה מחדש:** `{html.escape(str(error))}`'
    )


@Client.on_message(
    filters.private & filters.incoming & filters.command(['debug']) & filters.user(SUDO_USERS),
    group=2,
)
async def debug_toggle_handler(client: Client, message: Message) -> None:
    """Handler for /debug command - toggles debug logging."""
    # Parse command argument (on/off)
    command_parts = message.text.split()

    if len(command_parts) < 2:
        await _send_debug_usage(message)
        return

    mode = command_parts[1].lower()

    if mode == 'on':
        await _enable_debug_mode(message)
    elif mode == 'off':
        await _disable_debug_mode(message)
    else:
        await _send_debug_usage(message)


async def _send_debug_usage(message: Message) -> None:
    """Send debug command usage message."""
    await message.reply_text(
        '**🐛 Debug Mode**\n'
        '__Usage:__ `/debug <on|off>`\n\n'
        '**Examples:**\n'
        '• `/debug on` - Enable debug logging\n'
        '• `/debug off` - Disable debug logging',
        quote=True,
    )


async def _enable_debug_mode(message: Message) -> None:
    """Enable debug logging."""
    try:
        set_logging_level(debug=True)
        await message.reply_text(
            '✅ **Debug mode enabled!**\n'
            '__All DEBUG messages will now be logged.__',
            quote=True,
        )
        LOGGER.info(
            f'Debug mode enabled by user {message.from_user.id}',
            extra={'user_id': message.from_user.id},
        )
    except Exception as e:
        LOGGER.error(f'Error enabling debug mode: {e}', exc_info=True)
        await message.reply_text(
            f'❌ **Error:** `{html.escape(str(e))}`',
            quote=True,
        )


async def _disable_debug_mode(message: Message) -> None:
    """Disable debug logging."""
    try:
        set_logging_level(debug=False)
        await message.reply_text(
            '✅ **Debug mode disabled!**\n'
            '__Only INFO and higher messages will be logged.__',
            quote=True,
        )
        LOGGER.info(
            f'Debug mode disabled by user {message.from_user.id}',
            extra={'user_id': message.from_user.id},
        )
    except Exception as e:
        LOGGER.error(f'Error disabling debug mode: {e}', exc_info=True)
        await message.reply_text(
            f'❌ **Error:** `{html.escape(str(e))}`',
            quote=True,
        )
