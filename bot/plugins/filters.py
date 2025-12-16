"""
Custom Pyrogram filters for bot authorization.

This module provides custom filters that integrate with Pyrogram's filter system
to check user authorization status before processing commands.
"""

from pyrogram import filters

from bot.helpers.sql_helper import gDriveDB


class CustomFilters:
    """
    Custom filters for Pyrogram message handlers.

    These filters integrate with the bot's authentication system to ensure
    only authorized users can execute commands.
    """

    # Filter for users who have authorized with Google Drive
    auth_users = filters.create(
        lambda _, __, message: bool(gDriveDB.search(message.from_user.id))
    )
