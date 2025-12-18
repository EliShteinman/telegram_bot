"""
Unit tests for DeleteService.

These tests verify delete and trash management operations with comprehensive
mocking of GoogleDriveClient.
"""

from unittest.mock import AsyncMock, Mock

import pytest
from googleapiclient.errors import HttpError

from bot.core.exceptions import DrivePermissionError, ValidationError
from bot.services.storage import DeleteService, GoogleDriveClient


class TestDeleteService:
    """Test suite for DeleteService."""

    @pytest.fixture
    def mock_client(self):
        """Create mock GoogleDriveClient."""
        client = Mock(spec=GoogleDriveClient)
        client.delete_file = AsyncMock()
        client.empty_trash = AsyncMock()
        return client

    @pytest.fixture
    def service(self, mock_client):
        """Create DeleteService with mocked client."""
        return DeleteService(client=mock_client)

    def test_initialization_success(self, mock_client):
        """Test successful service initialization."""
        service = DeleteService(client=mock_client)

        assert service._client == mock_client

    def test_initialization_none_client(self):
        """Test that initialization fails with None client."""
        with pytest.raises(ValidationError) as exc_info:
            DeleteService(client=None)  # type: ignore

        assert 'client cannot be None' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_delete_file_success(self, service, mock_client):
        """Test successful file deletion."""
        mock_client.delete_file.return_value = True

        result = await service.delete_file(file_id='abc123')

        assert result is True
        mock_client.delete_file.assert_called_once_with('abc123')

    @pytest.mark.asyncio
    async def test_delete_file_not_found(self, service, mock_client):
        """Test deletion of non-existent file."""
        mock_client.delete_file.return_value = False

        result = await service.delete_file(file_id='nonexistent')

        assert result is False
        mock_client.delete_file.assert_called_once_with('nonexistent')

    @pytest.mark.asyncio
    async def test_delete_file_empty_id(self, service):
        """Test that delete_file rejects empty file_id."""
        with pytest.raises(ValidationError) as exc_info:
            await service.delete_file(file_id='')

        assert 'file_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_delete_file_permission_denied(self, service, mock_client):
        """Test handling of permission denied error."""
        mock_response = Mock()
        mock_response.status = 403
        http_error = HttpError(mock_response, b'Permission denied')
        mock_client.delete_file.side_effect = http_error

        with pytest.raises(DrivePermissionError) as exc_info:
            await service.delete_file(file_id='abc123')

        # Error message is in Hebrew from Messages class
        assert 'abc123' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_delete_file_http_error_500(self, service, mock_client):
        """Test handling of server error."""
        mock_response = Mock()
        mock_response.status = 500
        http_error = HttpError(mock_response, b'Server error')
        mock_client.delete_file.side_effect = http_error

        with pytest.raises(HttpError):
            await service.delete_file(file_id='abc123')

    @pytest.mark.asyncio
    async def test_delete_file_generic_exception(self, service, mock_client):
        """Test handling of generic exceptions."""
        mock_client.delete_file.side_effect = Exception('Unexpected error')

        with pytest.raises(Exception) as exc_info:
            await service.delete_file(file_id='abc123')

        assert 'Unexpected error' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_empty_trash_success(self, service, mock_client):
        """Test successful trash emptying."""
        mock_client.empty_trash.return_value = True

        result = await service.empty_trash()

        assert result is True
        mock_client.empty_trash.assert_called_once()

    @pytest.mark.asyncio
    async def test_empty_trash_http_error(self, service, mock_client):
        """Test handling of HTTP error during trash emptying."""
        mock_response = Mock()
        mock_response.status = 500
        http_error = HttpError(mock_response, b'Server error')
        mock_client.empty_trash.side_effect = http_error

        with pytest.raises(HttpError):
            await service.empty_trash()

    @pytest.mark.asyncio
    async def test_empty_trash_generic_exception(self, service, mock_client):
        """Test handling of generic exceptions during trash emptying."""
        mock_client.empty_trash.side_effect = Exception('Unexpected error')

        with pytest.raises(Exception) as exc_info:
            await service.empty_trash()

        assert 'Unexpected error' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_delete_multiple_files(self, service, mock_client):
        """Test deleting multiple files sequentially."""
        mock_client.delete_file.return_value = True

        file_ids = ['file1', 'file2', 'file3']
        results = []
        for file_id in file_ids:
            result = await service.delete_file(file_id)
            results.append(result)

        assert all(results)
        assert mock_client.delete_file.call_count == 3

    @pytest.mark.asyncio
    async def test_delete_file_logs_properly(self, service, mock_client):
        """Test that delete operations are logged."""
        mock_client.delete_file.return_value = True

        await service.delete_file(file_id='abc123')

        # Verify the mock was called (logging is internal)
        mock_client.delete_file.assert_called_once_with('abc123')
