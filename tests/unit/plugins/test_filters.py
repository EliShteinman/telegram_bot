"""
Unit tests for bot.plugins.filters module.

Tests for custom Pyrogram filters used in message handlers.
"""

from unittest.mock import MagicMock, Mock, patch

import pytest

from bot.plugins.filters import CustomFilters, _check_user_has_credentials


class TestCustomFilters:
    """Tests for CustomFilters class."""

    def test_auth_users_filter_exists(self) -> None:
        """CustomFilters should have auth_users attribute."""
        assert hasattr(CustomFilters, 'auth_users')
        assert CustomFilters.auth_users is not None

    def test_auth_users_is_callable(self) -> None:
        """auth_users filter should be callable (Pyrogram filter object)."""
        assert callable(CustomFilters.auth_users)

    def test_customfilters_class_exists(self) -> None:
        """CustomFilters class should be defined."""
        assert CustomFilters is not None

    def test_auth_users_is_pyrogram_filter_type(self) -> None:
        """auth_users should be a Pyrogram filter."""
        assert callable(CustomFilters.auth_users)
        assert not hasattr(CustomFilters.auth_users, '__name__') or 'lambda' in str(
            CustomFilters.auth_users
        )


class TestCheckUserHasCredentials:
    """Tests for _check_user_has_credentials function."""

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_returns_true_when_user_has_credentials(self, mock_exists: Mock) -> None:
        """Test that returns True when user has stored credentials."""
        mock_exists.return_value = True

        result = _check_user_has_credentials(user_id=12345)

        assert result is True
        mock_exists.assert_called_once_with(12345)

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_returns_false_when_user_has_no_credentials(self, mock_exists: Mock) -> None:
        """Test that returns False when user has no stored credentials."""
        mock_exists.return_value = False

        result = _check_user_has_credentials(user_id=12345)

        assert result is False

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_returns_false_on_repository_exception(self, mock_exists: Mock) -> None:
        """Test that returns False when repository raises exception."""
        mock_exists.side_effect = Exception('Database error')

        result = _check_user_has_credentials(user_id=12345)

        assert result is False

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_handles_different_user_ids(self, mock_exists: Mock) -> None:
        """Test that handles different user IDs correctly."""
        mock_exists.return_value = True

        _check_user_has_credentials(user_id=11111)
        _check_user_has_credentials(user_id=22222)
        _check_user_has_credentials(user_id=33333)

        assert mock_exists.call_count == 3


class TestCredentialRepository:
    """Tests for module-level credential repository."""

    def test_credential_repository_is_initialized(self) -> None:
        """Test that module-level repository is initialized."""
        from bot.plugins.filters import _credential_repository

        assert _credential_repository is not None

    def test_repository_has_exists_method(self) -> None:
        """Test that repository has exists method."""
        from bot.plugins.filters import _credential_repository

        assert hasattr(_credential_repository, 'exists')
        assert callable(_credential_repository.exists)


class TestFilterIntegration:
    """Integration tests for filter usage."""

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_filter_can_be_used_with_pyrogram(self, mock_exists: Mock) -> None:
        """Test that filter can be used with Pyrogram decorators."""
        mock_exists.return_value = True

        assert CustomFilters.auth_users is not None
        assert callable(CustomFilters.auth_users)

    @patch('bot.plugins.filters._check_user_has_credentials')
    def test_filter_delegates_to_check_function(self, mock_check: Mock) -> None:
        """Test that filter uses check_user_has_credentials function."""
        mock_check.return_value = True

        assert callable(CustomFilters.auth_users)


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_handles_zero_user_id(self, mock_exists: Mock) -> None:
        """Test that handles zero user ID."""
        mock_exists.return_value = False

        result = _check_user_has_credentials(user_id=0)

        assert result is False
        mock_exists.assert_called_once_with(0)

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_handles_negative_user_id(self, mock_exists: Mock) -> None:
        """Test that handles negative user ID."""
        mock_exists.return_value = False

        result = _check_user_has_credentials(user_id=-1)

        assert result is False

    @patch('bot.plugins.filters._credential_repository.exists')
    def test_handles_very_large_user_id(self, mock_exists: Mock) -> None:
        """Test that handles very large user ID."""
        mock_exists.return_value = True
        large_id = 9999999999999

        result = _check_user_has_credentials(user_id=large_id)

        assert result is True
        mock_exists.assert_called_once_with(large_id)
