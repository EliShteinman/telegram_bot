"""
User Settings Plugin - Handles user preferences and configurations.

This plugin provides commands for users to manage their settings,
including language selection and other preferences.
"""

import logging
from typing import cast

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.core.constants import BotCommands
from bot.core.i18n import translator
from bot.core.messages import Messages
from bot.helpers.sql_helper import SESSION
from bot.plugins.filters import CustomFilters
from bot.repositories import UserRepository

LOGGER = logging.getLogger(__name__)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.Language)
    & CustomFilters.auth_users
)
async def _language_selection(client, message):
    """
    Handle /lang command to show language selection.

    This command displays an inline keyboard with available languages
    that the user can select from. The bot will remember the user's
    language preference and use it for all future messages.

    Observability:
        - INFO: Language selection requested
        - DEBUG: Available languages retrieved
    """
    user_id = message.from_user.id
    LOGGER.info(f'Language selection requested by user {user_id}')

    # Get current user language
    user_repo = UserRepository(SESSION)  # type: ignore[arg-type]
    user = user_repo.get_or_create(user_id)
    current_lang = cast(str, user.language)

    # Get available languages
    available_languages = translator.get_available_languages()
    LOGGER.debug(f'Available languages: {available_languages}')

    # Build inline keyboard
    keyboard = _build_language_keyboard(available_languages, current_lang)

    # Send message with keyboard
    await message.reply_text(
        text=Messages.language_selection(current_lang=current_lang, lang=current_lang),
        quote=True,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


def _build_language_keyboard(languages: list[str], current_lang: str) -> list[list]:
    """
    Build inline keyboard with language options.

    Args:
        languages: List of available language codes
        current_lang: Current user language

    Returns:
        Inline keyboard markup structure

    Example:
        ```python
        keyboard = _build_language_keyboard(['he', 'en'], 'he')
        # Returns: [[Button('עברית ✅'), Button('English')]]
        ```
    """
    buttons = []

    for lang_code in languages:
        button_text = _get_language_display_name(lang_code)

        # Add checkmark to current language
        if lang_code == current_lang:
            button_text += ' ✅'

        button = InlineKeyboardButton(
            text=button_text, callback_data=f'lang_{lang_code}'
        )
        buttons.append([button])

    return buttons


def _get_language_display_name(lang_code: str) -> str:
    """
    Get display name for language code.

    Args:
        lang_code: Language code (e.g., 'he', 'en')

    Returns:
        Human-readable language name

    Example:
        ```python
        name = _get_language_display_name('he')  # Returns: 'עברית'
        name = _get_language_display_name('en')  # Returns: 'English'
        ```
    """
    language_names = {
        'he': 'עברית',
        'en': 'English',
    }
    return language_names.get(lang_code, lang_code.upper())


# Callback query filter for language selection
language_callback_filter = filters.create(
    lambda _, __, query: query.data.startswith('lang_')
)


@Client.on_callback_query(language_callback_filter)  # type: ignore[arg-type]
async def _handle_language_selection(client, callback_query):
    """
    Handle language selection callback.

    When user clicks on a language button, this handler:
    1. Extracts the language code from callback data
    2. Updates user's language preference in database
    3. Confirms the change in the NEW language

    Observability:
        - INFO: Language changed successfully
        - WARNING: Failed to update language
        - ERROR: Database or callback errors
    """
    user_id = callback_query.from_user.id
    callback_data = callback_query.data

    # Extract language code from callback data (format: 'lang_xx')
    lang_code = callback_data.split('_')[1]

    LOGGER.info(
        f'User {user_id} selected language: {lang_code}',
        extra={'user_id': user_id, 'language': lang_code},
    )

    try:
        # Update language in database
        user_repo = UserRepository(SESSION)  # type: ignore[arg-type]
        success = user_repo.set_language(user_id, lang_code)

        if success:
            # Answer callback to remove loading state
            await callback_query.answer()

            # Edit message to confirm change in NEW language
            await callback_query.message.edit_text(
                Messages.language_changed(lang=lang_code),
                reply_markup=None,  # Remove keyboard
            )

            LOGGER.info(
                f'Language changed successfully for user {user_id} to {lang_code}'
            )
        else:
            LOGGER.warning(f'Failed to update language for user {user_id}')
            await callback_query.answer('Failed to update language', show_alert=True)

    except Exception as e:
        LOGGER.error(
            f'Error handling language selection for user {user_id}: {e}',
            exc_info=True,
            extra={'user_id': user_id, 'language': lang_code},
        )
        await callback_query.answer('Error updating language', show_alert=True)
