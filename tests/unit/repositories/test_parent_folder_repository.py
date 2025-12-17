"""
Unit tests for ParentFolderRepository.

Tests the repository pattern implementation for parent folder persistence,
including dependency injection, error handling, and session management.
"""

from unittest.mock import MagicMock, Mock

import pytest
from sqlalchemy.exc import NoResultFound, SQLAlchemyError

from bot.repositories.parent_folder_repository import ParentFolderRepository, ParentID


class TestParentFolderRepository:
    """Tests for ParentFolderRepository class."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock SQLAlchemy session."""
        session = MagicMock()
        session.query.return_value = session
        session.filter.return_value = session
        return session

    @pytest.fixture
    def mock_logger(self):
        """Create a mock logger."""
        return MagicMock()

    @pytest.fixture
    def repository(self, mock_session, mock_logger):
        """Create a repository instance with mocked dependencies."""
        return ParentFolderRepository(session=mock_session, logger=mock_logger)

    # ========== Initialization Tests ==========

    def test_initialization_with_session(self, mock_session, mock_logger):
        """Repository should initialize with injected dependencies."""
        repo = ParentFolderRepository(session=mock_session, logger=mock_logger)
        assert repo._session == mock_session
        assert repo._logger == mock_logger

    def test_initialization_with_default_logger(self, mock_session):
        """Repository should use default logger if not provided."""
        repo = ParentFolderRepository(session=mock_session)
        assert repo._session == mock_session
        assert repo._logger is not None

    # ========== Get Method Tests ==========

    def test_get_existing_parent_folder(self, repository, mock_session):
        """Should return parent folder ID for existing user."""
        # Arrange
        mock_parent = Mock()
        mock_parent.parent_id = '1A2B3C4D5E6F'
        mock_session.one.return_value = mock_parent

        # Act
        result = repository.get(12345)

        # Assert
        assert result == '1A2B3C4D5E6F'
        mock_session.query.assert_called_once_with(ParentID)
        mock_session.close.assert_called_once()

    def test_get_nonexistent_user_returns_root(self, repository, mock_session):
        """Should return 'root' for user with no parent folder set."""
        # Arrange
        mock_session.one.side_effect = NoResultFound()

        # Act
        result = repository.get(99999)

        # Assert
        assert result == 'root'
        mock_session.close.assert_called_once()

    def test_get_invalid_user_id_returns_root(self, repository):
        """Should return 'root' for invalid user ID."""
        # Act
        result = repository.get('invalid')

        # Assert
        assert result == 'root'

    def test_get_database_error_returns_root(self, repository, mock_session):
        """Should return 'root' and log error on database failure."""
        # Arrange
        mock_session.one.side_effect = SQLAlchemyError('Connection lost')

        # Act
        result = repository.get(12345)

        # Assert
        assert result == 'root'
        repository._logger.error.assert_called_once()
        mock_session.close.assert_called_once()

    # ========== Save Method Tests ==========

    def test_save_new_parent_folder(self, repository, mock_session):
        """Should create new record for user without existing parent."""
        # Arrange
        mock_session.get.return_value = None  # No existing record

        # Act
        result = repository.save(12345, '1A2B3C4D5E6F')

        # Assert
        assert result is True
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()
        mock_session.close.assert_called_once()

    def test_save_update_existing_parent_folder(self, repository, mock_session):
        """Should update existing record for user with parent folder."""
        # Arrange
        mock_existing = Mock()
        mock_existing.parent_id = 'old_id'
        mock_session.get.return_value = mock_existing

        # Act
        result = repository.save(12345, 'new_id')

        # Assert
        assert result is True
        assert mock_existing.parent_id == 'new_id'
        mock_session.commit.assert_called_once()
        mock_session.close.assert_called_once()

    def test_save_empty_parent_id_defaults_to_root(self, repository, mock_session):
        """Should default to 'root' when parent_id is empty."""
        # Arrange
        mock_session.get.return_value = None

        # Act
        result = repository.save(12345, '')

        # Assert
        assert result is True
        # Verify that 'root' was used instead of empty string
        add_call_args = mock_session.add.call_args[0][0]
        assert add_call_args.parent_id == 'root'

    def test_save_invalid_user_id_returns_false(self, repository):
        """Should return False for invalid user ID."""
        # Act
        result = repository.save('invalid', '1A2B3C4D5E6F')

        # Assert
        assert result is False

    def test_save_database_error_rolls_back(self, repository, mock_session):
        """Should rollback transaction on database error."""
        # Arrange
        mock_session.commit.side_effect = SQLAlchemyError('Constraint violation')

        # Act
        result = repository.save(12345, '1A2B3C4D5E6F')

        # Assert
        assert result is False
        mock_session.rollback.assert_called_once()
        repository._logger.error.assert_called_once()
        mock_session.close.assert_called_once()

    # ========== Delete Method Tests ==========

    def test_delete_existing_parent_folder(self, repository, mock_session):
        """Should delete existing parent folder record."""
        # Arrange
        mock_record = Mock()
        mock_session.get.return_value = mock_record

        # Act
        result = repository.delete(12345)

        # Assert
        assert result is True
        mock_session.delete.assert_called_once_with(mock_record)
        mock_session.commit.assert_called_once()
        mock_session.close.assert_called_once()

    def test_delete_nonexistent_parent_folder(self, repository, mock_session):
        """Should return False when trying to delete non-existent record."""
        # Arrange
        mock_session.get.return_value = None

        # Act
        result = repository.delete(99999)

        # Assert
        assert result is False
        mock_session.delete.assert_not_called()
        mock_session.commit.assert_not_called()
        mock_session.close.assert_called_once()

    def test_delete_invalid_user_id_returns_false(self, repository):
        """Should return False for invalid user ID."""
        # Act
        result = repository.delete('invalid')

        # Assert
        assert result is False

    def test_delete_database_error_rolls_back(self, repository, mock_session):
        """Should rollback transaction on database error."""
        # Arrange
        mock_record = Mock()
        mock_session.get.return_value = mock_record
        mock_session.delete.side_effect = SQLAlchemyError('Lock timeout')

        # Act
        result = repository.delete(12345)

        # Assert
        assert result is False
        mock_session.rollback.assert_called_once()
        repository._logger.error.assert_called_once()
        mock_session.close.assert_called_once()

    # ========== Validation Tests ==========

    def test_validate_user_id_converts_to_int(self, repository):
        """Should convert valid string user ID to integer."""
        assert repository._validate_user_id('12345') == 12345
        assert repository._validate_user_id(67890) == 67890

    def test_sanitize_parent_id_handles_none(self, repository):
        """Should default to 'root' for None parent ID."""
        assert repository._sanitize_parent_id(None) == 'root'

    def test_sanitize_parent_id_handles_non_string(self, repository):
        """Should default to 'root' for non-string parent ID."""
        assert repository._sanitize_parent_id(12345) == 'root'
        assert repository._sanitize_parent_id([]) == 'root'

    def test_sanitize_parent_id_preserves_valid_string(self, repository):
        """Should preserve valid string parent ID."""
        assert repository._sanitize_parent_id('1A2B3C4D5E6F') == '1A2B3C4D5E6F'

    # ========== Session Management Tests ==========

    def test_session_closed_after_successful_get(self, repository, mock_session):
        """Session should be closed even after successful operation."""
        mock_parent = Mock(parent_id='test_id')
        mock_session.one.return_value = mock_parent

        repository.get(12345)

        mock_session.close.assert_called_once()

    def test_session_closed_after_failed_get(self, repository, mock_session):
        """Session should be closed even after failed operation."""
        mock_session.one.side_effect = SQLAlchemyError('Error')

        repository.get(12345)

        mock_session.close.assert_called_once()

    def test_session_closed_after_successful_save(self, repository, mock_session):
        """Session should be closed after successful save."""
        mock_session.get.return_value = None

        repository.save(12345, 'test_id')

        mock_session.close.assert_called_once()

    def test_session_closed_after_failed_save(self, repository, mock_session):
        """Session should be closed even after failed save."""
        mock_session.commit.side_effect = SQLAlchemyError('Error')

        repository.save(12345, 'test_id')

        mock_session.close.assert_called_once()

    # ========== Integration Tests ==========

    def test_complete_workflow(self, repository, mock_session):
        """Test complete workflow: save, get, delete."""
        # Arrange
        mock_session.get.return_value = None
        mock_parent = Mock(parent_id='1A2B3C4D5E6F')
        mock_session.one.return_value = mock_parent

        # Act & Assert
        # 1. Save new parent folder
        assert repository.save(12345, '1A2B3C4D5E6F') is True

        # 2. Get saved parent folder
        mock_session.reset_mock()
        assert repository.get(12345) == '1A2B3C4D5E6F'

        # 3. Delete parent folder
        mock_session.reset_mock()
        mock_record = Mock()
        mock_session.get.return_value = mock_record
        assert repository.delete(12345) is True
