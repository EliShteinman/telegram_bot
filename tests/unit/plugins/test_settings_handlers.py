"""
Tests for bot/plugins/settings.py

Tests validate that settings plugin handlers correctly manage user preferences
including language selection.
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest


@pytest.fixture
def mock_client() -> AsyncMock:
    """Create mock Pyrogram Client."""
    return AsyncMock()


@pytest.fixture
def mock_message() -> AsyncMock:
    """Create mock Pyrogram Message."""
    message = AsyncMock()
    message.from_user = Mock()
    message.from_user.id = 12345
    message.reply_text = AsyncMock()
    return message


@pytest.fixture
def mock_callback_query() -> AsyncMock:
    """Create mock Pyrogram CallbackQuery."""
    query = AsyncMock()
    query.from_user = Mock()
    query.from_user.id = 12345
    query.message = AsyncMock()
    query.answer = AsyncMock()
    query.data = 'lang_en'
    return query


class TestLanguageSelection:
    """Test _language_selection handler."""

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.translator.get_available_languages')
    @patch('bot.plugins.settings.Messages.language_selection')
    async def test_shows_language_selection_menu(
        self,
        mock_lang_sel: Mock,
        mock_get_langs: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows language selection menu."""
        from bot.plugins.settings import _language_selection

        mock_user = Mock()
        mock_user.language = 'he'
        mock_repo = Mock()
        mock_repo.get_or_create.return_value = mock_user
        mock_user_repo_class.return_value = mock_repo

        mock_get_langs.return_value = ['he', 'en']
        mock_lang_sel.return_value = 'Select language'

        await _language_selection(mock_client, mock_message)

        mock_message.reply_text.assert_called_once()
        call_args = mock_message.reply_text.call_args
        assert call_args[1]['text'] == 'Select language'
        assert 'reply_markup' in call_args[1]

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.translator.get_available_languages')
    @patch('bot.plugins.settings.LOGGER')
    async def test_logs_language_request(
        self,
        mock_logger: Mock,
        mock_get_langs: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler logs language selection request."""
        from bot.plugins.settings import _language_selection

        mock_user = Mock()
        mock_user.language = 'he'
        mock_repo = Mock()
        mock_repo.get_or_create.return_value = mock_user
        mock_user_repo_class.return_value = mock_repo
        mock_get_langs.return_value = ['he', 'en']

        with patch('bot.plugins.settings.Messages'):
            await _language_selection(mock_client, mock_message)

        mock_logger.info.assert_called_once()


class TestBuildLanguageKeyboard:
    """Test _build_language_keyboard helper function."""

    def test_creates_button_for_each_language(self) -> None:
        """Test that creates a button for each language."""
        from bot.plugins.settings import _build_language_keyboard

        languages = ['he', 'en']

        keyboard = _build_language_keyboard(languages, 'he')

        assert len(keyboard) == 2

    def test_marks_current_language_with_checkmark(self) -> None:
        """Test that marks current language with checkmark."""
        from bot.plugins.settings import _build_language_keyboard

        languages = ['he', 'en']

        keyboard = _build_language_keyboard(languages, 'he')

        he_button = keyboard[0][0]
        assert '✅' in he_button.text

    def test_no_checkmark_for_non_current_languages(self) -> None:
        """Test that non-current languages don't have checkmark."""
        from bot.plugins.settings import _build_language_keyboard

        languages = ['he', 'en']

        keyboard = _build_language_keyboard(languages, 'he')

        en_button = keyboard[1][0]
        assert '✅' not in en_button.text

    def test_sets_correct_callback_data(self) -> None:
        """Test that sets correct callback data for each button."""
        from bot.plugins.settings import _build_language_keyboard

        languages = ['he', 'en']

        keyboard = _build_language_keyboard(languages, 'he')

        assert keyboard[0][0].callback_data == 'lang_he'
        assert keyboard[1][0].callback_data == 'lang_en'


class TestGetLanguageDisplayName:
    """Test _get_language_display_name helper function."""

    def test_returns_hebrew_for_he(self) -> None:
        """Test that returns Hebrew display name for 'he'."""
        from bot.plugins.settings import _get_language_display_name

        result = _get_language_display_name('he')

        assert result == 'עברית'

    def test_returns_english_for_en(self) -> None:
        """Test that returns English display name for 'en'."""
        from bot.plugins.settings import _get_language_display_name

        result = _get_language_display_name('en')

        assert result == 'English'

    def test_returns_uppercase_code_for_unknown(self) -> None:
        """Test that returns uppercase code for unknown language."""
        from bot.plugins.settings import _get_language_display_name

        result = _get_language_display_name('fr')

        assert result == 'FR'


class TestHandleLanguageSelection:
    """Test _handle_language_selection callback handler."""

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.Messages.language_changed')
    async def test_updates_language_in_database(
        self,
        mock_lang_changed: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that handler updates language in database."""
        from bot.plugins.settings import _handle_language_selection

        mock_repo = Mock()
        mock_repo.set_language.return_value = True
        mock_user_repo_class.return_value = mock_repo

        mock_lang_changed.return_value = 'Language changed'
        mock_callback_query.data = 'lang_en'

        await _handle_language_selection(mock_client, mock_callback_query)

        mock_repo.set_language.assert_called_once_with(12345, 'en')

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.Messages.language_changed')
    async def test_shows_confirmation_in_new_language(
        self,
        mock_lang_changed: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that shows confirmation in new language."""
        from bot.plugins.settings import _handle_language_selection

        mock_repo = Mock()
        mock_repo.set_language.return_value = True
        mock_user_repo_class.return_value = mock_repo

        mock_lang_changed.return_value = 'Language changed to English'
        mock_callback_query.data = 'lang_en'

        await _handle_language_selection(mock_client, mock_callback_query)

        mock_callback_query.message.edit_text.assert_called_once_with(
            'Language changed to English', reply_markup=None
        )
        mock_lang_changed.assert_called_once_with(lang='en')

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.LOGGER')
    async def test_shows_alert_when_update_fails(
        self,
        mock_logger: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that shows alert when update fails."""
        from bot.plugins.settings import _handle_language_selection

        mock_repo = Mock()
        mock_repo.set_language.return_value = False
        mock_user_repo_class.return_value = mock_repo

        await _handle_language_selection(mock_client, mock_callback_query)

        mock_callback_query.answer.assert_called_with('Failed to update language', show_alert=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.LOGGER')
    async def test_handles_exception_gracefully(
        self,
        mock_logger: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that handles exceptions gracefully."""
        from bot.plugins.settings import _handle_language_selection

        mock_repo = Mock()
        mock_repo.set_language.side_effect = Exception('Database error')
        mock_user_repo_class.return_value = mock_repo

        await _handle_language_selection(mock_client, mock_callback_query)

        mock_logger.error.assert_called_once()
        mock_callback_query.answer.assert_called_with('Error updating language', show_alert=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.LOGGER')
    async def test_logs_successful_language_change(
        self,
        mock_logger: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that logs successful language change."""
        from bot.plugins.settings import _handle_language_selection

        mock_repo = Mock()
        mock_repo.set_language.return_value = True
        mock_user_repo_class.return_value = mock_repo

        with patch('bot.plugins.settings.Messages'):
            await _handle_language_selection(mock_client, mock_callback_query)

        assert mock_logger.info.call_count >= 2


class TestIntegrationScenarios:
    """Test integration scenarios."""

    @pytest.mark.asyncio
    @patch('bot.plugins.settings.UserRepository')
    @patch('bot.plugins.settings.translator.get_available_languages')
    async def test_complete_language_change_flow(
        self,
        mock_get_langs: Mock,
        mock_user_repo_class: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test complete language change flow from selection to confirmation."""
        from bot.plugins.settings import _handle_language_selection, _language_selection

        mock_user = Mock()
        mock_user.language = 'he'
        mock_repo = Mock()
        mock_repo.get_or_create.return_value = mock_user
        mock_repo.set_language.return_value = True
        mock_user_repo_class.return_value = mock_repo

        mock_get_langs.return_value = ['he', 'en']

        with patch('bot.plugins.settings.Messages'):
            await _language_selection(mock_client, mock_message)
            mock_message.reply_text.assert_called_once()

            mock_callback_query.data = 'lang_en'
            await _handle_language_selection(mock_client, mock_callback_query)

            mock_repo.set_language.assert_called_once_with(12345, 'en')
            mock_callback_query.message.edit_text.assert_called_once()
