"""
Tests for bot/plugins/help.py

Tests validate that help plugin handlers correctly display help messages
and navigate through help pages using inline keyboards.
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest


@pytest.fixture
def mock_client() -> AsyncMock:
    """Create mock Pyrogram Client."""
    client = AsyncMock()
    client.send_message = AsyncMock()
    client.edit_message_text = AsyncMock()
    return client


@pytest.fixture
def mock_message() -> AsyncMock:
    """Create mock Pyrogram Message."""
    message = AsyncMock()
    message.from_user = Mock()
    message.from_user.id = 12345
    message.from_user.mention = '@TestUser'
    message.chat = Mock()
    message.chat.id = 12345
    message.id = 1
    return message


@pytest.fixture
def mock_callback_query() -> AsyncMock:
    """Create mock Pyrogram CallbackQuery."""
    query = AsyncMock()
    query.from_user = Mock()
    query.from_user.id = 12345
    query.message = Mock()
    query.message.chat = Mock()
    query.message.chat.id = 12345
    query.message.id = 1
    query.answer = AsyncMock()
    query.data = 'help+2'
    return query


class TestStartHandler:
    """Test _start handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.help.get_user_lang')
    @patch('bot.plugins.help.Messages.start_msg')
    async def test_sends_start_message(
        self,
        mock_start_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler sends start message."""
        from bot.plugins.help import _start

        mock_get_lang.return_value = 'he'
        mock_start_msg.return_value = 'Welcome @TestUser!'

        await _start(mock_client, mock_message)

        mock_client.send_message.assert_called_once()
        call_args = mock_client.send_message.call_args
        assert call_args[1]['text'] == 'Welcome @TestUser!'
        assert call_args[1]['chat_id'] == 12345
        assert call_args[1]['reply_to_message_id'] == 1

    @pytest.mark.asyncio
    @patch('bot.plugins.help.get_user_lang')
    @patch('bot.plugins.help.Messages.start_msg')
    async def test_uses_user_language(
        self,
        mock_start_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler uses user's language preference."""
        from bot.plugins.help import _start

        mock_get_lang.return_value = 'en'
        mock_start_msg.return_value = 'Welcome!'

        await _start(mock_client, mock_message)

        mock_get_lang.assert_called_once_with(12345)
        mock_start_msg.assert_called_once()
        assert mock_start_msg.call_args[1]['lang'] == 'en'


class TestHelpHandler:
    """Test _help handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.help.get_user_lang')
    @patch('bot.plugins.help.Messages.help_msg')
    async def test_sends_help_message_with_navigation(
        self,
        mock_help_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler sends help message with navigation buttons."""
        from bot.plugins.help import _help

        mock_get_lang.return_value = 'he'
        mock_help_msg.return_value = ['.', 'Introduction', 'Auth Section', 'Downloads']

        await _help(mock_client, mock_message)

        mock_client.send_message.assert_called_once()
        call_args = mock_client.send_message.call_args
        assert call_args[1]['text'] == 'Introduction'
        assert 'reply_markup' in call_args[1]

    @pytest.mark.asyncio
    @patch('bot.plugins.help.get_user_lang')
    @patch('bot.plugins.help.Messages.help_msg')
    async def test_shows_first_help_section(
        self,
        mock_help_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows first help section (index 1)."""
        from bot.plugins.help import _help

        mock_get_lang.return_value = 'en'
        help_sections = ['.', 'Section 1', 'Section 2', 'Section 3']
        mock_help_msg.return_value = help_sections

        await _help(mock_client, mock_message)

        call_args = mock_client.send_message.call_args
        assert call_args[1]['text'] == 'Section 1'


class TestHelpAnswer:
    """Test help_answer callback handler."""

    @pytest.mark.asyncio
    @patch('bot.plugins.help.get_user_lang')
    @patch('bot.plugins.help.Messages.help_msg')
    async def test_navigates_to_requested_page(
        self,
        mock_help_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that callback navigates to requested help page."""
        from bot.plugins.help import help_answer

        mock_get_lang.return_value = 'he'
        mock_help_msg.return_value = ['.', 'Page 1', 'Page 2', 'Page 3']
        mock_callback_query.data = 'help+2'

        await help_answer(mock_client, mock_callback_query)

        mock_callback_query.answer.assert_called_once()
        mock_client.edit_message_text.assert_called_once()
        call_args = mock_client.edit_message_text.call_args
        assert call_args[1]['text'] == 'Page 2'

    @pytest.mark.asyncio
    @patch('bot.plugins.help.get_user_lang')
    @patch('bot.plugins.help.Messages.help_msg')
    async def test_updates_keyboard_buttons(
        self,
        mock_help_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that callback updates keyboard buttons."""
        from bot.plugins.help import help_answer

        mock_get_lang.return_value = 'en'
        mock_help_msg.return_value = ['.', 'P1', 'P2', 'P3', 'P4']
        mock_callback_query.data = 'help+2'

        await help_answer(mock_client, mock_callback_query)

        call_args = mock_client.edit_message_text.call_args
        assert 'reply_markup' in call_args[1]


class TestGetButtons:
    """Test get_buttons helper function."""

    @patch('bot.plugins.help.Messages.help_msg')
    @patch('bot.plugins.help.SUPPORT_CHAT_LINK', 'https://t.me/support')
    def test_first_page_shows_next_button_only(self, mock_help_msg: Mock) -> None:
        """Test that first page shows only next button."""
        from bot.plugins.help import get_buttons

        mock_help_msg.return_value = ['.', 'P1', 'P2', 'P3']

        buttons = get_buttons(1)

        assert len(buttons) == 1
        assert len(buttons[0]) == 1
        assert buttons[0][0].text == '-->'

    @patch('bot.plugins.help.Messages.help_msg')
    @patch('bot.plugins.help.SUPPORT_CHAT_LINK', '')
    def test_last_page_shows_back_and_links(self, mock_help_msg: Mock) -> None:
        """Test that last page shows back button and external links."""
        from bot.plugins.help import get_buttons

        mock_help_msg.return_value = ['.', 'P1', 'P2', 'P3']

        buttons = get_buttons(3)

        assert len(buttons) == 2
        assert buttons[1][0].text == '<--'

    @patch('bot.plugins.help.Messages.help_msg')
    @patch('bot.plugins.help.SUPPORT_CHAT_LINK', 'https://t.me/support')
    def test_last_page_includes_support_link_when_set(self, mock_help_msg: Mock) -> None:
        """Test that last page includes support link when configured."""
        from bot.plugins.help import get_buttons

        mock_help_msg.return_value = ['.', 'P1', 'P2', 'P3', 'P4']

        buttons = get_buttons(4)

        assert len(buttons[0]) == 2
        assert any('Support Chat' in btn.text for btn in buttons[0])

    @patch('bot.plugins.help.Messages.help_msg')
    def test_middle_page_shows_prev_and_next(self, mock_help_msg: Mock) -> None:
        """Test that middle pages show both prev and next buttons."""
        from bot.plugins.help import get_buttons

        mock_help_msg.return_value = ['.', 'P1', 'P2', 'P3', 'P4']

        buttons = get_buttons(2)

        assert len(buttons) == 1
        assert len(buttons[0]) == 2
        assert buttons[0][0].text == '<--'
        assert buttons[0][1].text == '-->'


class TestIntegrationScenarios:
    """Test integration scenarios."""

    @pytest.mark.asyncio
    @patch('bot.plugins.help.get_user_lang')
    @patch('bot.plugins.help.Messages.help_msg')
    async def test_complete_help_navigation_flow(
        self,
        mock_help_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test complete help navigation from start to callback."""
        from bot.plugins.help import _help, help_answer

        mock_get_lang.return_value = 'en'
        mock_help_msg.return_value = ['.', 'Intro', 'Auth', 'Downloads', 'Credits']

        await _help(mock_client, mock_message)

        mock_client.send_message.assert_called_once()

        mock_callback_query.data = 'help+3'
        await help_answer(mock_client, mock_callback_query)

        call_args = mock_client.edit_message_text.call_args
        assert call_args[1]['text'] == 'Downloads'
