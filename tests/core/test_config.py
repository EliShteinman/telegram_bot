"""
Tests for bot/core/config.py

Tests validate that Settings class correctly loads, validates, and transforms
environment variables into typed configuration objects.
"""

from pathlib import Path

import pytest
from pydantic import ValidationError

from bot.core.config import Settings


@pytest.fixture
def clear_env(monkeypatch):
    """Clear all environment variables that Settings uses."""
    env_vars_to_clear = [
        'BOT_TOKEN',
        'APP_ID',
        'API_HASH',
        'DATABASE_URL',
        'G_DRIVE_CLIENT_ID',
        'G_DRIVE_CLIENT_SECRET',
        'SUDO_USERS',
        'LOG_LEVEL',
        'DOWNLOAD_DIRECTORY',
        'SUPPORT_CHAT_LINK',
        'ENV',
    ]
    for var in env_vars_to_clear:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def valid_env_vars(clear_env, monkeypatch, tmp_path):
    """Provide valid environment variables for testing."""
    env_vars = {
        'BOT_TOKEN': 'test_bot_token_123',
        'APP_ID': '12345678',
        'API_HASH': 'test_api_hash_abc123',
        'DATABASE_URL': 'postgresql://user:pass@localhost:5432/testdb',
        'G_DRIVE_CLIENT_ID': 'test_client_id.apps.googleusercontent.com',
        'G_DRIVE_CLIENT_SECRET': 'test_client_secret_xyz',
        'SUDO_USERS': '123456789 987654321',
        'LOG_LEVEL': 'DEBUG',
        'DOWNLOAD_DIRECTORY': str(tmp_path / 'downloads'),
        'SUPPORT_CHAT_LINK': 'https://t.me/test_support',
        'ENV': 'True',
    }

    for key, value in env_vars.items():
        monkeypatch.setenv(key, value)

    return env_vars


@pytest.fixture
def minimal_env_vars(clear_env, monkeypatch):
    """Provide minimal required environment variables."""
    env_vars = {
        'BOT_TOKEN': 'test_bot_token',
        'APP_ID': '12345',
        'API_HASH': 'test_hash',
        'DATABASE_URL': 'postgresql://localhost/test',
        'G_DRIVE_CLIENT_ID': 'client_id',
        'G_DRIVE_CLIENT_SECRET': 'client_secret',
    }

    for key, value in env_vars.items():
        monkeypatch.setenv(key, value)

    return env_vars


class TestSettingsLoading:
    """Test Settings class instantiation and environment variable loading."""

    def test_load_all_settings_successfully(self, valid_env_vars):
        """Test that Settings loads all environment variables correctly."""
        settings = Settings(_env_file=None)  # type: ignore[call-arg]

        # Verify all required fields
        assert valid_env_vars['BOT_TOKEN'] == settings.BOT_TOKEN
        assert int(valid_env_vars['APP_ID']) == settings.APP_ID
        assert valid_env_vars['API_HASH'] == settings.API_HASH
        assert valid_env_vars['DATABASE_URL'] == settings.DATABASE_URL
        assert valid_env_vars['G_DRIVE_CLIENT_ID'] == settings.G_DRIVE_CLIENT_ID
        assert valid_env_vars['G_DRIVE_CLIENT_SECRET'] == settings.G_DRIVE_CLIENT_SECRET

        # Verify transformed fields
        assert settings.LOG_LEVEL == 'DEBUG'
        assert isinstance(settings.DOWNLOAD_DIRECTORY, Path)
        assert settings.SUDO_USERS == [123456789, 987654321]
        assert settings.ENV is True

    def test_load_minimal_settings_with_defaults(self, minimal_env_vars):
        """Test that Settings uses defaults for optional fields."""
        settings = Settings(_env_file=None)  # type: ignore[call-arg]

        # Verify required fields loaded
        assert minimal_env_vars['BOT_TOKEN'] == settings.BOT_TOKEN

        # Verify defaults
        assert settings.LOG_LEVEL == 'INFO'
        assert settings.SUDO_USERS == []
        assert settings.SUPPORT_CHAT_LINK == ''
        assert settings.ENV is False


class TestValidationErrors:
    """Test Settings validation failures."""

    def test_missing_bot_token_raises_error(self, clear_env, monkeypatch):
        """Test that missing BOT_TOKEN raises ValidationError."""
        # Set all required fields except BOT_TOKEN
        monkeypatch.setenv('APP_ID', '12345')
        monkeypatch.setenv('API_HASH', 'hash')
        monkeypatch.setenv('DATABASE_URL', 'postgresql://localhost/db')
        monkeypatch.setenv('G_DRIVE_CLIENT_ID', 'client')
        monkeypatch.setenv('G_DRIVE_CLIENT_SECRET', 'secret')

        with pytest.raises(ValidationError) as exc_info:
            Settings(_env_file=None)  # type: ignore[call-arg]

        assert 'BOT_TOKEN' in str(exc_info.value)

    def test_invalid_app_id_type_raises_error(self, minimal_env_vars, monkeypatch):
        """Test that non-integer APP_ID raises ValidationError."""
        monkeypatch.setenv('APP_ID', 'not_an_integer')

        with pytest.raises(ValidationError) as exc_info:
            Settings(_env_file=None)  # type: ignore[call-arg]

        assert 'APP_ID' in str(exc_info.value)

    def test_zero_app_id_raises_error(self, minimal_env_vars, monkeypatch):
        """Test that APP_ID must be greater than 0."""
        monkeypatch.setenv('APP_ID', '0')

        with pytest.raises(ValidationError) as exc_info:
            Settings(_env_file=None)  # type: ignore[call-arg]

        assert 'APP_ID' in str(exc_info.value)


class TestLogLevelValidation:
    """Test LOG_LEVEL field validation."""

    def test_valid_log_levels(self, minimal_env_vars, monkeypatch):
        """Test that all valid log levels are accepted."""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

        for level in valid_levels:
            monkeypatch.setenv('LOG_LEVEL', level)
            settings = Settings(_env_file=None)  # type: ignore[call-arg]
            assert level.upper() == settings.LOG_LEVEL

    def test_case_insensitive_log_level(self, minimal_env_vars, monkeypatch):
        """Test that LOG_LEVEL is case-insensitive."""
        monkeypatch.setenv('LOG_LEVEL', 'debug')
        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert settings.LOG_LEVEL == 'DEBUG'

    def test_invalid_log_level_raises_error(self, minimal_env_vars, monkeypatch):
        """Test that invalid LOG_LEVEL raises ValidationError."""
        monkeypatch.setenv('LOG_LEVEL', 'INVALID_LEVEL')

        with pytest.raises(ValidationError) as exc_info:
            Settings(_env_file=None)  # type: ignore[call-arg]

        assert 'LOG_LEVEL' in str(exc_info.value)


class TestDownloadDirectoryValidation:
    """Test DOWNLOAD_DIRECTORY field validation and transformation."""

    def test_download_directory_converted_to_path(self, minimal_env_vars, tmp_path, monkeypatch):
        """Test that DOWNLOAD_DIRECTORY is converted to Path object."""
        download_path = tmp_path / 'test_downloads'
        monkeypatch.setenv('DOWNLOAD_DIRECTORY', str(download_path))

        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert isinstance(settings.DOWNLOAD_DIRECTORY, Path)
        assert download_path == settings.DOWNLOAD_DIRECTORY

    def test_download_directory_not_required_to_exist(
        self, minimal_env_vars, tmp_path, monkeypatch
    ):
        """Test that DOWNLOAD_DIRECTORY can point to non-existent path.

        Directory will be created when first needed by application, not during config validation.
        """
        download_path = tmp_path / 'new_dir' / 'downloads'
        monkeypatch.setenv('DOWNLOAD_DIRECTORY', str(download_path))

        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        # Directory should NOT be created during validation
        assert not settings.DOWNLOAD_DIRECTORY.exists()
        # But it should be a valid Path object
        assert isinstance(settings.DOWNLOAD_DIRECTORY, Path)


class TestSudoUsersValidation:
    """Test SUDO_USERS field validation and transformation."""

    def test_sudo_users_parsed_as_list_of_ints(self, minimal_env_vars, monkeypatch):
        """Test that SUDO_USERS is parsed into list of integers."""
        monkeypatch.setenv('SUDO_USERS', '123 456 789')
        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert settings.SUDO_USERS == [123, 456, 789]

    def test_sudo_users_empty_string_returns_empty_list(self, minimal_env_vars, monkeypatch):
        """Test that empty SUDO_USERS returns empty list."""
        monkeypatch.setenv('SUDO_USERS', '')
        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert settings.SUDO_USERS == []

    def test_sudo_users_whitespace_only_returns_empty_list(self, minimal_env_vars, monkeypatch):
        """Test that whitespace-only SUDO_USERS returns empty list."""
        monkeypatch.setenv('SUDO_USERS', '   ')
        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert settings.SUDO_USERS == []

    def test_sudo_users_removes_duplicates(self, minimal_env_vars, monkeypatch):
        """Test that duplicate user IDs are removed."""
        monkeypatch.setenv('SUDO_USERS', '123 456 123 789 456')
        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert settings.SUDO_USERS == [123, 456, 789]

    def test_sudo_users_invalid_format_raises_error(self, minimal_env_vars, monkeypatch):
        """Test that non-integer SUDO_USERS raises ValueError when accessed."""
        monkeypatch.setenv('SUDO_USERS', '123 invalid 456')

        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        
        with pytest.raises(ValueError) as exc_info:
            _ = settings.SUDO_USERS

        assert 'SUDO_USERS' in str(exc_info.value)
        assert 'space-separated integers' in str(exc_info.value)

    def test_sudo_users_handles_extra_whitespace(self, minimal_env_vars, monkeypatch):
        """Test that extra whitespace is handled correctly."""
        monkeypatch.setenv('SUDO_USERS', '  123   456    789  ')
        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert settings.SUDO_USERS == [123, 456, 789]
