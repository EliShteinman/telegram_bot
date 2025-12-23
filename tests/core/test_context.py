"""
Tests for bot/core/context.py

Tests validate that get_user_lang helper function correctly retrieves user language
from the database with proper error handling and fallback behavior.
"""

from unittest.mock import MagicMock, patch

import pytest

from bot.core.context import get_user_lang
from bot.helpers.sql_helper import User


@pytest.fixture
def mock_session() -> MagicMock:
    """Create a mock database session."""
    session = MagicMock()
    return session


@pytest.fixture
def mock_user_repo() -> MagicMock:
    """Create a mock UserRepository with spec."""
    from bot.repositories.user_repository import UserRepository

    mock_repo = MagicMock(spec=UserRepository)
    return mock_repo


class TestGetUserLangSuccess:
    """Test successful language retrieval scenarios."""

    def test_get_user_lang_returns_hebrew_by_default(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang returns Hebrew for a user with Hebrew preference."""
        mock_user = User(chat_id=12345, language='he')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=12345)

        assert result == 'he'
        mock_user_repo.get_or_create.assert_called_once_with(12345, default_lang='he')

    def test_get_user_lang_returns_english_preference(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang returns English for a user with English preference."""
        mock_user = User(chat_id=67890, language='en')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=67890)

        assert result == 'en'

    def test_get_user_lang_with_custom_default(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang uses custom default when provided."""
        mock_user = User(chat_id=11111, language='en')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=11111, default='en')

        assert result == 'en'
        mock_user_repo.get_or_create.assert_called_once_with(11111, default_lang='en')

    def test_get_user_lang_creates_new_user_if_not_exists(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang creates a new user if not found."""
        new_user = User(chat_id=99999, language='he')
        mock_user_repo.get_or_create.return_value = new_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=99999)

        assert result == 'he'
        mock_user_repo.get_or_create.assert_called_once_with(99999, default_lang='he')


class TestGetUserLangErrorHandling:
    """Test error handling and fallback behavior."""

    def test_get_user_lang_returns_default_on_exception(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang returns default language when an exception occurs."""
        mock_user_repo.get_or_create.side_effect = Exception('Database connection error')

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=12345, default='he')

        assert result == 'he'

    def test_get_user_lang_returns_custom_default_on_exception(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang returns custom default on exception."""
        mock_user_repo.get_or_create.side_effect = Exception('Database error')

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=12345, default='en')

        assert result == 'en'

    def test_get_user_lang_handles_none_session_gracefully(self, mock_user_repo: MagicMock) -> None:
        """Test that get_user_lang handles None session gracefully."""
        mock_user_repo.get_or_create.side_effect = ValueError('session cannot be None')

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=12345, default='he')

        assert result == 'he'

    def test_get_user_lang_handles_repository_error(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang handles repository-specific errors."""
        from bot.core.exceptions import RepositoryError

        mock_user_repo.get_or_create.side_effect = RepositoryError('Repository error')

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=12345, default='he')

        assert result == 'he'


class TestGetUserLangLogging:
    """Test that get_user_lang logs appropriately."""

    def test_get_user_lang_logs_debug_on_success(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang logs DEBUG message on successful retrieval."""
        mock_user = User(chat_id=12345, language='he')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            with patch('bot.core.context.LOGGER') as mock_logger:
                get_user_lang(user_id=12345)

                mock_logger.debug.assert_called_once()
                debug_call = mock_logger.debug.call_args
                assert 'Retrieved language for user 12345: he' in debug_call[0][0]

    def test_get_user_lang_logs_warning_on_error(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang logs WARNING message on error."""
        mock_user_repo.get_or_create.side_effect = Exception('Test error')

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            with patch('bot.core.context.LOGGER') as mock_logger:
                get_user_lang(user_id=12345, default='he')

                mock_logger.warning.assert_called_once()
                warning_call = mock_logger.warning.call_args
                assert 'Error retrieving language for user 12345' in warning_call[0][0]


class TestGetUserLangSessionUsage:
    """Test that get_user_lang correctly uses SESSION."""

    def test_get_user_lang_uses_global_session(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang uses the global SESSION from sql_helper."""
        mock_user = User(chat_id=12345, language='he')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.SESSION', mock_session):
            with patch(
                'bot.core.context.UserRepository', return_value=mock_user_repo
            ) as mock_repo_class:
                get_user_lang(user_id=12345)

                mock_repo_class.assert_called_once_with(mock_session)


class TestGetUserLangEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_get_user_lang_with_zero_user_id(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang handles zero user_id."""
        mock_user = User(chat_id=0, language='he')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=0)

        assert result == 'he'
        mock_user_repo.get_or_create.assert_called_once_with(0, default_lang='he')

    def test_get_user_lang_with_negative_user_id(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang handles negative user_id."""
        mock_user = User(chat_id=-1, language='he')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=-1)

        assert result == 'he'

    def test_get_user_lang_with_very_large_user_id(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang handles very large user_id."""
        large_id = 9999999999999
        mock_user = User(chat_id=large_id, language='he')
        mock_user_repo.get_or_create.return_value = mock_user

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=large_id)

        assert result == 'he'

    def test_get_user_lang_with_empty_string_default(
        self, mock_session: MagicMock, mock_user_repo: MagicMock
    ) -> None:
        """Test that get_user_lang accepts empty string as default."""
        mock_user_repo.get_or_create.side_effect = Exception('Error')

        with patch('bot.core.context.UserRepository', return_value=mock_user_repo):
            result = get_user_lang(user_id=12345, default='')

        assert result == ''
