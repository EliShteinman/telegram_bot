"""
Admin Plugin - Thin handlers for administrative commands.

Registers Pyrogram handlers for admin-only commands and delegates
business logic to AdminController.
"""

import asyncio
import html
import logging
from pathlib import Path

from pyrogram import Client, filters
from pyrogram.errors import FloodWait, RPCError
from pyrogram.types import Message

from bot import DOWNLOAD_DIRECTORY, SUDO_USERS
from bot.core.config import settings
from bot.controllers.admin_controller import AdminController

LOGGER = logging.getLogger(__name__)

# Initialize controller
_admin_controller = AdminController(
    settings=settings,
    download_dir=Path(DOWNLOAD_DIRECTORY),
    logger=LOGGER,
)


@Client.on_message(
    filters.private & filters.incoming & filters.command(['log']) & filters.user(SUDO_USERS),
    group=2,
)
async def send_log_handler(client: Client, message: Message) -> None:
    """Handler for /log command - sends log file to authorized users."""
    if not _admin_controller.log_file_exists():
        await _send_log_not_found(message)
        return

    await _send_log_file(client, message)


async def _send_log_not_found(message: Message) -> None:
    """Send error message when log file not found."""
    log_path = _admin_controller.get_log_file_path()
    await message.reply_text(
        f'❌ **קובץ היומן לא נמצא!**\n__נתיב: {log_path}__',
        quote=True,
    )


async def _send_log_file(client: Client, message: Message) -> None:
    """Send log file to user."""
    try:
        status_msg = await message.reply_text('📤 **שולח את קובץ היומן...**', quote=True)
        await _upload_log_file(client, message)
        _admin_controller.log_send_success(message.from_user.id)
        await status_msg.edit('✅ **קובץ היומן נשלח בהצלחה!**')
    except FloodWait as e:
        await _handle_flood_wait(message, e)
    except RPCError as e:
        await _handle_rpc_error(message, e)
    except Exception as e:
        await _handle_unexpected_error(message, e)


async def _upload_log_file(client: Client, message: Message) -> None:
    """Upload log file to Telegram."""
    log_path = _admin_controller.get_log_file_path()
    with open(log_path, 'rb') as f:
        await client.send_document(
            message.chat.id,
            document=f,
            file_name=f.name,
            reply_to_message_id=message.id,
        )


async def _handle_flood_wait(message: Message, error: FloodWait) -> None:
    """Handle FloodWait error."""
    _admin_controller.log_flood_wait(error.value)
    await message.reply_text(
        f'⚠️ **התגלתה הגבלת קצב. יש לחכות {error.value} שניות**',
        quote=True,
    )
    await asyncio.sleep(error.value)


async def _handle_rpc_error(message: Message, error: RPCError) -> None:
    """Handle RPC error."""
    LOGGER.error(f'RPC Error: {error}')
    await message.reply_text(
        f'❌ **שגיאת API:** `{html.escape(str(error))}`',
        quote=True,
    )


async def _handle_unexpected_error(message: Message, error: Exception) -> None:
    """Handle unexpected error."""
    LOGGER.error(f'Unexpected error: {error}', exc_info=True)
    await message.reply_text(
        f'❌ **שגיאה לא צפויה:** `{html.escape(str(error))}`',
        quote=True,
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
