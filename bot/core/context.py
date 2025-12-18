"""
User Context Helper - Provides user-specific context like language preferences.

This module provides helpers to retrieve user context information
without repeating boilerplate code across plugins.
"""

import logging
from typing import cast

from bot.helpers.sql_helper import SESSION
from bot.repositories.user_repository import UserRepository

LOGGER = logging.getLogger(__name__)


def get_user_lang(user_id: int, default: str = 'he') -> str:
    """
    Get user's language preference from database.

    This is a convenience helper that wraps UserRepository operations
    to provide a simple one-line way to get user language in plugins.

    Args:
        user_id: Telegram user ID
        default: Default language if user not found or error occurs

    Returns:
        User's language code (e.g., 'he', 'en')

    Example:
        ```python
        from bot.core.context import get_user_lang

        # In a plugin handler:
        user_id = message.from_user.id
        lang = get_user_lang(user_id)
        await message.reply_text(Messages.start_msg(name, lang=lang))
        ```

    Observability:
        - DEBUG: Language retrieval
        - WARNING: User not found or error
    """
    try:
        user_repo = UserRepository(SESSION)  # type: ignore[arg-type]
        user = user_repo.get_or_create(user_id, default_lang=default)

        lang = cast(str, user.language)  # SQLAlchemy Column[str] -> str at runtime

        LOGGER.debug(
            f'Retrieved language for user {user_id}: {lang}',
            extra={'user_id': user_id, 'language': lang},
        )

        return lang

    except Exception as e:
        LOGGER.warning(
            f'Error retrieving language for user {user_id}, using default: {e}',
            extra={'user_id': user_id, 'default': default},
        )
        return default
