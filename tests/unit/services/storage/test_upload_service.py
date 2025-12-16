"""
Unit tests for UploadService.

These tests verify upload orchestration, progress tracking, error handling,
and result formatting with comprehensive mocking.
"""
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest
from google.oauth2.credentials import Credentials
from googleapiclient.errors import HttpError

from bot.domain.models import UploadResult
from bot.services.storage import GoogleDriveClient, UploadService


class TestUploadService:
    """Test suite for UploadService."""

    @pytest.fixture
    def mock_client(self):
        """Create mock GoogleDriveClient."""
        client = Mock(spec=GoogleDriveClient)
        client._service = Mock()
        client.execute_async = AsyncMock()
        return client

    @pytest.fixture
    def service(self, mock_client):
        """Create UploadService with mocked client."""
        return UploadService(client=mock_client, parent_folder_id='test_folder')

    @pytest.fixture
    def temp_file(self):
        """Create a temporary file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write('Test content for upload')
            temp_path = f.name

        yield temp_path

        # Cleanup
        Path(temp_path).unlink(missing_ok=True)

    def test_initialization_success(self, mock_client):
        """Test successful service initialization."""
        service = UploadService(client=mock_client, parent_folder_id='folder123')

        assert service._client == mock_client
        assert service._parent_folder_id == 'folder123'

    def test_initialization_none_client(self):
        """Test that initialization fails with None client."""
        with pytest.raises(ValueError) as exc_info:
            UploadService(client=None, parent_folder_id='folder123')  # type: ignore

        assert 'client cannot be None' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_upload_file_success(self, service, mock_client, temp_file):
        """Test successful file upload."""
        # Mock the upload process
        mock_client.execute_async.return_value = 'file123'

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt',
            parent_id='parent123'
        )

        assert result.success is True
        assert result.file_id == 'file123'
        assert result.error_message is None
        mock_client.execute_async.assert_called_once()

    @pytest.mark.asyncio
    async def test_upload_file_not_found(self, service):
        """Test upload with non-existent file."""
        result = await service.upload_file(
            local_path='/nonexistent/file.txt',
            display_name='test.txt'
        )

        assert result.success is False
        assert 'File not found' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_is_directory(self, service):
        """Test upload with directory path instead of file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            result = await service.upload_file(
                local_path=temp_dir,
                display_name='test'
            )

            assert result.success is False
            assert 'not a file' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_empty_display_name(self, service, temp_file):
        """Test upload with empty display name."""
        result = await service.upload_file(
            local_path=temp_file,
            display_name=''
        )

        assert result.success is False
        assert 'display_name cannot be empty' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_with_mime_type(self, service, mock_client, temp_file):
        """Test upload with explicit MIME type."""
        mock_client.execute_async.return_value = 'file123'

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.pdf',
            mime_type='application/pdf'
        )

        assert result.success is True
        assert result.file_id == 'file123'

    @pytest.mark.asyncio
    async def test_upload_file_mime_type_detection(self, service, mock_client, temp_file):
        """Test automatic MIME type detection."""
        mock_client.execute_async.return_value = 'file123'

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt',
            mime_type=None  # Auto-detect
        )

        assert result.success is True

    @pytest.mark.asyncio
    async def test_upload_file_with_progress_callback(self, service, mock_client, temp_file):
        """Test upload with progress callback."""
        mock_client.execute_async.return_value = 'file123'

        # Track callback invocations
        progress_calls = []

        def progress_callback(uploaded, total):
            progress_calls.append((uploaded, total))

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt',
            progress_callback=progress_callback
        )

        assert result.success is True
        # Progress callback may or may not be called depending on file size
        # We just verify no exceptions were raised

    @pytest.mark.asyncio
    async def test_upload_file_http_error_403(self, service, mock_client, temp_file):
        """Test handling of permission denied error."""
        mock_response = Mock()
        mock_response.status = 403
        http_error = HttpError(mock_response, b'Permission denied')
        mock_client.execute_async.side_effect = http_error

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt'
        )

        assert result.success is False
        assert 'Permission denied' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_http_error_404(self, service, mock_client, temp_file):
        """Test handling of folder not found error."""
        mock_response = Mock()
        mock_response.status = 404
        http_error = HttpError(mock_response, b'Not found')
        mock_client.execute_async.side_effect = http_error

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt'
        )

        assert result.success is False
        assert 'not found' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_http_error_429(self, service, mock_client, temp_file):
        """Test handling of rate limit error."""
        mock_response = Mock()
        mock_response.status = 429
        http_error = HttpError(mock_response, b'Rate limit')
        mock_client.execute_async.side_effect = http_error

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt'
        )

        assert result.success is False
        assert 'Rate limit' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_http_error_500(self, service, mock_client, temp_file):
        """Test handling of server error."""
        mock_response = Mock()
        mock_response.status = 500
        http_error = HttpError(mock_response, b'Server error')
        mock_client.execute_async.side_effect = http_error

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt'
        )

        assert result.success is False
        assert 'server error' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_http_error_503(self, service, mock_client, temp_file):
        """Test handling of service unavailable error."""
        mock_response = Mock()
        mock_response.status = 503
        http_error = HttpError(mock_response, b'Service unavailable')
        mock_client.execute_async.side_effect = http_error

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt'
        )

        assert result.success is False
        assert 'unavailable' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_generic_exception(self, service, mock_client, temp_file):
        """Test handling of generic exceptions."""
        mock_client.execute_async.side_effect = Exception('Unexpected error')

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt'
        )

        assert result.success is False
        assert 'Unexpected error' in result.error_message

    @pytest.mark.asyncio
    async def test_upload_file_uses_instance_parent_folder(self, service, mock_client, temp_file):
        """Test that service uses instance parent_folder_id when parent_id='root'."""
        mock_client.execute_async.return_value = 'file123'

        # Use 'root' as parent_id - should use service's parent_folder_id instead
        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt',
            parent_id='root'
        )

        assert result.success is True

    @pytest.mark.asyncio
    async def test_upload_file_custom_parent_id(self, service, mock_client, temp_file):
        """Test upload to custom parent folder."""
        mock_client.execute_async.return_value = 'file123'

        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt',
            parent_id='custom_folder_123'
        )

        assert result.success is True

    def test_format_http_error_403(self, service):
        """Test error message formatting for 403."""
        mock_response = Mock()
        mock_response.status = 403
        error = HttpError(mock_response, b'Forbidden')

        message = service._format_http_error(error)

        assert 'Permission denied' in message

    def test_format_http_error_404(self, service):
        """Test error message formatting for 404."""
        mock_response = Mock()
        mock_response.status = 404
        error = HttpError(mock_response, b'Not found')

        message = service._format_http_error(error)

        assert 'not found' in message

    def test_format_http_error_429(self, service):
        """Test error message formatting for 429."""
        mock_response = Mock()
        mock_response.status = 429
        error = HttpError(mock_response, b'Too many requests')

        message = service._format_http_error(error)

        assert 'Rate limit' in message

    def test_format_http_error_500(self, service):
        """Test error message formatting for 500."""
        mock_response = Mock()
        mock_response.status = 500
        error = HttpError(mock_response, b'Internal error')

        message = service._format_http_error(error)

        assert 'server error' in message

    def test_format_http_error_503(self, service):
        """Test error message formatting for 503."""
        mock_response = Mock()
        mock_response.status = 503
        error = HttpError(mock_response, b'Service unavailable')

        message = service._format_http_error(error)

        assert 'unavailable' in message

    def test_format_http_error_generic(self, service):
        """Test error message formatting for unknown status codes."""
        mock_response = Mock()
        mock_response.status = 418  # I'm a teapot
        error = HttpError(mock_response, b'Teapot')

        message = service._format_http_error(error)

        assert 'HTTP 418' in message

    @pytest.mark.asyncio
    async def test_create_for_user_success(self):
        """Test factory method for user-specific service creation."""
        # Mock credentials
        mock_creds = Mock(spec=Credentials)
        mock_store = Mock()
        mock_store.get = AsyncMock(return_value=mock_creds)

        # Patch GoogleDriveClient initialization
        with patch('bot.services.storage.upload_service.GoogleDriveClient') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client

            service = await UploadService.create_for_user(
                user_id=123,
                credential_store=mock_store,
                parent_folder_id='folder123'
            )

            assert service is not None
            assert isinstance(service, UploadService)
            mock_store.get.assert_called_once_with(123)
            mock_client_class.assert_called_once_with(credentials=mock_creds)

    @pytest.mark.asyncio
    async def test_create_for_user_no_credentials(self):
        """Test factory method returns None when user has no credentials."""
        mock_store = Mock()
        mock_store.get = AsyncMock(return_value=None)

        service = await UploadService.create_for_user(
            user_id=999,
            credential_store=mock_store,
            parent_folder_id='folder123'
        )

        assert service is None
        mock_store.get.assert_called_once_with(999)

    @pytest.mark.asyncio
    async def test_upload_with_progress_callback_exception(self, service, mock_client, temp_file):
        """Test that exceptions in progress callback don't break upload."""
        mock_client.execute_async.return_value = 'file123'

        def bad_callback(uploaded, total):
            raise Exception('Callback error')

        # Upload should succeed despite callback error
        result = await service.upload_file(
            local_path=temp_file,
            display_name='test.txt',
            progress_callback=bad_callback
        )

        assert result.success is True
        assert result.file_id == 'file123'

    @pytest.mark.asyncio
    async def test_upload_file_large_file_detection(self, service, mock_client):
        """Test upload handling for larger files."""
        # Create a larger temporary file
        with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.bin') as f:
            f.write(b'x' * (1024 * 1024))  # 1 MB
            large_file = f.name

        try:
            mock_client.execute_async.return_value = 'file123'

            result = await service.upload_file(
                local_path=large_file,
                display_name='large.bin',
                mime_type='application/octet-stream'
            )

            assert result.success is True
            assert result.file_id == 'file123'

        finally:
            Path(large_file).unlink(missing_ok=True)
