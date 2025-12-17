"""
Custom Pyrogram filters for bot authorization.

This module provides custom filters that integrate with Pyrogram's filter system
to check user authorization status before processing commands.
"""

from pyrogram import filters

from bot.services.auth.credential_store import CredentialStore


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
    """Check if user has stored credentials (synchronous wrapper)."""
    import asyncio

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Cannot use async in running loop from sync context
            # Fall back to direct database check
            from bot.helpers.sql_helper import gDriveDB

            return bool(gDriveDB.search(user_id))
        else:
            # Use modern credential store
            credential_store = CredentialStore()
            creds = loop.run_until_complete(credential_store.get(user_id))
            return creds is not None
    except Exception:
        # Fallback to legacy method
        from bot.helpers.sql_helper import gDriveDB

        return bool(gDriveDB.search(user_id))
