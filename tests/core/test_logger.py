"""
Tests for bot/core/logger.py

Tests validate that the logging system correctly initializes handlers, creates directories,
and configures log levels for both console and file outputs.
"""

import logging
from logging.handlers import RotatingFileHandler
from unittest.mock import MagicMock

import pytest

from bot.core.logger import setup_logging


@pytest.fixture
def clean_logging():
    """Reset logging configuration before and after each test."""
    # Clear all handlers before test
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(logging.WARNING)  # Reset to default

    yield

    # Cleanup after test
    root_logger.handlers.clear()
    root_logger.setLevel(logging.WARNING)


@pytest.fixture
def mock_settings(monkeypatch, tmp_path):
    """Mock settings with test-specific configuration."""
    from bot.core import config

    # Create a test log file path in tmp directory
    test_log_file = tmp_path / 'test_logs' / 'test_bot.log'

    # Create a mock Settings object with test values
    mock_settings_obj = MagicMock()
    mock_settings_obj.LOG_LEVEL = 'INFO'
    mock_settings_obj.LOG_FILE = test_log_file
    mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
    mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5

    # Patch the settings singleton
    monkeypatch.setattr(config, 'settings', mock_settings_obj)

    return mock_settings_obj


class TestDirectoryCreation:
    """Test that setup_logging safely creates log directories."""

    def test_creates_log_directory_if_not_exists(self, clean_logging, tmp_path, monkeypatch):
        """Test that setup_logging creates parent directory for log file."""
        from bot.core import config

        # Create a log file path in a non-existent directory
        log_dir = tmp_path / 'logs' / 'nested' / 'deep'
        log_file = log_dir / 'bot.log'

        # Verify directory doesn't exist yet
        assert not log_dir.exists()

        # Mock settings with our test path
        mock_settings_obj = MagicMock()
        mock_settings_obj.LOG_LEVEL = 'INFO'
        mock_settings_obj.LOG_FILE = log_file
        mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024
        mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5
        monkeypatch.setattr(config, 'settings', mock_settings_obj)

        # Call setup_logging
        setup_logging()

        # Verify directory was created
        assert log_dir.exists()
        assert log_dir.is_dir()

    def test_handles_existing_log_directory(self, clean_logging, tmp_path, monkeypatch):
        """Test that setup_logging works when directory already exists."""
        from bot.core import config

        # Create directory beforehand
        log_dir = tmp_path / 'existing_logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / 'bot.log'

        # Mock settings
        mock_settings_obj = MagicMock()
        mock_settings_obj.LOG_LEVEL = 'INFO'
        mock_settings_obj.LOG_FILE = log_file
        mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024
        mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5
        monkeypatch.setattr(config, 'settings', mock_settings_obj)

        # Should not raise an error
        setup_logging()

        # Verify directory still exists
        assert log_dir.exists()


class TestHandlersConfiguration:
    """Test that setup_logging configures handlers correctly."""

    def test_attaches_two_handlers(self, clean_logging, mock_settings):
        """Test that setup_logging attaches both StreamHandler and RotatingFileHandler."""
        setup_logging()

        root_logger = logging.getLogger()
        assert len(root_logger.handlers) == 2

    def test_has_stream_handler(self, clean_logging, mock_settings):
        """Test that a StreamHandler (console) is configured."""
        setup_logging()

        root_logger = logging.getLogger()
        stream_handlers = [
            h
            for h in root_logger.handlers
            if isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler)
        ]
        assert len(stream_handlers) == 1

    def test_has_rotating_file_handler(self, clean_logging, mock_settings):
        """Test that a RotatingFileHandler (file) is configured."""
        setup_logging()

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]
        assert len(file_handlers) == 1

    def test_rotating_file_handler_configuration(self, clean_logging, mock_settings):
        """Test that RotatingFileHandler has correct configuration."""
        setup_logging()

        root_logger = logging.getLogger()
        file_handler = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)][0]

        # Verify rotation settings
        assert file_handler.maxBytes == 10 * 1024 * 1024  # 10 MB
        assert file_handler.backupCount == 5
        # Note: encoding is set during initialization but not directly accessible

    def test_handlers_have_formatters(self, clean_logging, mock_settings):
        """Test that all handlers have formatters configured."""
        setup_logging()

        root_logger = logging.getLogger()
        for handler in root_logger.handlers:
            assert handler.formatter is not None


class TestLogLevels:
    """Test that log levels are configured correctly for each handler."""

    def test_root_logger_level_is_debug(self, clean_logging, mock_settings):
        """Test that root logger is set to DEBUG to capture all messages."""
        setup_logging()

        root_logger = logging.getLogger()
        assert root_logger.level == logging.DEBUG

    def test_console_handler_uses_configured_level(self, clean_logging, monkeypatch, tmp_path):
        """Test that StreamHandler uses LOG_LEVEL from settings."""
        from bot.core import config

        # Test with INFO level
        mock_settings_obj = MagicMock()
        mock_settings_obj.LOG_LEVEL = 'INFO'
        mock_settings_obj.LOG_FILE = tmp_path / 'test.log'
        mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024
        mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5
        monkeypatch.setattr(config, 'settings', mock_settings_obj)

        setup_logging()

        root_logger = logging.getLogger()
        stream_handlers = [
            h
            for h in root_logger.handlers
            if isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler)
        ]
        assert stream_handlers[0].level == logging.INFO

    def test_console_handler_respects_different_levels(self, clean_logging, monkeypatch, tmp_path):
        """Test that StreamHandler level changes with settings."""
        from bot.core import config

        # Test with WARNING level
        mock_settings_obj = MagicMock()
        mock_settings_obj.LOG_LEVEL = 'WARNING'
        mock_settings_obj.LOG_FILE = tmp_path / 'test.log'
        mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024
        mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5
        monkeypatch.setattr(config, 'settings', mock_settings_obj)

        setup_logging()

        root_logger = logging.getLogger()
        stream_handlers = [
            h
            for h in root_logger.handlers
            if isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler)
        ]
        assert stream_handlers[0].level == logging.WARNING

    def test_file_handler_always_debug(self, clean_logging, mock_settings):
        """Test that RotatingFileHandler is always set to DEBUG level."""
        setup_logging()

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]
        assert file_handlers[0].level == logging.DEBUG


class TestNoiseReduction:
    """Test that verbose third-party libraries are suppressed."""

    def test_noisy_loggers_set_to_warning(self, clean_logging, mock_settings):
        """Test that httpx, googleapiclient, and urllib3 loggers are set to WARNING."""
        setup_logging()

        noisy_libraries = ['httpx', 'googleapiclient', 'urllib3']
        for library in noisy_libraries:
            logger = logging.getLogger(library)
            assert logger.level == logging.WARNING


class TestIdempotence:
    """Test that setup_logging can be called multiple times safely."""

    def test_multiple_calls_clear_old_handlers(self, clean_logging, mock_settings):
        """Test that calling setup_logging multiple times doesn't duplicate handlers."""
        # First call
        setup_logging()
        root_logger = logging.getLogger()
        assert len(root_logger.handlers) == 2

        # Second call
        setup_logging()
        assert len(root_logger.handlers) == 2  # Should still be 2, not 4

        # Third call
        setup_logging()
        assert len(root_logger.handlers) == 2  # Should still be 2, not 6
