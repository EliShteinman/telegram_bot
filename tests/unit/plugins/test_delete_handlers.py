"""
Tests for bot/plugins/delete.py

Tests validate Google Drive file deletion and trash management
with link extraction from commands and replies.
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
    message.command = ['delete', 'https://drive.google.com/file/d/abc123']
    message.reply_to_message = None
    message.reply_text = AsyncMock()
    return message


class TestDeleteHandler:
    """Test _delete handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.get_user_lang')
    @patch('bot.plugins.delete.Messages.provide_gdrive_url')
    async def test_shows_error_when_no_link_provided(
        self,
        mock_provide_url: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows error when no link is provided."""
        from bot.plugins.delete import _delete

        mock_get_lang.return_value = 'he'
        mock_provide_url.return_value = 'Please provide a link'
        mock_message.command = ['delete']
        mock_message.reply_to_message = None

        await _delete(mock_client, mock_message)

        mock_message.reply_text.assert_called_once_with('Please provide a link', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.get_user_lang')
    @patch('bot.plugins.delete._perform_delete_operation')
    async def test_performs_delete_when_link_in_command(
        self,
        mock_perform: AsyncMock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler performs delete when link is in command."""
        from bot.plugins.delete import _delete

        mock_get_lang.return_value = 'en'
        mock_message.command = ['delete', 'https://drive.google.com/file/d/abc123']

        await _delete(mock_client, mock_message)

        mock_perform.assert_called_once_with(
            12345, 'https://drive.google.com/file/d/abc123', mock_message, 'en'
        )

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.get_user_lang')
    @patch('bot.plugins.delete._perform_delete_operation')
    async def test_extracts_link_from_reply(
        self,
        mock_perform: AsyncMock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler extracts link from reply message."""
        from bot.plugins.delete import _delete

        mock_get_lang.return_value = 'he'
        mock_message.command = ['delete']

        mock_entity = Mock()
        mock_entity.url = 'https://drive.google.com/file/d/reply123'
        mock_reply = Mock()
        mock_reply.entities = [mock_entity]
        mock_message.reply_to_message = mock_reply

        await _delete(mock_client, mock_message)

        mock_perform.assert_called_once_with(
            12345, 'https://drive.google.com/file/d/reply123', mock_message, 'he'
        )


class TestExtractLinkFromMessage:
    """Test _extract_link_from_message function."""

    @pytest.mark.asyncio
    async def test_returns_command_argument_when_present(self, mock_message: AsyncMock) -> None:
        """Test that returns command argument when present."""
        from bot.plugins.delete import _extract_link_from_message

        mock_message.command = ['delete', 'https://example.com/file123']

        result = await _extract_link_from_message(mock_message)

        assert result == 'https://example.com/file123'

    @pytest.mark.asyncio
    async def test_extracts_url_from_reply_when_no_argument(self, mock_message: AsyncMock) -> None:
        """Test that extracts URL from reply when no command argument."""
        from bot.plugins.delete import _extract_link_from_message

        mock_message.command = ['delete']
        mock_entity = Mock()
        mock_entity.url = 'https://drive.google.com/file/d/reply123'
        mock_reply = Mock()
        mock_reply.entities = [mock_entity]
        mock_message.reply_to_message = mock_reply

        result = await _extract_link_from_message(mock_message)

        assert result == 'https://drive.google.com/file/d/reply123'

    @pytest.mark.asyncio
    async def test_returns_none_when_no_link_available(self, mock_message: AsyncMock) -> None:
        """Test that returns None when no link is available."""
        from bot.plugins.delete import _extract_link_from_message

        mock_message.command = ['delete']
        mock_message.reply_to_message = None

        result = await _extract_link_from_message(mock_message)

        assert result is None


class TestHasCommandArgument:
    """Test _has_command_argument helper function."""

    def test_returns_true_when_argument_present(self, mock_message: AsyncMock) -> None:
        """Test that returns True when command has argument."""
        from bot.plugins.delete import _has_command_argument

        mock_message.command = ['delete', 'https://example.com']

        result = _has_command_argument(mock_message)

        assert result is True

    def test_returns_false_when_no_argument(self, mock_message: AsyncMock) -> None:
        """Test that returns False when command has no argument."""
        from bot.plugins.delete import _has_command_argument

        mock_message.command = ['delete']

        result = _has_command_argument(mock_message)

        assert result is False


class TestHasReplyWithUrl:
    """Test _has_reply_with_url helper function."""

    def test_returns_true_when_reply_has_entities(self, mock_message: AsyncMock) -> None:
        """Test that returns True when reply has URL entities."""
        from bot.plugins.delete import _has_reply_with_url

        mock_reply = Mock()
        mock_reply.entities = [Mock()]
        mock_message.reply_to_message = mock_reply

        result = _has_reply_with_url(mock_message)

        assert result

    def test_returns_false_when_no_reply(self, mock_message: AsyncMock) -> None:
        """Test that returns False when no reply message."""
        from bot.plugins.delete import _has_reply_with_url

        mock_message.reply_to_message = None

        result = _has_reply_with_url(mock_message)

        assert not result

    def test_returns_false_when_reply_has_no_entities(self, mock_message: AsyncMock) -> None:
        """Test that returns False when reply has no entities."""
        from bot.plugins.delete import _has_reply_with_url

        mock_reply = Mock()
        mock_reply.entities = None
        mock_message.reply_to_message = mock_reply

        result = _has_reply_with_url(mock_message)

        assert not result


class TestExtractUrlFromReply:
    """Test _extract_url_from_reply helper function."""

    def test_extracts_url_from_second_entity(self, mock_message: AsyncMock) -> None:
        """Test that extracts URL from second entity when present."""
        from bot.plugins.delete import _extract_url_from_reply

        mock_entity1 = Mock()
        mock_entity2 = Mock()
        mock_entity2.url = 'https://example.com/second'
        mock_reply = Mock()
        mock_reply.entities = [mock_entity1, mock_entity2]
        mock_message.reply_to_message = mock_reply

        result = _extract_url_from_reply(mock_message)

        assert result == 'https://example.com/second'

    def test_extracts_url_from_first_entity(self, mock_message: AsyncMock) -> None:
        """Test that extracts URL from first entity when second unavailable."""
        from bot.plugins.delete import _extract_url_from_reply

        mock_entity = Mock()
        mock_entity.url = 'https://example.com/first'
        mock_reply = Mock()
        mock_reply.entities = [mock_entity]
        mock_message.reply_to_message = mock_reply

        result = _extract_url_from_reply(mock_message)

        assert result == 'https://example.com/first'

    def test_returns_none_when_no_url_attribute(self, mock_message: AsyncMock) -> None:
        """Test that returns None when entities have no url attribute."""
        from bot.plugins.delete import _extract_url_from_reply

        mock_entity = Mock(spec=[])
        mock_reply = Mock()
        mock_reply.entities = [mock_entity]
        mock_message.reply_to_message = mock_reply

        result = _extract_url_from_reply(mock_message)

        assert result is None


class TestSendMissingLinkError:
    """Test _send_missing_link_error helper function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.Messages.provide_gdrive_url')
    async def test_sends_missing_link_error_message(
        self, mock_provide_url: Mock, mock_message: AsyncMock
    ) -> None:
        """Test that sends error message when link is missing."""
        from bot.plugins.delete import _send_missing_link_error

        mock_provide_url.return_value = 'Please provide URL'

        await _send_missing_link_error(mock_message, 'he')

        mock_provide_url.assert_called_once_with('delete', lang='he')
        mock_message.reply_text.assert_called_once_with('Please provide URL', quote=True)


class TestPerformDeleteOperation:
    """Test _perform_delete_operation function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.LOGGER')
    @patch('bot.plugins.delete.Messages.checking_link')
    @patch('bot.plugins.delete._execute_delete')
    async def test_executes_delete_successfully(
        self,
        mock_execute: AsyncMock,
        mock_checking: Mock,
        mock_logger: Mock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that executes delete operation successfully."""
        from bot.plugins.delete import _perform_delete_operation

        mock_checking.return_value = 'Checking...'
        mock_execute.return_value = 'Deleted successfully'
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _perform_delete_operation(
            12345, 'https://drive.google.com/file/d/abc123', mock_message, 'he'
        )

        mock_message.reply_text.assert_called_once_with('Checking...', quote=True)
        mock_logger.info.assert_called_once_with(
            'Delete:12345: https://drive.google.com/file/d/abc123'
        )
        sent_message.edit.assert_called_once_with('Deleted successfully')

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.LOGGER')
    @patch('bot.plugins.delete.Messages.checking_link')
    @patch('bot.plugins.delete._execute_delete')
    @patch('bot.plugins.delete._handle_delete_error')
    async def test_handles_delete_error(
        self,
        mock_handle_error: AsyncMock,
        mock_execute: AsyncMock,
        mock_checking: Mock,
        mock_logger: Mock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handles delete error gracefully."""
        from bot.plugins.delete import _perform_delete_operation

        mock_checking.return_value = 'Checking...'
        test_error = Exception('Delete failed')
        mock_execute.side_effect = test_error
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _perform_delete_operation(
            12345, 'https://drive.google.com/file/d/abc123', mock_message, 'en'
        )

        mock_handle_error.assert_called_once_with(test_error, sent_message, 'en')


class TestExecuteDelete:
    """Test _execute_delete function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.create_credential_store')
    @patch('bot.plugins.delete.DeleteService.create_for_user')
    @patch('bot.plugins.delete.extract_id_from_gdrive_url')
    @patch('bot.plugins.delete._format_delete_result')
    async def test_executes_delete_successfully(
        self,
        mock_format: Mock,
        mock_extract_id: Mock,
        mock_create_service: AsyncMock,
        mock_create_store: Mock,
    ) -> None:
        """Test that executes delete successfully."""
        from bot.plugins.delete import _execute_delete

        mock_store = Mock()
        mock_create_store.return_value = mock_store
        mock_service = AsyncMock()
        mock_service.delete_file = AsyncMock(return_value=True)
        mock_create_service.return_value = mock_service
        mock_extract_id.return_value = 'file123'
        mock_format.return_value = 'Deleted successfully'

        result = await _execute_delete(12345, 'https://drive.google.com/file/d/file123', 'he')

        mock_create_store.assert_called_once()
        mock_create_service.assert_called_once_with(12345, mock_store)
        mock_extract_id.assert_called_once_with('https://drive.google.com/file/d/file123')
        mock_service.delete_file.assert_called_once_with('file123')
        mock_format.assert_called_once_with(True, 'he')
        assert result == 'Deleted successfully'

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.create_credential_store')
    @patch('bot.plugins.delete.DeleteService.create_for_user')
    @patch('bot.plugins.delete.Messages.went_wrong')
    async def test_returns_error_when_service_creation_fails(
        self, mock_went_wrong: Mock, mock_create_service: AsyncMock, mock_create_store: Mock
    ) -> None:
        """Test that returns error when service creation fails."""
        from bot.plugins.delete import _execute_delete

        mock_store = Mock()
        mock_create_store.return_value = mock_store
        mock_create_service.return_value = None
        mock_went_wrong.return_value = 'Something went wrong'

        result = await _execute_delete(12345, 'https://drive.google.com/file/d/file123', 'en')

        assert result == 'Something went wrong'
        mock_went_wrong.assert_called_once_with(lang='en')


class TestFormatDeleteResult:
    """Test _format_delete_result function."""

    @patch('bot.plugins.delete.Messages.deleted_successfully')
    def test_returns_success_message_when_deleted(self, mock_deleted: Mock) -> None:
        """Test that returns success message when file deleted."""
        from bot.plugins.delete import _format_delete_result

        mock_deleted.return_value = 'File deleted successfully'

        result = _format_delete_result(True, 'he')

        mock_deleted.assert_called_once_with('file', lang='he')
        assert result == 'File deleted successfully'

    @patch('bot.plugins.delete.Messages.file_not_found_message')
    def test_returns_not_found_message_when_failed(self, mock_not_found: Mock) -> None:
        """Test that returns not found message when delete failed."""
        from bot.plugins.delete import _format_delete_result

        mock_not_found.return_value = 'File not found'

        result = _format_delete_result(False, 'en')

        mock_not_found.assert_called_once_with('file', lang='en')
        assert result == 'File not found'


class TestHandleDeleteError:
    """Test _handle_delete_error function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.LOGGER')
    @patch('bot.plugins.delete.Messages.went_wrong')
    async def test_logs_error_and_updates_message(
        self, mock_went_wrong: Mock, mock_logger: Mock
    ) -> None:
        """Test that logs error and updates message."""
        from bot.plugins.delete import _handle_delete_error

        test_error = Exception('Delete failed')
        mock_went_wrong.return_value = 'Something went wrong'
        sent_message = AsyncMock()

        await _handle_delete_error(test_error, sent_message, 'he')

        mock_logger.error.assert_called_once_with('Delete error: Delete failed', exc_info=True)
        sent_message.edit.assert_called_once_with('Something went wrong')
        mock_went_wrong.assert_called_once_with(lang='he')


class TestEmptyTrashHandler:
    """Test _empty_trash handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.get_user_lang')
    @patch('bot.plugins.delete._perform_empty_trash_operation')
    async def test_performs_empty_trash(
        self,
        mock_perform: AsyncMock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler performs empty trash operation."""
        from bot.plugins.delete import _empty_trash

        mock_get_lang.return_value = 'en'

        await _empty_trash(mock_client, mock_message)

        mock_perform.assert_called_once_with(12345, mock_message, 'en')


class TestPerformEmptyTrashOperation:
    """Test _perform_empty_trash_operation function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.LOGGER')
    @patch('bot.plugins.delete._execute_empty_trash')
    async def test_executes_empty_trash_successfully(
        self, mock_execute: AsyncMock, mock_logger: Mock, mock_message: AsyncMock
    ) -> None:
        """Test that executes empty trash successfully."""
        from bot.plugins.delete import _perform_empty_trash_operation

        mock_execute.return_value = 'Trash emptied'

        await _perform_empty_trash_operation(12345, mock_message, 'he')

        mock_logger.info.assert_called_once_with('EmptyTrash: 12345')
        mock_message.reply_text.assert_called_once_with('Trash emptied', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.LOGGER')
    @patch('bot.plugins.delete._execute_empty_trash')
    @patch('bot.plugins.delete._handle_empty_trash_error')
    async def test_handles_empty_trash_error(
        self,
        mock_handle_error: AsyncMock,
        mock_execute: AsyncMock,
        mock_logger: Mock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handles empty trash error gracefully."""
        from bot.plugins.delete import _perform_empty_trash_operation

        test_error = Exception('Empty trash failed')
        mock_execute.side_effect = test_error

        await _perform_empty_trash_operation(12345, mock_message, 'en')

        mock_handle_error.assert_called_once_with(test_error, mock_message, 'en')


class TestExecuteEmptyTrash:
    """Test _execute_empty_trash function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.create_credential_store')
    @patch('bot.plugins.delete.DeleteService.create_for_user')
    @patch('bot.plugins.delete._format_empty_trash_result')
    async def test_executes_empty_trash_successfully(
        self, mock_format: Mock, mock_create_service: AsyncMock, mock_create_store: Mock
    ) -> None:
        """Test that executes empty trash successfully."""
        from bot.plugins.delete import _execute_empty_trash

        mock_store = Mock()
        mock_create_store.return_value = mock_store
        mock_service = AsyncMock()
        mock_service.empty_trash = AsyncMock(return_value=True)
        mock_create_service.return_value = mock_service
        mock_format.return_value = 'Trash emptied'

        result = await _execute_empty_trash(12345, 'he')

        mock_create_store.assert_called_once()
        mock_create_service.assert_called_once_with(12345, mock_store)
        mock_service.empty_trash.assert_called_once()
        mock_format.assert_called_once_with(True, 'he')
        assert result == 'Trash emptied'

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.create_credential_store')
    @patch('bot.plugins.delete.DeleteService.create_for_user')
    @patch('bot.plugins.delete.Messages.went_wrong')
    async def test_returns_error_when_service_creation_fails(
        self, mock_went_wrong: Mock, mock_create_service: AsyncMock, mock_create_store: Mock
    ) -> None:
        """Test that returns error when service creation fails."""
        from bot.plugins.delete import _execute_empty_trash

        mock_store = Mock()
        mock_create_store.return_value = mock_store
        mock_create_service.return_value = None
        mock_went_wrong.return_value = 'Something went wrong'

        result = await _execute_empty_trash(12345, 'en')

        assert result == 'Something went wrong'
        mock_went_wrong.assert_called_once_with(lang='en')


class TestFormatEmptyTrashResult:
    """Test _format_empty_trash_result function."""

    @patch('bot.plugins.delete.Messages.empty_trash')
    def test_returns_success_message_when_emptied(self, mock_empty: Mock) -> None:
        """Test that returns success message when trash emptied."""
        from bot.plugins.delete import _format_empty_trash_result

        mock_empty.return_value = 'Trash emptied successfully'

        result = _format_empty_trash_result(True, 'he')

        mock_empty.assert_called_once_with(lang='he')
        assert result == 'Trash emptied successfully'

    @patch('bot.plugins.delete.Messages.went_wrong')
    def test_returns_error_message_when_failed(self, mock_went_wrong: Mock) -> None:
        """Test that returns error message when empty trash failed."""
        from bot.plugins.delete import _format_empty_trash_result

        mock_went_wrong.return_value = 'Something went wrong'

        result = _format_empty_trash_result(False, 'en')

        mock_went_wrong.assert_called_once_with(lang='en')
        assert result == 'Something went wrong'


class TestHandleEmptyTrashError:
    """Test _handle_empty_trash_error function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.LOGGER')
    @patch('bot.plugins.delete.Messages.went_wrong')
    async def test_logs_error_and_sends_message(
        self, mock_went_wrong: Mock, mock_logger: Mock, mock_message: AsyncMock
    ) -> None:
        """Test that logs error and sends error message."""
        from bot.plugins.delete import _handle_empty_trash_error

        test_error = Exception('Empty trash failed')
        mock_went_wrong.return_value = 'Something went wrong'

        await _handle_empty_trash_error(test_error, mock_message, 'he')

        mock_logger.error.assert_called_once_with(
            'Empty trash error: Empty trash failed', exc_info=True
        )
        mock_message.reply_text.assert_called_once_with('Something went wrong', quote=True)
        mock_went_wrong.assert_called_once_with(lang='he')


class TestIntegrationScenarios:
    """Test integration scenarios."""

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.get_user_lang')
    @patch('bot.plugins.delete.create_credential_store')
    @patch('bot.plugins.delete.DeleteService.create_for_user')
    @patch('bot.plugins.delete.extract_id_from_gdrive_url')
    @patch('bot.plugins.delete.LOGGER')
    async def test_complete_delete_flow(
        self,
        mock_logger: Mock,
        mock_extract_id: Mock,
        mock_create_service: AsyncMock,
        mock_create_store: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test complete delete flow from validation to success."""
        from bot.plugins.delete import _delete

        mock_get_lang.return_value = 'he'
        mock_store = Mock()
        mock_create_store.return_value = mock_store

        mock_service = AsyncMock()
        mock_service.delete_file = AsyncMock(return_value=True)
        mock_create_service.return_value = mock_service

        mock_extract_id.return_value = 'file123'
        mock_message.command = ['delete', 'https://drive.google.com/file/d/file123']
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        with patch('bot.plugins.delete.Messages'):
            await _delete(mock_client, mock_message)

            mock_create_service.assert_called_once_with(12345, mock_store)
            mock_service.delete_file.assert_called_once_with('file123')
            sent_message.edit.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.plugins.delete.get_user_lang')
    @patch('bot.plugins.delete.create_credential_store')
    @patch('bot.plugins.delete.DeleteService.create_for_user')
    @patch('bot.plugins.delete.LOGGER')
    async def test_complete_empty_trash_flow(
        self,
        mock_logger: Mock,
        mock_create_service: AsyncMock,
        mock_create_store: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test complete empty trash flow."""
        from bot.plugins.delete import _empty_trash

        mock_get_lang.return_value = 'en'
        mock_store = Mock()
        mock_create_store.return_value = mock_store

        mock_service = AsyncMock()
        mock_service.empty_trash = AsyncMock(return_value=True)
        mock_create_service.return_value = mock_service

        with patch('bot.plugins.delete.Messages'):
            await _empty_trash(mock_client, mock_message)

            mock_create_service.assert_called_once_with(12345, mock_store)
            mock_service.empty_trash.assert_called_once()
            mock_message.reply_text.assert_called_once()
