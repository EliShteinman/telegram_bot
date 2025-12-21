"""
Comprehensive tests for UserRepository.

Tests cover:
- User retrieval and creation
- Language updates
- Error handling
- Database transactions
"""

from unittest.mock import MagicMock, Mock

import pytest
from sqlalchemy.orm import Session

from bot.helpers.sql_helper import User
from bot.repositories.user_repository import UserRepository


@pytest.fixture
def mock_session():
    """Create a mock SQLAlchemy session."""
    session = Mock(spec=Session)
    session.commit = Mock()
    session.rollback = Mock()
    session.add = Mock()
    session.query = Mock()
    return session


@pytest.fixture
def user_repo(mock_session):
    """Create UserRepository with mock session."""
    return UserRepository(mock_session)


class TestInitialization:
    """Test UserRepository initialization."""

    def test_initializes_with_valid_session(self, mock_session):
        """Should initialize with valid session."""
        repo = UserRepository(mock_session)
        assert repo._session is mock_session

    def test_raises_error_if_session_is_none(self):
        """Should raise ValueError if session is None."""
        from typing import cast

        from sqlalchemy.orm import Session

        with pytest.raises(ValueError, match='session cannot be None'):
            UserRepository(cast(Session, None))


class TestGetOrCreate:
    """Test get_or_create method."""

    def test_returns_existing_user(self, user_repo, mock_session):
        """Should return existing user if found."""
        # Arrange
        existing_user = User(chat_id=123, language='he')
        mock_query = MagicMock()
        mock_query.filter().first.return_value = existing_user
        mock_session.query.return_value = mock_query

        # Act
        result = user_repo.get_or_create(user_id=123)

        # Assert
        assert result == existing_user
        mock_session.query.assert_called_once_with(User)
        mock_session.add.assert_not_called()

    def test_creates_new_user_if_not_exists(self, user_repo, mock_session):
        """Should create new user if not found."""
        # Arrange
        mock_query = MagicMock()
        mock_query.filter().first.return_value = None
        mock_session.query.return_value = mock_query

        # Act
        result = user_repo.get_or_create(user_id=123, default_lang='en')

        # Assert
        assert result.chat_id == 123
        assert result.language == 'en'
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    def test_uses_default_language_for_new_user(self, user_repo, mock_session):
        """Should use default language when creating user."""
        # Arrange
        mock_query = MagicMock()
        mock_query.filter().first.return_value = None
        mock_session.query.return_value = mock_query

        # Act
        result = user_repo.get_or_create(user_id=456)

        # Assert
        assert result.language == 'he'  # Default language


class TestGet:
    """Test get method."""

    def test_returns_user_if_exists(self, user_repo, mock_session):
        """Should return user if exists."""
        # Arrange
        existing_user = User(chat_id=123, language='he')
        mock_query = MagicMock()
        mock_query.filter().first.return_value = existing_user
        mock_session.query.return_value = mock_query

        # Act
        result = user_repo.get(user_id=123)

        # Assert
        assert result == existing_user

    def test_returns_none_if_not_exists(self, user_repo, mock_session):
        """Should return None if user not found."""
        # Arrange
        mock_query = MagicMock()
        mock_query.filter().first.return_value = None
        mock_session.query.return_value = mock_query

        # Act
        result = user_repo.get(user_id=999)

        # Assert
        assert result is None


class TestSetLanguage:
    """Test set_language method."""

    def test_updates_language_for_existing_user(self, user_repo, mock_session):
        """Should update language for existing user."""
        # Arrange
        existing_user = User(chat_id=123, language='he')
        mock_query = MagicMock()
        mock_query.filter().first.return_value = existing_user
        mock_session.query.return_value = mock_query

        # Act
        success = user_repo.set_language(user_id=123, lang_code='en')

        # Assert
        assert success is True
        assert existing_user.language == 'en'
        mock_session.commit.assert_called_once()

    def test_returns_false_if_user_not_found(self, user_repo, mock_session):
        """Should return False if user not found."""
        # Arrange
        mock_query = MagicMock()
        mock_query.filter().first.return_value = None
        mock_session.query.return_value = mock_query

        # Act
        success = user_repo.set_language(user_id=999, lang_code='en')

        # Assert
        assert success is False
        mock_session.commit.assert_not_called()

    def test_commits_transaction_after_update(self, user_repo, mock_session):
        """Should commit transaction after updating language."""
        # Arrange
        existing_user = User(chat_id=123, language='he')
        mock_query = MagicMock()
        mock_query.filter().first.return_value = existing_user
        mock_session.query.return_value = mock_query

        # Act
        user_repo.set_language(user_id=123, lang_code='en')

        # Assert
        mock_session.commit.assert_called_once()


class TestErrorHandling:
    """Test error handling in UserRepository."""

    def test_rollback_on_commit_failure(self, user_repo, mock_session):
        """Should rollback transaction if commit fails."""
        # Arrange
        mock_query = MagicMock()
        mock_query.filter().first.return_value = None
        mock_session.query.return_value = mock_query
        mock_session.commit.side_effect = Exception('Database error')

        # Act & Assert
        with pytest.raises(Exception, match='Database error'):
            user_repo.get_or_create(user_id=123)

        mock_session.rollback.assert_called_once()
