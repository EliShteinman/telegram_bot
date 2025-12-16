"""
Unit tests for CloneService.

These tests verify file and folder cloning operations including recursive
folder cloning with comprehensive mocking of GoogleDriveClient.
"""
from unittest.mock import AsyncMock, Mock

import pytest
from googleapiclient.errors import HttpError

from bot.domain.models import DriveFile
from bot.services.storage import CloneService, GoogleDriveClient


class TestCloneService:
    """Test suite for CloneService."""

    @pytest.fixture
    def mock_client(self):
        """Create mock GoogleDriveClient."""
        client = Mock(spec=GoogleDriveClient)
        client.copy_file = AsyncMock()
        client.get_file_metadata = AsyncMock()
        client.create_file = AsyncMock()
        client.list_files = AsyncMock()
        return client

    @pytest.fixture
    def service(self, mock_client):
        """Create CloneService with mocked client."""
        return CloneService(client=mock_client)

    def test_initialization_success(self, mock_client):
        """Test successful service initialization."""
        service = CloneService(client=mock_client)

        assert service._client == mock_client

    def test_initialization_none_client(self):
        """Test that initialization fails with None client."""
        with pytest.raises(ValueError) as exc_info:
            CloneService(client=None)  # type: ignore

        assert 'client cannot be None' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_clone_file_success(self, service, mock_client):
        """Test successful file cloning."""
        # Mock the copy_file response
        mock_client.copy_file.return_value = {
            'id': 'cloned123',
            'name': 'Document Copy.txt',
            'mimeType': 'text/plain',
            'size': '1024',
        }

        result = await service.clone_file(
            file_id='original123',
            dest_parent_id='folder456'
        )

        assert isinstance(result, DriveFile)
        assert result.id == 'cloned123'
        assert result.name == 'Document Copy.txt'
        assert result.mime_type == 'text/plain'
        assert result.size == 1024
        mock_client.copy_file.assert_called_once_with(
            file_id='original123',
            dest_parent_id='folder456',
            new_name=None
        )

    @pytest.mark.asyncio
    async def test_clone_file_with_new_name(self, service, mock_client):
        """Test file cloning with custom name."""
        mock_client.copy_file.return_value = {
            'id': 'cloned123',
            'name': 'Custom Name.txt',
            'mimeType': 'text/plain',
            'size': '2048',
        }

        result = await service.clone_file(
            file_id='original123',
            dest_parent_id='folder456',
            new_name='Custom Name.txt'
        )

        assert result.name == 'Custom Name.txt'
        mock_client.copy_file.assert_called_once_with(
            file_id='original123',
            dest_parent_id='folder456',
            new_name='Custom Name.txt'
        )

    @pytest.mark.asyncio
    async def test_clone_file_empty_file_id(self, service):
        """Test that clone_file rejects empty file_id."""
        with pytest.raises(ValueError) as exc_info:
            await service.clone_file(
                file_id='',
                dest_parent_id='folder456'
            )

        assert 'file_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_clone_file_empty_dest_parent_id(self, service):
        """Test that clone_file rejects empty dest_parent_id."""
        with pytest.raises(ValueError) as exc_info:
            await service.clone_file(
                file_id='file123',
                dest_parent_id=''
            )

        assert 'dest_parent_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_clone_file_http_error(self, service, mock_client):
        """Test handling of HTTP errors during file cloning."""
        mock_response = Mock()
        mock_response.status = 403
        http_error = HttpError(mock_response, b'Permission denied')
        mock_client.copy_file.side_effect = http_error

        with pytest.raises(HttpError):
            await service.clone_file(
                file_id='file123',
                dest_parent_id='folder456'
            )

    @pytest.mark.asyncio
    async def test_clone_file_without_size(self, service, mock_client):
        """Test cloning file that doesn't have size (like Google Docs)."""
        mock_client.copy_file.return_value = {
            'id': 'cloned123',
            'name': 'Google Doc',
            'mimeType': 'application/vnd.google-apps.document',
            # No 'size' field
        }

        result = await service.clone_file(
            file_id='doc123',
            dest_parent_id='folder456'
        )

        assert result.size is None

    @pytest.mark.asyncio
    async def test_clone_folder_success(self, service, mock_client):
        """Test successful folder cloning (depth 1)."""
        # Mock get_file_metadata for source folder
        mock_client.get_file_metadata.return_value = {
            'id': 'folder123',
            'name': 'My Folder',
            'mimeType': 'application/vnd.google-apps.folder'
        }

        # Mock create_file for new folder
        mock_client.create_file.return_value = {
            'id': 'newfolder456',
            'name': 'My Folder',
        }

        # Mock list_files - empty folder
        mock_client.list_files.return_value = []

        result = await service.clone_folder(
            folder_id='folder123',
            dest_parent_id='root'
        )

        assert isinstance(result, DriveFile)
        assert result.id == 'newfolder456'
        assert result.name == 'My Folder'
        assert result.is_folder
        mock_client.get_file_metadata.assert_called_once()
        mock_client.create_file.assert_called_once()
        mock_client.list_files.assert_called_once()

    @pytest.mark.asyncio
    async def test_clone_folder_with_files(self, service, mock_client):
        """Test cloning folder containing files (depth 1)."""
        # Mock get_file_metadata for source folder
        mock_client.get_file_metadata.return_value = {
            'id': 'folder123',
            'name': 'My Folder',
            'mimeType': 'application/vnd.google-apps.folder'
        }

        # Mock create_file for new folder
        mock_client.create_file.return_value = {
            'id': 'newfolder456',
            'name': 'My Folder',
        }

        # Mock list_files - folder with 2 files
        mock_client.list_files.return_value = [
            {'id': 'file1', 'name': 'doc1.txt', 'mimeType': 'text/plain', 'size': '100'},
            {'id': 'file2', 'name': 'doc2.txt', 'mimeType': 'text/plain', 'size': '200'},
        ]

        # Mock copy_file for each file
        mock_client.copy_file.side_effect = [
            {'id': 'cloned1', 'name': 'doc1.txt', 'mimeType': 'text/plain', 'size': '100'},
            {'id': 'cloned2', 'name': 'doc2.txt', 'mimeType': 'text/plain', 'size': '200'},
        ]

        result = await service.clone_folder(
            folder_id='folder123',
            dest_parent_id='root'
        )

        assert result.id == 'newfolder456'
        assert mock_client.copy_file.call_count == 2

    @pytest.mark.asyncio
    async def test_clone_folder_recursive(self, service, mock_client):
        """Test recursive folder cloning (depth 2)."""
        # First call - get source folder metadata
        # Second call - get subfolder metadata during recursion
        mock_client.get_file_metadata.side_effect = [
            {
                'id': 'folder123',
                'name': 'Parent Folder',
                'mimeType': 'application/vnd.google-apps.folder'
            },
            {
                'id': 'subfolder789',
                'name': 'Child Folder',
                'mimeType': 'application/vnd.google-apps.folder'
            },
        ]

        # First call - create parent folder
        # Second call - create child folder during recursion
        mock_client.create_file.side_effect = [
            {
                'id': 'newparent456',
                'name': 'Parent Folder',
            },
            {
                'id': 'newchild999',
                'name': 'Child Folder',
            },
        ]

        # First call - list parent folder (contains 1 subfolder)
        # Second call - list subfolder (empty)
        mock_client.list_files.side_effect = [
            [
                {
                    'id': 'subfolder789',
                    'name': 'Child Folder',
                    'mimeType': 'application/vnd.google-apps.folder'
                },
            ],
            [],  # Subfolder is empty
        ]

        result = await service.clone_folder(
            folder_id='folder123',
            dest_parent_id='root'
        )

        assert result.id == 'newparent456'
        assert result.name == 'Parent Folder'
        # Should have called get_file_metadata twice (parent + child)
        assert mock_client.get_file_metadata.call_count == 2
        # Should have called create_file twice (parent + child)
        assert mock_client.create_file.call_count == 2
        # Should have called list_files twice (parent + child)
        assert mock_client.list_files.call_count == 2

    @pytest.mark.asyncio
    async def test_clone_folder_with_new_name(self, service, mock_client):
        """Test folder cloning with custom name."""
        mock_client.get_file_metadata.return_value = {
            'id': 'folder123',
            'name': 'Original Name',
            'mimeType': 'application/vnd.google-apps.folder'
        }

        mock_client.create_file.return_value = {
            'id': 'newfolder456',
            'name': 'Custom Name',
        }

        mock_client.list_files.return_value = []

        result = await service.clone_folder(
            folder_id='folder123',
            dest_parent_id='root',
            new_name='Custom Name'
        )

        assert result.name == 'Custom Name'
        # Verify create_file was called with custom name
        create_call = mock_client.create_file.call_args
        assert create_call[1]['name'] == 'Custom Name'

    @pytest.mark.asyncio
    async def test_clone_folder_not_a_folder(self, service, mock_client):
        """Test that clone_folder rejects non-folder files."""
        mock_client.get_file_metadata.return_value = {
            'id': 'file123',
            'name': 'document.txt',
            'mimeType': 'text/plain'  # Not a folder
        }

        with pytest.raises(ValueError) as exc_info:
            await service.clone_folder(
                folder_id='file123',
                dest_parent_id='root'
            )

        assert 'is not a folder' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_clone_folder_empty_folder_id(self, service):
        """Test that clone_folder rejects empty folder_id."""
        with pytest.raises(ValueError) as exc_info:
            await service.clone_folder(
                folder_id='',
                dest_parent_id='root'
            )

        assert 'folder_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_clone_folder_empty_dest_parent_id(self, service):
        """Test that clone_folder rejects empty dest_parent_id."""
        with pytest.raises(ValueError) as exc_info:
            await service.clone_folder(
                folder_id='folder123',
                dest_parent_id=''
            )

        assert 'dest_parent_id cannot be empty' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_clone_folder_http_error(self, service, mock_client):
        """Test handling of HTTP errors during folder cloning."""
        mock_response = Mock()
        mock_response.status = 404
        http_error = HttpError(mock_response, b'Not found')
        mock_client.get_file_metadata.side_effect = http_error

        with pytest.raises(HttpError):
            await service.clone_folder(
                folder_id='folder123',
                dest_parent_id='root'
            )

    @pytest.mark.asyncio
    async def test_clone_folder_mixed_content(self, service, mock_client):
        """Test cloning folder with both files and subfolders."""
        # Mock get_file_metadata
        mock_client.get_file_metadata.side_effect = [
            {
                'id': 'folder123',
                'name': 'Mixed Folder',
                'mimeType': 'application/vnd.google-apps.folder'
            },
            {
                'id': 'subfolder789',
                'name': 'Sub Folder',
                'mimeType': 'application/vnd.google-apps.folder'
            },
        ]

        # Mock create_file
        mock_client.create_file.side_effect = [
            {
                'id': 'newmain456',
                'name': 'Mixed Folder',
            },
            {
                'id': 'newsub999',
                'name': 'Sub Folder',
            },
        ]

        # Mock list_files - main folder has 1 file and 1 subfolder
        # Second call - subfolder is empty
        mock_client.list_files.side_effect = [
            [
                {'id': 'file1', 'name': 'doc.txt', 'mimeType': 'text/plain', 'size': '100'},
                {
                    'id': 'subfolder789',
                    'name': 'Sub Folder',
                    'mimeType': 'application/vnd.google-apps.folder'
                },
            ],
            [],  # Subfolder is empty
        ]

        # Mock copy_file for the file
        mock_client.copy_file.return_value = {
            'id': 'cloned1',
            'name': 'doc.txt',
            'mimeType': 'text/plain',
            'size': '100'
        }

        result = await service.clone_folder(
            folder_id='folder123',
            dest_parent_id='root'
        )

        assert result.id == 'newmain456'
        # Should have copied 1 file
        assert mock_client.copy_file.call_count == 1
        # Should have created 2 folders (main + sub)
        assert mock_client.create_file.call_count == 2
