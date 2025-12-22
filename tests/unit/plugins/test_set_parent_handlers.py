"""
Tests for bot/plugins/set_parent.py

Tests validate parent folder management for Google Drive with
folder validation and repository integration.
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
    message.command = ['setfolder']
    message.reply_text = AsyncMock()
    return message


@pytest.fixture
def mock_parent_repo() -> Mock:
    """Create mock ParentFolderRepository."""
    repo = Mock()
    repo.get = Mock()
    repo.save = Mock()
    repo.delete = Mock()
    return repo


class TestSetParentHandler:
    """Test _set_parent handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.get_user_lang')
    @patch('bot.plugins.set_parent.ParentFolderRepository')
    @patch('bot.helpers.sql_helper.SESSION')
    @patch('bot.plugins.set_parent._show_current_parent')
    async def test_shows_current_parent_when_no_argument(
        self,
        mock_show_current: AsyncMock,
        mock_session: Mock,
        mock_repo_class: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that handler shows current parent when no argument."""
        from bot.plugins.set_parent import _set_parent

        mock_get_lang.return_value = 'he'
        mock_repo_class.return_value = mock_parent_repo
        mock_message.command = ['setfolder']

        await _set_parent(mock_client, mock_message)

        mock_show_current.assert_called_once_with(12345, mock_parent_repo, mock_message, 'he')

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.get_user_lang')
    @patch('bot.plugins.set_parent.ParentFolderRepository')
    @patch('bot.helpers.sql_helper.SESSION')
    @patch('bot.plugins.set_parent._handle_clear_parent')
    async def test_handles_clear_command(
        self,
        mock_handle_clear: AsyncMock,
        mock_session: Mock,
        mock_repo_class: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that handler clears parent when clear command."""
        from bot.plugins.set_parent import _set_parent

        mock_get_lang.return_value = 'en'
        mock_repo_class.return_value = mock_parent_repo
        mock_message.command = ['setfolder', 'clear']

        await _set_parent(mock_client, mock_message)

        mock_handle_clear.assert_called_once_with(12345, mock_parent_repo, mock_message, 'en')

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.get_user_lang')
    @patch('bot.plugins.set_parent.ParentFolderRepository')
    @patch('bot.helpers.sql_helper.SESSION')
    @patch('bot.plugins.set_parent._handle_set_parent')
    async def test_handles_set_parent_with_link(
        self,
        mock_handle_set: AsyncMock,
        mock_session: Mock,
        mock_repo_class: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that handler sets parent when link provided."""
        from bot.plugins.set_parent import _set_parent

        mock_get_lang.return_value = 'he'
        mock_repo_class.return_value = mock_parent_repo
        mock_message.command = ['setfolder', 'https://drive.google.com/drive/folders/abc123']

        await _set_parent(mock_client, mock_message)

        mock_handle_set.assert_called_once_with(
            12345,
            'https://drive.google.com/drive/folders/abc123',
            mock_parent_repo,
            mock_message,
            'he',
        )


class TestHasCommandArgument:
    """Test _has_command_argument helper function."""

    def test_returns_true_when_argument_present(self, mock_message: AsyncMock) -> None:
        """Test that returns True when command has argument."""
        from bot.plugins.set_parent import _has_command_argument

        mock_message.command = ['setfolder', 'clear']

        result = _has_command_argument(mock_message)

        assert result is True

    def test_returns_false_when_no_argument(self, mock_message: AsyncMock) -> None:
        """Test that returns False when no argument."""
        from bot.plugins.set_parent import _has_command_argument

        mock_message.command = ['setfolder']

        result = _has_command_argument(mock_message)

        assert result is False


class TestExtractLinkFromCommand:
    """Test _extract_link_from_command helper function."""

    def test_extracts_link_from_command(self, mock_message: AsyncMock) -> None:
        """Test that extracts link from command."""
        from bot.plugins.set_parent import _extract_link_from_command

        mock_message.command = ['setfolder', 'https://example.com/folder']

        result = _extract_link_from_command(mock_message)

        assert result == 'https://example.com/folder'


class TestIsClearCommand:
    """Test _is_clear_command helper function."""

    def test_returns_true_for_lowercase_clear(self) -> None:
        """Test that returns True for lowercase 'clear'."""
        from bot.plugins.set_parent import _is_clear_command

        result = _is_clear_command('clear')

        assert result is True

    def test_returns_true_for_uppercase_clear(self) -> None:
        """Test that returns True for uppercase 'CLEAR'."""
        from bot.plugins.set_parent import _is_clear_command

        result = _is_clear_command('CLEAR')

        assert result is True

    def test_returns_false_for_non_clear_command(self) -> None:
        """Test that returns False for non-clear command."""
        from bot.plugins.set_parent import _is_clear_command

        result = _is_clear_command('https://example.com')

        assert result is False


class TestShowCurrentParent:
    """Test _show_current_parent function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.Messages.current_parent')
    async def test_shows_parent_id_when_set(
        self, mock_current_parent: Mock, mock_message: AsyncMock, mock_parent_repo: Mock
    ) -> None:
        """Test that shows parent ID when parent is set."""
        from bot.plugins.set_parent import _show_current_parent

        mock_parent_repo.get.return_value = 'parent123'
        mock_current_parent.return_value = 'Current parent: parent123'

        await _show_current_parent(12345, mock_parent_repo, mock_message, 'he')

        mock_parent_repo.get.assert_called_once_with(12345)
        mock_current_parent.assert_called_once_with('parent123', lang='he')
        mock_message.reply_text.assert_called_once_with('Current parent: parent123', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.Messages.current_parent')
    async def test_shows_not_set_when_no_parent(
        self, mock_current_parent: Mock, mock_message: AsyncMock, mock_parent_repo: Mock
    ) -> None:
        """Test that shows 'not set' when no parent configured."""
        from bot.plugins.set_parent import _show_current_parent

        mock_parent_repo.get.return_value = None
        mock_current_parent.return_value = 'Current parent: not set'

        await _show_current_parent(12345, mock_parent_repo, mock_message, 'en')

        mock_current_parent.assert_called_once_with('not set', lang='en')
        mock_message.reply_text.assert_called_once_with('Current parent: not set', quote=True)


class TestHandleClearParent:
    """Test _handle_clear_parent function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.LOGGER')
    @patch('bot.plugins.set_parent.Messages.parent_clear_success')
    async def test_clears_parent_successfully(
        self,
        mock_clear_success: Mock,
        mock_logger: Mock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that clears parent successfully."""
        from bot.plugins.set_parent import _handle_clear_parent

        mock_clear_success.return_value = 'Parent folder cleared'

        await _handle_clear_parent(12345, mock_parent_repo, mock_message, 'he')

        mock_parent_repo.delete.assert_called_once_with(12345)
        mock_message.reply_text.assert_called_once_with('Parent folder cleared', quote=True)
        mock_logger.info.assert_called_once_with('ParentCleared:12345')


class TestHandleSetParent:
    """Test _handle_set_parent function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.Messages.checking_link')
    @patch('bot.plugins.set_parent._execute_set_parent')
    async def test_executes_set_parent_successfully(
        self,
        mock_execute: AsyncMock,
        mock_checking: Mock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that executes set parent successfully."""
        from bot.plugins.set_parent import _handle_set_parent

        mock_checking.return_value = 'Checking link...'
        mock_execute.return_value = 'Parent folder set'
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _handle_set_parent(
            12345,
            'https://drive.google.com/drive/folders/folder123',
            mock_parent_repo,
            mock_message,
            'he',
        )

        mock_message.reply_text.assert_called_once_with('Checking link...', quote=True)
        mock_execute.assert_called_once_with(
            12345, 'https://drive.google.com/drive/folders/folder123', mock_parent_repo, 'he'
        )
        sent_message.edit.assert_called_once_with('Parent folder set')

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.Messages.checking_link')
    @patch('bot.plugins.set_parent.Messages.invalid_gdrive_url')
    @patch('bot.plugins.set_parent._execute_set_parent')
    async def test_handles_index_error_gracefully(
        self,
        mock_execute: AsyncMock,
        mock_invalid_url: Mock,
        mock_checking: Mock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that handles IndexError gracefully."""
        from bot.plugins.set_parent import _handle_set_parent

        mock_checking.return_value = 'Checking...'
        mock_invalid_url.return_value = 'Invalid Google Drive URL'
        mock_execute.side_effect = IndexError('Invalid URL')
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _handle_set_parent(12345, 'invalid_link', mock_parent_repo, mock_message, 'en')

        mock_invalid_url.assert_called_once_with(lang='en')
        sent_message.edit.assert_called_once_with('Invalid Google Drive URL')

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.Messages.checking_link')
    @patch('bot.plugins.set_parent._execute_set_parent')
    @patch('bot.plugins.set_parent._handle_set_parent_error')
    async def test_handles_general_exception(
        self,
        mock_handle_error: AsyncMock,
        mock_execute: AsyncMock,
        mock_checking: Mock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that handles general exceptions."""
        from bot.plugins.set_parent import _handle_set_parent

        mock_checking.return_value = 'Checking...'
        test_error = Exception('API error')
        mock_execute.side_effect = test_error
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _handle_set_parent(12345, 'https://example.com', mock_parent_repo, mock_message, 'he')

        mock_handle_error.assert_called_once_with(test_error, sent_message, 'he')


class TestExecuteSetParent:
    """Test _execute_set_parent function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.extract_id_from_gdrive_url')
    @patch('bot.plugins.set_parent._check_if_folder')
    @patch('bot.plugins.set_parent.LOGGER')
    @patch('bot.plugins.set_parent.Messages.parent_set_success')
    async def test_sets_parent_successfully(
        self,
        mock_set_success: Mock,
        mock_logger: Mock,
        mock_check_folder: AsyncMock,
        mock_extract_id: Mock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that sets parent successfully."""
        from bot.plugins.set_parent import _execute_set_parent

        mock_extract_id.return_value = 'folder123'
        mock_check_folder.return_value = True
        mock_set_success.return_value = 'Parent folder set successfully'

        result = await _execute_set_parent(
            12345, 'https://drive.google.com/drive/folders/folder123', mock_parent_repo, 'he'
        )

        mock_extract_id.assert_called_once_with('https://drive.google.com/drive/folders/folder123')
        mock_check_folder.assert_called_once_with(12345, 'folder123')
        mock_parent_repo.save.assert_called_once_with(12345, 'folder123')
        mock_logger.info.assert_called_once_with('SetParent:12345: folder123')
        mock_set_success.assert_called_once_with('folder123', lang='he')
        assert result == 'Parent folder set successfully'

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.extract_id_from_gdrive_url')
    @patch('bot.plugins.set_parent._check_if_folder')
    @patch('bot.plugins.set_parent.Messages.not_folder_link')
    async def test_returns_error_when_not_folder(
        self,
        mock_not_folder: Mock,
        mock_check_folder: AsyncMock,
        mock_extract_id: Mock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test that returns error when link is not a folder."""
        from bot.plugins.set_parent import _execute_set_parent

        mock_extract_id.return_value = 'file123'
        mock_check_folder.return_value = False
        mock_not_folder.return_value = 'Link is not a folder'

        result = await _execute_set_parent(
            12345, 'https://drive.google.com/file/d/file123', mock_parent_repo, 'en'
        )

        mock_not_folder.assert_called_once_with(lang='en')
        mock_parent_repo.save.assert_not_called()
        assert result == 'Link is not a folder'


class TestCheckIfFolder:
    """Test _check_if_folder function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.create_credential_store')
    @patch('bot.plugins.set_parent.GoogleDriveClient')
    async def test_returns_true_when_folder(
        self, mock_client_class: Mock, mock_create_store: Mock
    ) -> None:
        """Test that returns True when file is a folder."""
        from bot.plugins.set_parent import _check_if_folder

        mock_store = AsyncMock()
        mock_creds = Mock()
        mock_store.get = AsyncMock(return_value=mock_creds)
        mock_create_store.return_value = mock_store

        mock_client = AsyncMock()
        mock_client.get_file_metadata = AsyncMock(
            return_value={'mimeType': 'application/vnd.google-apps.folder'}
        )
        mock_client_class.return_value = mock_client

        result = await _check_if_folder(12345, 'folder123')

        mock_create_store.assert_called_once()
        mock_store.get.assert_called_once_with(12345)
        mock_client_class.assert_called_once_with(credentials=mock_creds)
        mock_client.get_file_metadata.assert_called_once_with(
            file_id='folder123', fields='mimeType'
        )
        assert result is True

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.create_credential_store')
    @patch('bot.plugins.set_parent.GoogleDriveClient')
    async def test_returns_false_when_file(
        self, mock_client_class: Mock, mock_create_store: Mock
    ) -> None:
        """Test that returns False when file is not a folder."""
        from bot.plugins.set_parent import _check_if_folder

        mock_store = AsyncMock()
        mock_creds = Mock()
        mock_store.get = AsyncMock(return_value=mock_creds)
        mock_create_store.return_value = mock_store

        mock_client = AsyncMock()
        mock_client.get_file_metadata = AsyncMock(return_value={'mimeType': 'application/pdf'})
        mock_client_class.return_value = mock_client

        result = await _check_if_folder(12345, 'file123')

        assert result is False

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.create_credential_store')
    async def test_returns_false_when_no_credentials(self, mock_create_store: Mock) -> None:
        """Test that returns False when no credentials available."""
        from bot.plugins.set_parent import _check_if_folder

        mock_store = AsyncMock()
        mock_store.get = AsyncMock(return_value=None)
        mock_create_store.return_value = mock_store

        result = await _check_if_folder(12345, 'folder123')

        assert result is False


class TestHandleSetParentError:
    """Test _handle_set_parent_error function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.LOGGER')
    @patch('bot.plugins.set_parent.Messages.went_wrong')
    async def test_logs_error_and_updates_message(
        self, mock_went_wrong: Mock, mock_logger: Mock
    ) -> None:
        """Test that logs error and updates message."""
        from bot.plugins.set_parent import _handle_set_parent_error

        test_error = Exception('API error')
        mock_went_wrong.return_value = 'Something went wrong'
        sent_message = AsyncMock()

        await _handle_set_parent_error(test_error, sent_message, 'he')

        mock_logger.error.assert_called_once_with('SetParent error: API error', exc_info=True)
        sent_message.edit.assert_called_once_with('Something went wrong')
        mock_went_wrong.assert_called_once_with(lang='he')


class TestIntegrationScenarios:
    """Test integration scenarios."""

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.get_user_lang')
    @patch('bot.plugins.set_parent.ParentFolderRepository')
    @patch('bot.helpers.sql_helper.SESSION')
    @patch('bot.plugins.set_parent.extract_id_from_gdrive_url')
    @patch('bot.plugins.set_parent.create_credential_store')
    @patch('bot.plugins.set_parent.GoogleDriveClient')
    @patch('bot.plugins.set_parent.LOGGER')
    async def test_complete_set_parent_flow(
        self,
        mock_logger: Mock,
        mock_client_class: Mock,
        mock_create_store: Mock,
        mock_extract_id: Mock,
        mock_session: Mock,
        mock_repo_class: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test complete set parent flow from validation to success."""
        from bot.plugins.set_parent import _set_parent

        mock_get_lang.return_value = 'he'
        mock_repo_class.return_value = mock_parent_repo
        mock_extract_id.return_value = 'folder123'

        mock_store = AsyncMock()
        mock_creds = Mock()
        mock_store.get = AsyncMock(return_value=mock_creds)
        mock_create_store.return_value = mock_store

        mock_drive_client = AsyncMock()
        mock_drive_client.get_file_metadata = AsyncMock(
            return_value={'mimeType': 'application/vnd.google-apps.folder'}
        )
        mock_client_class.return_value = mock_drive_client

        mock_message.command = ['setfolder', 'https://drive.google.com/drive/folders/folder123']
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        with patch('bot.plugins.set_parent.Messages'):
            await _set_parent(mock_client, mock_message)

            mock_drive_client.get_file_metadata.assert_called_once_with(
                file_id='folder123', fields='mimeType'
            )
            mock_parent_repo.save.assert_called_once_with(12345, 'folder123')
            sent_message.edit.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.plugins.set_parent.get_user_lang')
    @patch('bot.plugins.set_parent.ParentFolderRepository')
    @patch('bot.helpers.sql_helper.SESSION')
    @patch('bot.plugins.set_parent.LOGGER')
    async def test_complete_clear_parent_flow(
        self,
        mock_logger: Mock,
        mock_session: Mock,
        mock_repo_class: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_parent_repo: Mock,
    ) -> None:
        """Test complete clear parent flow."""
        from bot.plugins.set_parent import _set_parent

        mock_get_lang.return_value = 'en'
        mock_repo_class.return_value = mock_parent_repo
        mock_message.command = ['setfolder', 'clear']

        with patch('bot.plugins.set_parent.Messages'):
            await _set_parent(mock_client, mock_message)

            mock_parent_repo.delete.assert_called_once_with(12345)
            mock_message.reply_text.assert_called_once()
