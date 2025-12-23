"""
Tests for bot/plugins/copy.py

Tests validate Google Drive clone functionality with link validation,
service integration, and error handling.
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
    message.command = ['clone', 'https://drive.google.com/file/d/abc123']
    message.reply_text = AsyncMock()
    return message


class TestCloneHandler:
    """Test _clone handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.get_user_lang')
    @patch('bot.plugins.copy.Messages.provide_gdrive_url')
    async def test_shows_error_when_no_link_provided(
        self,
        mock_provide_url: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows error when no link is provided."""
        from bot.plugins.copy import _clone

        mock_get_lang.return_value = 'he'
        mock_provide_url.return_value = 'Please provide a Google Drive URL'
        mock_message.command = ['clone']

        await _clone(mock_client, mock_message)

        mock_message.reply_text.assert_called_once_with(
            'Please provide a Google Drive URL', quote=True
        )

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.get_user_lang')
    @patch('bot.plugins.copy.is_gdrive_link')
    @patch('bot.plugins.copy.Messages.invalid_gdrive_url')
    async def test_shows_error_for_invalid_link(
        self,
        mock_invalid_url: Mock,
        mock_is_gdrive: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows error for invalid Google Drive link."""
        from bot.plugins.copy import _clone

        mock_get_lang.return_value = 'en'
        mock_is_gdrive.return_value = False
        mock_invalid_url.return_value = 'Invalid Google Drive URL'
        mock_message.command = ['clone', 'https://example.com/invalid']

        await _clone(mock_client, mock_message)

        mock_message.reply_text.assert_called_once_with('Invalid Google Drive URL', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.get_user_lang')
    @patch('bot.plugins.copy.is_gdrive_link')
    @patch('bot.plugins.copy._perform_clone_operation')
    async def test_performs_clone_when_link_valid(
        self,
        mock_perform: AsyncMock,
        mock_is_gdrive: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler performs clone when link is valid."""
        from bot.plugins.copy import _clone

        mock_get_lang.return_value = 'he'
        mock_is_gdrive.return_value = True
        mock_message.command = ['clone', 'https://drive.google.com/file/d/abc123']

        await _clone(mock_client, mock_message)

        mock_perform.assert_called_once_with(
            12345, 'https://drive.google.com/file/d/abc123', mock_message, 'he'
        )


class TestHasLinkArgument:
    """Test _has_link_argument helper function."""

    def test_returns_true_when_link_provided(self, mock_message: AsyncMock) -> None:
        """Test that returns True when link argument is provided."""
        from bot.plugins.copy import _has_link_argument

        mock_message.command = ['clone', 'https://drive.google.com/file/d/abc123']

        result = _has_link_argument(mock_message)

        assert result is True

    def test_returns_false_when_no_link(self, mock_message: AsyncMock) -> None:
        """Test that returns False when no link argument."""
        from bot.plugins.copy import _has_link_argument

        mock_message.command = ['clone']

        result = _has_link_argument(mock_message)

        assert result is False


class TestExtractLinkFromCommand:
    """Test _extract_link_from_command helper function."""

    def test_extracts_link_from_command(self, mock_message: AsyncMock) -> None:
        """Test that extracts link from message command."""
        from bot.plugins.copy import _extract_link_from_command

        mock_message.command = ['clone', '  https://drive.google.com/file/d/abc123  ']

        result = _extract_link_from_command(mock_message)

        assert result == 'https://drive.google.com/file/d/abc123'

    def test_strips_whitespace_from_link(self, mock_message: AsyncMock) -> None:
        """Test that strips whitespace from extracted link."""
        from bot.plugins.copy import _extract_link_from_command

        mock_message.command = ['clone', '\n\thttps://example.com\t\n']

        result = _extract_link_from_command(mock_message)

        assert result == 'https://example.com'


class TestIsValidGdriveLink:
    """Test _is_valid_gdrive_link helper function."""

    @patch('bot.plugins.copy.is_gdrive_link')
    def test_returns_true_for_valid_link(self, mock_is_gdrive: Mock) -> None:
        """Test that returns True for valid Google Drive link."""
        from bot.plugins.copy import _is_valid_gdrive_link

        mock_is_gdrive.return_value = True

        result = _is_valid_gdrive_link('https://drive.google.com/file/d/abc123')

        assert result is True
        mock_is_gdrive.assert_called_once_with('https://drive.google.com/file/d/abc123')

    @patch('bot.plugins.copy.is_gdrive_link')
    def test_returns_false_for_invalid_link(self, mock_is_gdrive: Mock) -> None:
        """Test that returns False for invalid link."""
        from bot.plugins.copy import _is_valid_gdrive_link

        mock_is_gdrive.return_value = False

        result = _is_valid_gdrive_link('https://example.com')

        assert result is False


class TestSendMissingLinkError:
    """Test _send_missing_link_error helper function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.Messages.provide_gdrive_url')
    async def test_sends_missing_link_error_message(
        self, mock_provide_url: Mock, mock_message: AsyncMock
    ) -> None:
        """Test that sends error message when link is missing."""
        from bot.plugins.copy import _send_missing_link_error

        mock_provide_url.return_value = 'Please provide URL'

        await _send_missing_link_error(mock_message, 'he')

        mock_provide_url.assert_called_once_with('copy', lang='he')
        mock_message.reply_text.assert_called_once_with('Please provide URL', quote=True)


class TestSendInvalidLinkError:
    """Test _send_invalid_link_error helper function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.Messages.invalid_gdrive_url')
    async def test_sends_invalid_link_error_message(
        self, mock_invalid_url: Mock, mock_message: AsyncMock
    ) -> None:
        """Test that sends error message for invalid link."""
        from bot.plugins.copy import _send_invalid_link_error

        mock_invalid_url.return_value = 'Invalid URL'

        await _send_invalid_link_error(mock_message, 'en')

        mock_invalid_url.assert_called_once_with(lang='en')
        mock_message.reply_text.assert_called_once_with('Invalid URL', quote=True)


class TestPerformCloneOperation:
    """Test _perform_clone_operation function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.LOGGER')
    @patch('bot.plugins.copy.Messages.cloning')
    @patch('bot.plugins.copy._execute_clone')
    async def test_executes_clone_successfully(
        self,
        mock_execute: AsyncMock,
        mock_cloning: Mock,
        mock_logger: Mock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that executes clone operation successfully."""
        from bot.plugins.copy import _perform_clone_operation

        mock_cloning.return_value = 'Cloning...'
        mock_execute.return_value = 'Clone successful'
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _perform_clone_operation(
            12345, 'https://drive.google.com/file/d/abc123', mock_message, 'he'
        )

        mock_logger.info.assert_called_once_with(
            'Copy:12345: https://drive.google.com/file/d/abc123'
        )
        mock_message.reply_text.assert_called_once_with('Cloning...', quote=True)
        sent_message.edit.assert_called_once_with('Clone successful')

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.LOGGER')
    @patch('bot.plugins.copy.Messages.cloning')
    @patch('bot.plugins.copy._execute_clone')
    @patch('bot.plugins.copy._handle_clone_error')
    async def test_handles_clone_error(
        self,
        mock_handle_error: AsyncMock,
        mock_execute: AsyncMock,
        mock_cloning: Mock,
        mock_logger: Mock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handles clone error gracefully."""
        from bot.plugins.copy import _perform_clone_operation

        mock_cloning.return_value = 'Cloning...'
        test_error = Exception('Clone failed')
        mock_execute.side_effect = test_error
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _perform_clone_operation(
            12345, 'https://drive.google.com/file/d/abc123', mock_message, 'en'
        )

        mock_handle_error.assert_called_once_with(test_error, sent_message, 'en')


class TestExecuteClone:
    """Test _execute_clone function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.create_credential_store')
    @patch('bot.plugins.copy.CloneService.create_for_user')
    @patch('bot.plugins.copy._clone_file_or_folder')
    async def test_creates_clone_service_and_executes(
        self, mock_clone_file: AsyncMock, mock_create_service: AsyncMock, mock_create_store: Mock
    ) -> None:
        """Test that creates clone service and executes clone."""
        from bot.plugins.copy import _execute_clone

        mock_store = Mock()
        mock_create_store.return_value = mock_store
        mock_service = Mock()
        mock_create_service.return_value = mock_service
        mock_clone_file.return_value = 'File cloned'

        result = await _execute_clone(12345, 'https://drive.google.com/file/d/abc123', 'he')

        mock_create_store.assert_called_once()
        mock_create_service.assert_called_once_with(12345, mock_store)
        mock_clone_file.assert_called_once_with(
            mock_service, 'https://drive.google.com/file/d/abc123', 12345, 'he'
        )
        assert result == 'File cloned'

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.create_credential_store')
    @patch('bot.plugins.copy.CloneService.create_for_user')
    @patch('bot.plugins.copy.Messages.went_wrong')
    async def test_returns_error_when_service_creation_fails(
        self, mock_went_wrong: Mock, mock_create_service: AsyncMock, mock_create_store: Mock
    ) -> None:
        """Test that returns error when clone service creation fails."""
        from bot.plugins.copy import _execute_clone

        mock_store = Mock()
        mock_create_store.return_value = mock_store
        mock_create_service.return_value = None
        mock_went_wrong.return_value = 'Something went wrong'

        result = await _execute_clone(12345, 'https://drive.google.com/file/d/abc123', 'en')

        assert result == 'Something went wrong'
        mock_went_wrong.assert_called_once_with(lang='en')


class TestCloneFileOrFolder:
    """Test _clone_file_or_folder function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.extract_id_from_gdrive_url')
    @patch('bot.plugins.copy.ParentFolderRepository')
    @patch('bot.plugins.copy.Messages.clone_success')
    async def test_clones_file_to_default_parent(
        self, mock_success: Mock, mock_repo_class: Mock, mock_extract_id: Mock
    ) -> None:
        """Test that clones file to default parent folder."""
        from bot.plugins.copy import _clone_file_or_folder

        mock_extract_id.return_value = 'file123'
        mock_repo = Mock()
        mock_repo.get.return_value = None
        mock_repo_class.return_value = mock_repo

        mock_service = AsyncMock()
        mock_result = Mock()
        mock_result.name = 'test.pdf'
        mock_result.id = 'cloned123'
        mock_service.clone_file = AsyncMock(return_value=mock_result)
        mock_success.return_value = 'Cloned successfully'

        result = await _clone_file_or_folder(
            mock_service, 'https://drive.google.com/file/d/file123', 12345, 'he'
        )

        mock_extract_id.assert_called_once_with('https://drive.google.com/file/d/file123')
        mock_repo.get.assert_called_once_with(12345)
        mock_service.clone_file.assert_called_once_with(file_id='file123', dest_parent_id='root')
        mock_success.assert_called_once_with('test.pdf', 'cloned123', lang='he')
        assert result == 'Cloned successfully'

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.extract_id_from_gdrive_url')
    @patch('bot.plugins.copy.ParentFolderRepository')
    @patch('bot.plugins.copy.Messages.clone_success')
    async def test_clones_file_to_custom_parent(
        self, mock_success: Mock, mock_repo_class: Mock, mock_extract_id: Mock
    ) -> None:
        """Test that clones file to custom parent folder."""
        from bot.plugins.copy import _clone_file_or_folder

        mock_extract_id.return_value = 'file123'
        mock_repo = Mock()
        mock_repo.get.return_value = 'parent456'
        mock_repo_class.return_value = mock_repo

        mock_service = AsyncMock()
        mock_result = Mock()
        mock_result.name = 'document.pdf'
        mock_result.id = 'cloned789'
        mock_service.clone_file = AsyncMock(return_value=mock_result)
        mock_success.return_value = 'Clone success'

        result = await _clone_file_or_folder(
            mock_service, 'https://drive.google.com/file/d/file123', 12345, 'en'
        )

        mock_service.clone_file.assert_called_once_with(
            file_id='file123', dest_parent_id='parent456'
        )
        assert result == 'Clone success'


class TestHandleCloneError:
    """Test _handle_clone_error function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.LOGGER')
    @patch('bot.plugins.copy.Messages.went_wrong')
    async def test_logs_error_and_updates_message(
        self, mock_went_wrong: Mock, mock_logger: Mock
    ) -> None:
        """Test that logs error and updates message."""
        from bot.plugins.copy import _handle_clone_error

        test_error = Exception('Clone failed')
        mock_went_wrong.return_value = 'Something went wrong'
        sent_message = AsyncMock()

        await _handle_clone_error(test_error, sent_message, 'he')

        mock_logger.error.assert_called_once_with('Clone error: Clone failed', exc_info=True)
        sent_message.edit.assert_called_once_with('Something went wrong')
        mock_went_wrong.assert_called_once_with(lang='he')


class TestIntegrationScenarios:
    """Test integration scenarios."""

    @pytest.mark.asyncio
    @patch('bot.plugins.copy.get_user_lang')
    @patch('bot.plugins.copy.is_gdrive_link')
    @patch('bot.plugins.copy.extract_id_from_gdrive_url')
    @patch('bot.plugins.copy.create_credential_store')
    @patch('bot.plugins.copy.CloneService.create_for_user')
    @patch('bot.plugins.copy.ParentFolderRepository')
    @patch('bot.plugins.copy.LOGGER')
    async def test_complete_clone_flow(
        self,
        mock_logger: Mock,
        mock_repo_class: Mock,
        mock_create_service: AsyncMock,
        mock_create_store: Mock,
        mock_extract_id: Mock,
        mock_is_gdrive: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test complete clone flow from validation to success."""
        from bot.plugins.copy import _clone

        mock_get_lang.return_value = 'he'
        mock_is_gdrive.return_value = True
        mock_extract_id.return_value = 'file123'

        mock_store = Mock()
        mock_create_store.return_value = mock_store

        mock_service = AsyncMock()
        mock_result = Mock()
        mock_result.name = 'test.pdf'
        mock_result.id = 'cloned123'
        mock_service.clone_file = AsyncMock(return_value=mock_result)
        mock_create_service.return_value = mock_service

        mock_repo = Mock()
        mock_repo.get.return_value = 'parent456'
        mock_repo_class.return_value = mock_repo

        mock_message.command = ['clone', 'https://drive.google.com/file/d/file123']
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        with patch('bot.plugins.copy.Messages'):
            await _clone(mock_client, mock_message)

            mock_create_service.assert_called_once_with(12345, mock_store)
            mock_service.clone_file.assert_called_once_with(
                file_id='file123', dest_parent_id='parent456'
            )
            sent_message.edit.assert_called_once()
