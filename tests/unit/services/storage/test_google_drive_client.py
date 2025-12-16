"""
Unit tests for GoogleDriveClient.

These tests verify the low-level Google Drive API wrapper with comprehensive
mocking of googleapiclient components.
"""
from unittest.mock import AsyncMock, Mock, patch

import pytest
from google.oauth2.credentials import Credentials
from googleapiclient.errors import HttpError

from bot.services.storage import GoogleDriveClient


class TestGoogleDriveClient:
    """Test suite for GoogleDriveClient."""

    @pytest.fixture
    def mock_credentials(self):
        """Create mock OAuth credentials."""
        creds = Mock(spec=Credentials)
        creds.token = 'access_token_123'
        creds.refresh_token = 'refresh_token_123'
        creds.expired = False
        return creds

    @pytest.fixture
    def mock_service(self):
        """Create mock Drive API service."""
        service = Mock()
        service.files = Mock(return_value=Mock())
        return service

    @pytest.fixture
    @patch('bot.services.storage.google_drive_client.build')
    def client(self, mock_build, mock_service, mock_credentials):
        """Create GoogleDriveClient with mocked service."""
        mock_build.return_value = mock_service
        return GoogleDriveClient(credentials=mock_credentials)

    def test_initialization_success(self, mock_credentials):
        """Test successful client initialization."""
        with patch('bot.services.storage.google_drive_client.build') as mock_build:
            mock_build.return_value = Mock()

            client = GoogleDriveClient(credentials=mock_credentials)

            assert client is not None
            mock_build.assert_called_once_with(
                'drive', 'v3', credentials=mock_credentials, cache_discovery=False
            )

    def test_initialization_none_credentials(self):
        """Test that initialization fails with None credentials."""
        with pytest.raises(ValueError) as exc_info:
            GoogleDriveClient(credentials=None)  # type: ignore

        assert 'credentials cannot be None' in str(exc_info.value)

    def test_initialization_build_failure(self, mock_credentials):
        """Test handling of service build failures."""
        with patch('bot.services.storage.google_drive_client.build') as mock_build:
            mock_build.side_effect = Exception('Service unavailable')

            with pytest.raises(Exception):
                GoogleDriveClient(credentials=mock_credentials)

    @pytest.mark.asyncio
    async def test_execute_async(self, client):
        """Test async execution wrapper."""
        # Create a sync function to execute
        def sync_func():
            return 'result'

        result = await client.execute_async(sync_func)

        assert result == 'result'

    @pytest.mark.asyncio
    async def test_create_file_success(self, client, mock_service):
        """Test successful file creation."""
        # Setup mock
        mock_create = Mock()
        mock_create.execute = Mock(return_value={'id': 'file123', 'name': 'test.txt'})
        mock_service.files().create = Mock(return_value=mock_create)
        client._service = mock_service

        # Execute
        result = await client.create_file(
            name='test.txt',
            mime_type='text/plain',
            parent_id='parent123'
        )

        # Verify
        assert result['id'] == 'file123'
        assert result['name'] == 'test.txt'
        mock_service.files().create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_file_with_media(self, client, mock_service):
        """Test file creation with media content."""
        mock_media = Mock()
        mock_create = Mock()
        mock_create.execute = Mock(return_value={'id': 'file123', 'name': 'upload.pdf'})
        mock_service.files().create = Mock(return_value=mock_create)
        client._service = mock_service

        result = await client.create_file(
            name='upload.pdf',
            mime_type='application/pdf',
            parent_id='root',
            media_body=mock_media
        )

        assert result['id'] == 'file123'

    @pytest.mark.asyncio
    async def test_create_file_empty_name(self, client):
        """Test that create_file rejects empty name."""
        with pytest.raises(ValueError) as exc_info:
            await client.create_file(name='', mime_type='text/plain')

        assert 'name cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_create_file_empty_mime_type(self, client):
        """Test that create_file rejects empty mime_type."""
        with pytest.raises(ValueError) as exc_info:
            await client.create_file(name='test.txt', mime_type='')

        assert 'mime_type cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_create_file_http_error(self, client, mock_service):
        """Test handling of HTTP errors during file creation."""
        # Setup mock to raise HttpError
        mock_response = Mock()
        mock_response.status = 403
        http_error = HttpError(mock_response, b'Permission denied')

        mock_create = Mock()
        mock_create.execute = Mock(side_effect=http_error)
        mock_service.files().create = Mock(return_value=mock_create)
        client._service = mock_service

        with pytest.raises(HttpError):
            await client.create_file(name='test.txt', mime_type='text/plain')

    @pytest.mark.asyncio
    async def test_update_file_success(self, client, mock_service):
        """Test successful file update."""
        mock_update = Mock()
        mock_update.execute = Mock(return_value={'id': 'file123', 'name': 'updated.txt'})
        mock_service.files().update = Mock(return_value=mock_update)
        client._service = mock_service

        result = await client.update_file(file_id='file123', name='updated.txt')

        assert result['id'] == 'file123'
        assert result['name'] == 'updated.txt'
        mock_service.files().update.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_file_empty_id(self, client):
        """Test that update_file rejects empty file_id."""
        with pytest.raises(ValueError) as exc_info:
            await client.update_file(file_id='', name='test.txt')

        assert 'file_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_update_file_http_error(self, client, mock_service):
        """Test handling of HTTP errors during file update."""
        mock_response = Mock()
        mock_response.status = 404
        http_error = HttpError(mock_response, b'Not found')

        mock_update = Mock()
        mock_update.execute = Mock(side_effect=http_error)
        mock_service.files().update = Mock(return_value=mock_update)
        client._service = mock_service

        with pytest.raises(HttpError):
            await client.update_file(file_id='file123', name='updated.txt')

    @pytest.mark.asyncio
    async def test_get_file_metadata_success(self, client, mock_service):
        """Test successful metadata retrieval."""
        mock_get = Mock()
        mock_get.execute = Mock(return_value={
            'id': 'file123',
            'name': 'test.txt',
            'mimeType': 'text/plain',
            'size': '1024'
        })
        mock_service.files().get = Mock(return_value=mock_get)
        client._service = mock_service

        result = await client.get_file_metadata(file_id='file123')

        assert result['id'] == 'file123'
        assert result['name'] == 'test.txt'
        mock_service.files().get.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_file_metadata_empty_id(self, client):
        """Test that get_file_metadata rejects empty file_id."""
        with pytest.raises(ValueError) as exc_info:
            await client.get_file_metadata(file_id='')

        assert 'file_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_file_metadata_not_found(self, client, mock_service):
        """Test handling of file not found errors."""
        mock_response = Mock()
        mock_response.status = 404
        http_error = HttpError(mock_response, b'Not found')

        mock_get = Mock()
        mock_get.execute = Mock(side_effect=http_error)
        mock_service.files().get = Mock(return_value=mock_get)
        client._service = mock_service

        with pytest.raises(HttpError):
            await client.get_file_metadata(file_id='nonexistent')

    @pytest.mark.asyncio
    async def test_list_files_success(self, client, mock_service):
        """Test successful file listing."""
        mock_list = Mock()
        mock_list.execute = Mock(return_value={
            'files': [
                {'id': 'file1', 'name': 'test1.txt'},
                {'id': 'file2', 'name': 'test2.txt'}
            ],
            'nextPageToken': None
        })
        mock_service.files().list = Mock(return_value=mock_list)
        client._service = mock_service

        result = await client.list_files(folder_id='folder123')

        assert len(result) == 2
        assert result[0]['id'] == 'file1'
        assert result[1]['id'] == 'file2'
        mock_service.files().list.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_files_pagination(self, client, mock_service):
        """Test file listing with pagination."""
        # First page
        mock_list_page1 = Mock()
        mock_list_page1.execute = Mock(return_value={
            'files': [{'id': 'file1', 'name': 'test1.txt'}],
            'nextPageToken': 'token123'
        })

        # Second page
        mock_list_page2 = Mock()
        mock_list_page2.execute = Mock(return_value={
            'files': [{'id': 'file2', 'name': 'test2.txt'}],
            'nextPageToken': None
        })

        mock_service.files().list = Mock(side_effect=[mock_list_page1, mock_list_page2])
        client._service = mock_service

        result = await client.list_files(folder_id='folder123')

        assert len(result) == 2
        assert result[0]['id'] == 'file1'
        assert result[1]['id'] == 'file2'
        assert mock_service.files().list.call_count == 2

    @pytest.mark.asyncio
    async def test_list_files_empty_folder_id(self, client):
        """Test that list_files rejects empty folder_id."""
        with pytest.raises(ValueError) as exc_info:
            await client.list_files(folder_id='')

        assert 'folder_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_list_files_with_query(self, client, mock_service):
        """Test file listing with custom query."""
        mock_list = Mock()
        mock_list.execute = Mock(return_value={
            'files': [{'id': 'file1', 'name': 'test.pdf'}],
            'nextPageToken': None
        })
        mock_service.files().list = Mock(return_value=mock_list)
        client._service = mock_service

        result = await client.list_files(
            folder_id='folder123',
            query="mimeType='application/pdf'"
        )

        assert len(result) == 1
        assert result[0]['id'] == 'file1'

    @pytest.mark.asyncio
    async def test_list_files_http_error(self, client, mock_service):
        """Test handling of HTTP errors during file listing."""
        mock_response = Mock()
        mock_response.status = 403
        http_error = HttpError(mock_response, b'Permission denied')

        mock_list = Mock()
        mock_list.execute = Mock(side_effect=http_error)
        mock_service.files().list = Mock(return_value=mock_list)
        client._service = mock_service

        with pytest.raises(HttpError):
            await client.list_files(folder_id='folder123')

    @pytest.mark.asyncio
    async def test_create_file_with_description(self, client, mock_service):
        """Test file creation with description."""
        mock_create = Mock()
        mock_create.execute = Mock(return_value={'id': 'file123', 'name': 'test.txt'})
        mock_service.files().create = Mock(return_value=mock_create)
        client._service = mock_service

        result = await client.create_file(
            name='test.txt',
            mime_type='text/plain',
            description='Test file description'
        )

        assert result['id'] == 'file123'

    @pytest.mark.asyncio
    async def test_update_file_with_media(self, client, mock_service):
        """Test file update with new content."""
        mock_media = Mock()
        mock_update = Mock()
        mock_update.execute = Mock(return_value={'id': 'file123', 'name': 'updated.txt'})
        mock_service.files().update = Mock(return_value=mock_update)
        client._service = mock_service

        result = await client.update_file(
            file_id='file123',
            media_body=mock_media
        )

        assert result['id'] == 'file123'

    @pytest.mark.asyncio
    async def test_copy_file_success(self, client, mock_service):
        """Test successful file copy."""
        mock_copy = Mock()
        mock_copy.execute = Mock(return_value={'id': 'copied123', 'name': 'Copy of file.txt'})
        mock_service.files().copy = Mock(return_value=mock_copy)
        client._service = mock_service

        result = await client.copy_file(
            file_id='file123',
            dest_parent_id='folder456'
        )

        assert result['id'] == 'copied123'
        assert result['name'] == 'Copy of file.txt'
        mock_service.files().copy.assert_called_once()

    @pytest.mark.asyncio
    async def test_copy_file_with_new_name(self, client, mock_service):
        """Test file copy with custom name."""
        mock_copy = Mock()
        mock_copy.execute = Mock(return_value={'id': 'copied123', 'name': 'Custom Name.txt'})
        mock_service.files().copy = Mock(return_value=mock_copy)
        client._service = mock_service

        result = await client.copy_file(
            file_id='file123',
            dest_parent_id='folder456',
            new_name='Custom Name.txt'
        )

        assert result['name'] == 'Custom Name.txt'

    @pytest.mark.asyncio
    async def test_copy_file_empty_file_id(self, client):
        """Test that copy_file rejects empty file_id."""
        with pytest.raises(ValueError) as exc_info:
            await client.copy_file(file_id='', dest_parent_id='folder456')

        assert 'file_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_copy_file_empty_dest_parent_id(self, client):
        """Test that copy_file rejects empty dest_parent_id."""
        with pytest.raises(ValueError) as exc_info:
            await client.copy_file(file_id='file123', dest_parent_id='')

        assert 'dest_parent_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_copy_file_http_error(self, client, mock_service):
        """Test handling of HTTP errors during file copy."""
        mock_response = Mock()
        mock_response.status = 403
        http_error = HttpError(mock_response, b'Permission denied')

        mock_copy = Mock()
        mock_copy.execute = Mock(side_effect=http_error)
        mock_service.files().copy = Mock(return_value=mock_copy)
        client._service = mock_service

        with pytest.raises(HttpError):
            await client.copy_file(file_id='file123', dest_parent_id='folder456')

    @pytest.mark.asyncio
    async def test_delete_file_success(self, client, mock_service):
        """Test successful file deletion."""
        mock_delete = Mock()
        mock_delete.execute = Mock(return_value=None)
        mock_service.files().delete = Mock(return_value=mock_delete)
        client._service = mock_service

        result = await client.delete_file(file_id='file123')

        assert result is True
        mock_service.files().delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_file_not_found(self, client, mock_service):
        """Test deletion of non-existent file."""
        mock_response = Mock()
        mock_response.status = 404
        http_error = HttpError(mock_response, b'Not found')

        mock_delete = Mock()
        mock_delete.execute = Mock(side_effect=http_error)
        mock_service.files().delete = Mock(return_value=mock_delete)
        client._service = mock_service

        result = await client.delete_file(file_id='nonexistent')

        assert result is False

    @pytest.mark.asyncio
    async def test_delete_file_empty_id(self, client):
        """Test that delete_file rejects empty file_id."""
        with pytest.raises(ValueError) as exc_info:
            await client.delete_file(file_id='')

        assert 'file_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_delete_file_http_error_non_404(self, client, mock_service):
        """Test handling of non-404 HTTP errors during deletion."""
        mock_response = Mock()
        mock_response.status = 403
        http_error = HttpError(mock_response, b'Permission denied')

        mock_delete = Mock()
        mock_delete.execute = Mock(side_effect=http_error)
        mock_service.files().delete = Mock(return_value=mock_delete)
        client._service = mock_service

        with pytest.raises(HttpError):
            await client.delete_file(file_id='file123')

    @pytest.mark.asyncio
    async def test_empty_trash_success(self, client, mock_service):
        """Test successful trash emptying."""
        mock_empty = Mock()
        mock_empty.execute = Mock(return_value=None)
        mock_service.files().emptyTrash = Mock(return_value=mock_empty)
        client._service = mock_service

        result = await client.empty_trash()

        assert result is True
        mock_service.files().emptyTrash.assert_called_once()

    @pytest.mark.asyncio
    async def test_empty_trash_http_error(self, client, mock_service):
        """Test handling of HTTP errors during trash emptying."""
        mock_response = Mock()
        mock_response.status = 500
        http_error = HttpError(mock_response, b'Server error')

        mock_empty = Mock()
        mock_empty.execute = Mock(side_effect=http_error)
        mock_service.files().emptyTrash = Mock(return_value=mock_empty)
        client._service = mock_service

        with pytest.raises(HttpError):
            await client.empty_trash()
