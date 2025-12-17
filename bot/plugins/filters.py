"""
Custom Pyrogram filters for bot authorization.

This module provides custom filters that integrate with Pyrogram's filter system
to check user authorization status before processing commands.
"""

from pyrogram import filters

from bot.helpers.sql_helper import SESSION
from bot.repositories.credential_repository import CredentialRepository

# Module-level repository instance for synchronous filter checks
_credential_repository = CredentialRepository(session=SESSION)


class CustomFilters:
    """
    Custom filters for Pyrogram message handlers.

    These filters integrate with the bot's authentication system to ensure
    only authorized users can execute commands.
    """

    # Filter for users who have authorized with Google Drive
    auth_users = filters.create(
        lambda _, __, message: _check_user_has_credentials(message.from_user.id)
    )


def _check_user_has_credentials(user_id: int) -> bool:
    """
    Check if user has stored credentials (synchronous).

    This function uses the repository directly for synchronous filter checks.
    """
    try:
        return _credential_repository.exists(user_id)
    except Exception:
        return False
