"""
Tests for bot/plugins/admin.py

Tests validate that admin plugin handlers correctly process commands and delegate
to AdminController. Uses AsyncMock for Pyrogram Client and Message objects.
"""

from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest


@pytest.fixture
def mock_client() -> AsyncMock:
    """Create mock Pyrogram Client."""
    client = AsyncMock()
    client.send_message = AsyncMock()
    client.send_document = AsyncMock()
    return client


@pytest.fixture
def mock_message() -> AsyncMock:
    """Create mock Pyrogram Message."""
    message = AsyncMock()
    message.from_user = Mock()
    message.from_user.id = 12345
    message.chat = Mock()
    message.chat.id = 12345
    message.id = 1
    message.reply_text = AsyncMock()
    return message


@pytest.fixture
def mock_callback_query() -> AsyncMock:
    """Create mock Pyrogram CallbackQuery."""
    query = AsyncMock()
    query.from_user = Mock()
    query.from_user.id = 12345
    query.message = AsyncMock()
    query.message.chat = Mock()
    query.message.chat.id = 12345
    query.message.id = 1
    query.message.edit_text = AsyncMock()
    query.answer = AsyncMock()
    query.data = 'log_app'
    return query


class TestSendLogHandler:
    """Test send_log_handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.Messages.log_selection')
    @patch('bot.plugins.admin.Messages.log_app_button')
    @patch('bot.plugins.admin.Messages.log_error_button')
    async def test_shows_log_selection_menu(
        self,
        mock_error_btn: Mock,
        mock_app_btn: Mock,
        mock_selection: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows log selection menu."""
        from bot.plugins.admin import send_log_handler

        mock_get_lang.return_value = 'he'
        mock_selection.return_value = 'Select log file'
        mock_app_btn.return_value = 'App Log'
        mock_error_btn.return_value = 'Error Log'

        await send_log_handler(mock_client, mock_message)

        mock_message.reply_text.assert_called_once()
        call_args = mock_message.reply_text.call_args
        assert call_args[0][0] == 'Select log file'
        assert 'reply_markup' in call_args[1]

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    async def test_gets_user_language(
        self, mock_get_lang: Mock, mock_client: AsyncMock, mock_message: AsyncMock
    ) -> None:
        """Test that handler gets user language."""
        from bot.plugins.admin import send_log_handler

        mock_get_lang.return_value = 'en'

        with patch('bot.plugins.admin.Messages'):
            await send_log_handler(mock_client, mock_message)

        mock_get_lang.assert_called_once_with(12345)


class TestHandleLogSelection:
    """Test handle_log_selection callback handler."""

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.Path')
    async def test_sends_app_log_when_exists(
        self,
        mock_path_class: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
        tmp_path: Path,
    ) -> None:
        """Test that sends app log file when it exists."""
        from bot.plugins.admin import handle_log_selection

        mock_get_lang.return_value = 'he'
        mock_callback_query.data = 'log_app'

        log_file = tmp_path / 'app.log'
        log_file.write_text('test log content')

        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = True
        mock_path_instance.name = 'app.log'
        mock_path_class.return_value = mock_path_instance

        with patch('bot.plugins.admin.Messages'):
            with patch('builtins.open', create=True) as mock_open:
                mock_open.return_value.__enter__.return_value = Mock()

                await handle_log_selection(mock_client, mock_callback_query)

        mock_callback_query.answer.assert_called_once()
        mock_client.send_document.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.Messages.log_not_found')
    @patch('bot.plugins.admin.Path')
    async def test_shows_error_when_log_not_found(
        self,
        mock_path_class: Mock,
        mock_not_found: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that shows error when log file doesn't exist."""
        from bot.plugins.admin import handle_log_selection

        mock_get_lang.return_value = 'he'
        mock_not_found.return_value = 'Log not found'
        mock_callback_query.data = 'log_errors'

        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = False
        mock_path_class.return_value = mock_path_instance

        await handle_log_selection(mock_client, mock_callback_query)

        mock_callback_query.message.edit_text.assert_called_with('Log not found')

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.LOGGER')
    async def test_handles_send_error_gracefully(
        self,
        mock_logger: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that handles send error gracefully."""
        from bot.plugins.admin import handle_log_selection

        mock_get_lang.return_value = 'he'
        mock_callback_query.data = 'log_app'

        with patch('bot.plugins.admin.Path') as mock_path:
            mock_path_instance = Mock()
            mock_path_instance.exists = Mock(return_value=True)
            mock_path_instance.name = 'app.log'
            mock_path_instance.configure_mock(**{'__str__.return_value': 'logs/app.log'})
            mock_path.return_value = mock_path_instance

            # Mock asyncio.to_thread to return True for exists check
            async def mock_to_thread(func, *args, **kwargs):
                if func is mock_path_instance.exists:
                    return True
                raise AssertionError(
                    f'Unexpected function passed to asyncio.to_thread in test: {func!r}'
                )

            # Simulate error in send_document
            mock_client.send_document.side_effect = Exception('Send error')
            with patch('bot.plugins.admin.Messages'):
                with patch('asyncio.to_thread', side_effect=mock_to_thread):
                    await handle_log_selection(mock_client, mock_callback_query)

        mock_logger.error.assert_called_once()


class TestRestartHandler:
    """Test restart_handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin._execute_restart')
    @patch('bot.plugins.admin.Messages.restart_in_progress')
    async def test_shows_restart_message(
        self,
        mock_restart_msg: Mock,
        mock_execute: AsyncMock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows restart in progress message."""
        from bot.plugins.admin import restart_handler

        mock_get_lang.return_value = 'he'
        mock_restart_msg.return_value = 'Restarting...'
        mock_message.reply_text = AsyncMock(return_value=AsyncMock())

        await restart_handler(mock_client, mock_message)

        mock_message.reply_text.assert_called_once_with('Restarting...', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin._execute_restart')
    async def test_calls_execute_restart(
        self,
        mock_execute: AsyncMock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler calls execute restart."""
        from bot.plugins.admin import restart_handler

        mock_get_lang.return_value = 'he'
        mock_message.reply_text = AsyncMock(return_value=AsyncMock())

        with patch('bot.plugins.admin.Messages'):
            await restart_handler(mock_client, mock_message)

        mock_execute.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin._handle_restart_error')
    @patch('bot.plugins.admin._execute_restart')
    async def test_handles_restart_error(
        self,
        mock_execute: AsyncMock,
        mock_handle_error: AsyncMock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handles restart error."""
        from bot.plugins.admin import restart_handler

        mock_get_lang.return_value = 'he'
        mock_execute.side_effect = Exception('Restart failed')
        status_msg = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=status_msg)

        with patch('bot.plugins.admin.Messages'):
            await restart_handler(mock_client, mock_message)

        mock_handle_error.assert_called_once()


class TestExecuteRestart:
    """Test _execute_restart helper function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.admin._admin_controller')
    @patch('bot.plugins.admin.Messages.restart_success')
    async def test_prepares_and_executes_restart(
        self, mock_success_msg: Mock, mock_controller: Mock
    ) -> None:
        """Test that prepares and executes restart."""
        from bot.plugins.admin import _execute_restart

        mock_controller.prepare_restart.return_value = True
        mock_success_msg.return_value = 'Restart successful'

        mock_message = Mock()
        mock_message.from_user = Mock()
        mock_message.from_user.id = 12345

        status_msg = AsyncMock()

        await _execute_restart(mock_message, status_msg, 'he')

        mock_controller.prepare_restart.assert_called_once()
        mock_controller.execute_restart.assert_called_once_with(12345)
        status_msg.edit.assert_called_once_with('Restart successful')

    @pytest.mark.asyncio
    @patch('bot.plugins.admin._admin_controller')
    async def test_raises_error_when_prepare_fails(self, mock_controller: Mock) -> None:
        """Test that raises error when preparation fails."""
        from bot.plugins.admin import _execute_restart

        mock_controller.prepare_restart.return_value = False

        mock_message = Mock()
        status_msg = AsyncMock()

        with pytest.raises(RuntimeError, match='Failed to prepare for restart'):
            await _execute_restart(mock_message, status_msg, 'he')


class TestHandleRestartError:
    """Test _handle_restart_error helper function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.admin._admin_controller')
    @patch('bot.plugins.admin.Messages.restart_error')
    async def test_logs_and_shows_error(self, mock_error_msg: Mock, mock_controller: Mock) -> None:
        """Test that logs error and shows error message."""
        from bot.plugins.admin import _handle_restart_error

        error = Exception('Test error')
        mock_error_msg.return_value = 'Restart error: Test error'
        status_msg = AsyncMock()

        await _handle_restart_error(status_msg, error, 'he')

        mock_controller.log_restart_error.assert_called_once_with(error)
        status_msg.edit.assert_called_once()


class TestDebugStatusHandler:
    """Test debug_status_handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.is_debug_enabled')
    @patch('bot.plugins.admin.Messages.debug_status_active')
    @patch('bot.plugins.admin.Messages.debug_toggle_disable')
    async def test_shows_debug_status_when_enabled(
        self,
        mock_toggle_msg: Mock,
        mock_status_msg: Mock,
        mock_is_debug: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that shows debug active status when enabled."""
        from bot.plugins.admin import debug_status_handler

        mock_get_lang.return_value = 'he'
        mock_is_debug.return_value = True
        mock_status_msg.return_value = 'Debug: Active'
        mock_toggle_msg.return_value = 'Disable Debug'

        await debug_status_handler(mock_client, mock_message)

        mock_message.reply_text.assert_called_once()
        call_args = mock_message.reply_text.call_args
        assert call_args[0][0] == 'Debug: Active'

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.is_debug_enabled')
    @patch('bot.plugins.admin.Messages.debug_status_inactive')
    @patch('bot.plugins.admin.Messages.debug_toggle_enable')
    async def test_shows_debug_status_when_disabled(
        self,
        mock_toggle_msg: Mock,
        mock_status_msg: Mock,
        mock_is_debug: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that shows debug inactive status when disabled."""
        from bot.plugins.admin import debug_status_handler

        mock_get_lang.return_value = 'en'
        mock_is_debug.return_value = False
        mock_status_msg.return_value = 'Debug: Inactive'
        mock_toggle_msg.return_value = 'Enable Debug'

        await debug_status_handler(mock_client, mock_message)

        call_args = mock_message.reply_text.call_args
        assert call_args[0][0] == 'Debug: Inactive'


class TestHandleDebugToggle:
    """Test handle_debug_toggle callback handler."""

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.is_debug_enabled')
    @patch('bot.plugins.admin.set_logging_level')
    @patch('bot.plugins.admin.LOGGER')
    async def test_toggles_debug_from_off_to_on(
        self,
        mock_logger: Mock,
        mock_set_level: Mock,
        mock_is_debug: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that toggles debug mode from off to on."""
        from bot.plugins.admin import handle_debug_toggle

        mock_get_lang.return_value = 'he'
        mock_is_debug.return_value = False
        mock_callback_query.data = 'debug_toggle'

        with patch('bot.plugins.admin.Messages'):
            await handle_debug_toggle(mock_client, mock_callback_query)

        mock_set_level.assert_called_once_with(debug=True)
        mock_callback_query.answer.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.is_debug_enabled')
    @patch('bot.plugins.admin.set_logging_level')
    async def test_toggles_debug_from_on_to_off(
        self,
        mock_set_level: Mock,
        mock_is_debug: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that toggles debug mode from on to off."""
        from bot.plugins.admin import handle_debug_toggle

        mock_get_lang.return_value = 'en'
        mock_is_debug.return_value = True

        with patch('bot.plugins.admin.Messages'):
            with patch('bot.plugins.admin.LOGGER'):
                await handle_debug_toggle(mock_client, mock_callback_query)

        mock_set_level.assert_called_once_with(debug=False)

    @pytest.mark.asyncio
    @patch('bot.plugins.admin.get_user_lang')
    @patch('bot.plugins.admin.LOGGER')
    async def test_handles_toggle_error_gracefully(
        self,
        mock_logger: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_callback_query: AsyncMock,
    ) -> None:
        """Test that handles toggle error gracefully."""
        from bot.plugins.admin import handle_debug_toggle

        mock_get_lang.return_value = 'he'

        with patch('bot.plugins.admin.is_debug_enabled', side_effect=Exception('Toggle error')):
            with patch('bot.plugins.admin.Messages'):
                await handle_debug_toggle(mock_client, mock_callback_query)

        mock_logger.error.assert_called_once()
