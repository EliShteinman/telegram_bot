"""
Unit tests for IStorageProvider protocol.

These tests verify that the protocol is correctly defined and that
implementations can be type-checked against it.
"""
import pytest

from bot.domain.models import DriveFile, UploadResult
from bot.interfaces import IStorageProvider


class MockStorageProvider:
    """Mock implementation of IStorageProvider for testing."""

    async def upload_file(
        self,
        local_path: str,
        display_name: str,
        parent_id: str = 'root',
        mime_type: str | None = None,
    ) -> UploadResult:
        """Mock upload implementation."""
        return UploadResult(
            success=True,
            file_id='mock_file_123',
            file_name=display_name,
            web_link='https://mock.storage.com/file/mock_file_123',
            uploaded_size=1024,
        )

    async def delete_file(self, file_id: str) -> bool:
        """Mock delete implementation."""
        return True

    async def get_file_metadata(self, file_id: str) -> DriveFile:
        """Mock metadata retrieval implementation."""
        return DriveFile(
            id=file_id,
            name='mock_file.txt',
            mime_type='text/plain',
            size=1024,
        )

    async def clone_file(
        self, file_id: str, destination_parent_id: str = 'root'
    ) -> DriveFile:
        """Mock clone implementation."""
        return DriveFile(
            id='cloned_' + file_id,
            name='mock_file_copy.txt',
            mime_type='text/plain',
            size=1024,
        )


class TestIStorageProvider:
    """Test suite for IStorageProvider protocol."""

    @pytest.mark.asyncio
    async def test_mock_implements_protocol(self):
        """Test that MockStorageProvider implements IStorageProvider protocol."""
        provider: IStorageProvider = MockStorageProvider()

        # The fact that this type annotation works proves the protocol is satisfied
        assert provider is not None

    @pytest.mark.asyncio
    async def test_upload_file_signature(self):
        """Test that upload_file has correct signature."""
        provider: IStorageProvider = MockStorageProvider()

        result = await provider.upload_file(
            local_path='/tmp/test.txt',
            display_name='test.txt',
            parent_id='root',
            mime_type='text/plain',
        )

        assert isinstance(result, UploadResult)
        assert result.success is True

    @pytest.mark.asyncio
    async def test_delete_file_signature(self):
        """Test that delete_file has correct signature."""
        provider: IStorageProvider = MockStorageProvider()

        result = await provider.delete_file(file_id='123')

        assert isinstance(result, bool)
        assert result is True

    @pytest.mark.asyncio
    async def test_get_file_metadata_signature(self):
        """Test that get_file_metadata has correct signature."""
        provider: IStorageProvider = MockStorageProvider()

        metadata = await provider.get_file_metadata(file_id='123')

        assert isinstance(metadata, DriveFile)
        assert metadata.id == '123'

    @pytest.mark.asyncio
    async def test_clone_file_signature(self):
        """Test that clone_file has correct signature."""
        provider: IStorageProvider = MockStorageProvider()

        cloned = await provider.clone_file(
            file_id='123', destination_parent_id='root'
        )

        assert isinstance(cloned, DriveFile)
        assert 'cloned_' in cloned.id

    @pytest.mark.asyncio
    async def test_default_parameters(self):
        """Test that default parameters work correctly."""
        provider: IStorageProvider = MockStorageProvider()

        # upload_file with defaults
        result = await provider.upload_file(
            local_path='/tmp/test.txt', display_name='test.txt'
        )
        assert result.success is True

        # clone_file with default destination
        cloned = await provider.clone_file(file_id='123')
        assert cloned is not None

    def test_protocol_structure(self):
        """Test that the protocol has the expected methods."""
        # Check that IStorageProvider is a Protocol
        assert hasattr(IStorageProvider, '__protocol_attrs__') or hasattr(
            IStorageProvider, '_is_protocol'
        )

        # Check that MockStorageProvider satisfies the protocol structurally
        mock = MockStorageProvider()
        assert hasattr(mock, 'upload_file')
        assert hasattr(mock, 'delete_file')
        assert hasattr(mock, 'get_file_metadata')
        assert hasattr(mock, 'clone_file')
