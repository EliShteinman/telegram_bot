"""
Unit tests for CredentialStore.

These tests verify credential persistence operations with comprehensive
mocking of the database layer.
"""

from unittest.mock import Mock

import pytest
from google.oauth2.credentials import Credentials

from bot.core.exceptions import ValidationError
from bot.repositories.credential_repository import CredentialRepository
from bot.services.auth import CredentialStore


class TestCredentialStore:
    """Test suite for CredentialStore."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock CredentialRepository."""
        return Mock(spec=CredentialRepository)

    @pytest.fixture
    def store(self, mock_repository):
        """Create a CredentialStore instance with mocked repository."""
        return CredentialStore(repository=mock_repository)

    @pytest.fixture
    def mock_credentials(self):
        """Create mock credentials."""
        creds = Mock(spec=Credentials)
        creds.token = 'access_token_123'
        creds.refresh_token = 'refresh_token_123'
        creds.scopes = ['https://www.googleapis.com/auth/drive']
        creds.expired = False
        return creds

    def test_initialization(self, store):
        """Test that store initializes successfully."""
        assert store is not None

    @pytest.mark.asyncio
    async def test_save_success(self, store, mock_repository, mock_credentials):
        """Test successful credential save."""
        mock_repository.save.return_value = True

        success = await store.save(user_id=123, credentials=mock_credentials)

        assert success is True
        mock_repository.save.assert_called_once_with(123, mock_credentials)

    @pytest.mark.asyncio
    async def test_save_failure(self, store, mock_repository, mock_credentials):
        """Test credential save failure."""
        mock_repository.save.return_value = False

        success = await store.save(user_id=123, credentials=mock_credentials)

        assert success is False

    @pytest.mark.asyncio
    async def test_save_invalid_user_id(self, store, mock_credentials):
        """Test that save rejects invalid user_id."""
        with pytest.raises(ValidationError) as exc_info:
            await store.save(user_id=0, credentials=mock_credentials)

        assert 'user_id must be positive' in str(exc_info.value)

        with pytest.raises(ValidationError):
            await store.save(user_id=-1, credentials=mock_credentials)

    @pytest.mark.asyncio
    async def test_save_none_credentials(self, store):
        """Test that save rejects None credentials."""
        with pytest.raises(ValidationError) as exc_info:
            await store.save(user_id=123, credentials=None)  # type: ignore

        assert 'credentials cannot be None' in str(exc_info.value)

    # Patch removed - using mock_repository.save
    @pytest.mark.asyncio
    async def test_save_exception_handling(self, mock_repository, store, mock_credentials):
        """Test that save handles exceptions gracefully."""
        mock_repository.save.side_effect = Exception('Database error')

        success = await store.save(user_id=123, credentials=mock_credentials)

        assert success is False

    # Patch removed - using mock_repository.get
    @pytest.mark.asyncio
    async def test_get_existing_credentials(self, mock_repository, store, mock_credentials):
        """Test retrieving existing credentials."""
        mock_repository.get.return_value = mock_credentials

        creds = await store.get(user_id=123)

        assert creds == mock_credentials
        mock_repository.get.assert_called_once_with(123)

    # Patch removed - using mock_repository.get
    @pytest.mark.asyncio
    async def test_get_nonexistent_credentials(self, mock_repository, store):
        """Test retrieving credentials for unauthenticated user."""
        mock_repository.get.return_value = None

        creds = await store.get(user_id=999)

        assert creds is None

    @pytest.mark.asyncio
    async def test_get_invalid_user_id(self, store):
        """Test that get rejects invalid user_id."""
        with pytest.raises(ValidationError):
            await store.get(user_id=0)

        with pytest.raises(ValidationError):
            await store.get(user_id=-1)

    # Patch removed - using mock_repository.get
    @pytest.mark.asyncio
    async def test_get_exception_handling(self, mock_repository, store):
        """Test that get handles exceptions gracefully."""
        mock_repository.get.side_effect = Exception('Database error')

        creds = await store.get(user_id=123)

        assert creds is None

    # Patch removed - using mock_repository.delete
    @pytest.mark.asyncio
    async def test_delete_existing_credentials(self, mock_repository, store):
        """Test deleting existing credentials."""
        mock_repository.delete.return_value = True

        deleted = await store.delete(user_id=123)

        assert deleted is True
        mock_repository.delete.assert_called_once_with(123)

    # Patch removed - using mock_repository.delete
    @pytest.mark.asyncio
    async def test_delete_nonexistent_credentials(self, mock_repository, store):
        """Test deleting credentials that don't exist."""
        mock_repository.delete.return_value = False

        deleted = await store.delete(user_id=999)

        assert deleted is False

    @pytest.mark.asyncio
    async def test_delete_invalid_user_id(self, store):
        """Test that delete rejects invalid user_id."""
        with pytest.raises(ValidationError):
            await store.delete(user_id=0)

        with pytest.raises(ValidationError):
            await store.delete(user_id=-1)

    # Patch removed - using mock_repository.delete
    @pytest.mark.asyncio
    async def test_delete_exception_handling(self, mock_repository, store):
        """Test that delete handles exceptions gracefully."""
        mock_repository.delete.side_effect = Exception('Database error')

        deleted = await store.delete(user_id=123)

        assert deleted is False

    # Patch removed - using mock_repository.get
    @pytest.mark.asyncio
    async def test_exists_true(self, mock_repository, store, mock_credentials):
        """Test exists when credentials exist."""
        mock_repository.get.return_value = mock_credentials

        exists = await store.exists(user_id=123)

        assert exists is True

    # Patch removed - using mock_repository.get
    @pytest.mark.asyncio
    async def test_exists_false(self, mock_repository, store):
        """Test exists when credentials don't exist."""
        mock_repository.get.return_value = None

        exists = await store.exists(user_id=999)

        assert exists is False

    @pytest.mark.asyncio
    async def test_exists_invalid_user_id(self, store):
        """Test that exists rejects invalid user_id."""
        with pytest.raises(ValidationError):
            await store.exists(user_id=0)

    # Patch removed - using mock_repository.save
    @pytest.mark.asyncio
    async def test_refresh_and_save_success(self, mock_repository, store, mock_credentials):
        """Test successful refresh and save."""
        mock_credentials.expired = True
        mock_credentials.refresh = Mock()
        mock_repository.save.return_value = True

        success = await store.refresh_and_save(user_id=123, credentials=mock_credentials)

        assert success is True
        mock_credentials.refresh.assert_called_once()
        mock_repository.save.assert_called_once_with(123, mock_credentials)

    # Patch removed - using mock_repository.save
    @pytest.mark.asyncio
    async def test_refresh_and_save_refresh_failure(self, mock_repository, store, mock_credentials):
        """Test refresh_and_save when refresh fails."""
        mock_credentials.refresh = Mock(side_effect=Exception('Refresh error'))

        success = await store.refresh_and_save(user_id=123, credentials=mock_credentials)

        assert success is False

    # Patch removed - using mock_repository.save
    @pytest.mark.asyncio
    async def test_refresh_and_save_save_failure(self, mock_repository, store, mock_credentials):
        """Test refresh_and_save when save fails."""
        mock_credentials.refresh = Mock()
        mock_repository.save.return_value = False

        success = await store.refresh_and_save(user_id=123, credentials=mock_credentials)

        assert success is False

    # Patch removed - using mock_repository.save/get/delete
    @pytest.mark.asyncio
    async def test_complete_workflow(self, store, mock_repository, mock_credentials):
        """Test complete workflow: save, get, delete."""
        mock_repository.save.return_value = True
        mock_repository.get.return_value = mock_credentials
        mock_repository.delete.return_value = True

        # Save
        saved = await store.save(user_id=123, credentials=mock_credentials)
        assert saved is True

        # Get
        creds = await store.get(user_id=123)
        assert creds == mock_credentials

        # Exists
        exists = await store.exists(user_id=123)
        assert exists is True

        # Delete
        deleted = await store.delete(user_id=123)
        assert deleted is True
