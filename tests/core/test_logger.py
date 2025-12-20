"""
Tests for bot/core/logger.py

Tests validate that the logging system correctly initializes handlers, creates directories,
and configures log levels for both console and file outputs. Additionally tests the dual-channel
architecture (app.log and errors.log) and dynamic level toggling.
"""

import logging
from logging.handlers import RotatingFileHandler
from unittest.mock import MagicMock

import pytest

from bot.core.logger import set_logging_level, setup_logging


@pytest.fixture
def clean_logging():
    """Reset logging configuration before and after each test."""
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(logging.WARNING)

    import bot.core.logger as logger_module

    logger_module._console_handler = None
    logger_module._app_log_handler = None
    logger_module._error_log_handler = None

    yield

    root_logger.handlers.clear()
    root_logger.setLevel(logging.WARNING)
    logger_module._console_handler = None
    logger_module._app_log_handler = None
    logger_module._error_log_handler = None


@pytest.fixture
def mock_settings(monkeypatch, tmp_path):
    """Mock settings with test-specific configuration."""
    from bot.core import config

    mock_settings_obj = MagicMock()
    mock_settings_obj.LOG_LEVEL = 'INFO'
    mock_settings_obj.LOG_FILE = tmp_path / 'logs' / 'bot.log'
    mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024
    mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5

    monkeypatch.setattr(config, 'settings', mock_settings_obj)

    monkeypatch.chdir(tmp_path)

    return mock_settings_obj


class TestDirectoryCreation:
    """Test that setup_logging safely creates log directories."""

    def test_creates_log_directory_if_not_exists(self, clean_logging, tmp_path, monkeypatch):
        """Test that setup_logging creates log directory for both log files."""
        from bot.core import config

        monkeypatch.chdir(tmp_path)

        log_dir = tmp_path / 'logs'
        assert not log_dir.exists()

        mock_settings_obj = MagicMock()
        mock_settings_obj.LOG_LEVEL = 'INFO'
        mock_settings_obj.LOG_FILE = log_dir / 'bot.log'
        mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024
        mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5
        monkeypatch.setattr(config, 'settings', mock_settings_obj)

        setup_logging()

        assert log_dir.exists()
        assert log_dir.is_dir()

    def test_handles_existing_log_directory(self, clean_logging, tmp_path, monkeypatch):
        """Test that setup_logging works when directory already exists."""
        from bot.core import config

        monkeypatch.chdir(tmp_path)

        log_dir = tmp_path / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)

        mock_settings_obj = MagicMock()
        mock_settings_obj.LOG_LEVEL = 'INFO'
        mock_settings_obj.LOG_FILE = log_dir / 'bot.log'
        mock_settings_obj.LOG_FILE_MAX_BYTES = 10 * 1024 * 1024
        mock_settings_obj.LOG_FILE_BACKUP_COUNT = 5
        monkeypatch.setattr(config, 'settings', mock_settings_obj)

        setup_logging()

        assert log_dir.exists()


class TestHandlersConfiguration:
    """Test that setup_logging configures handlers correctly."""

    def test_attaches_three_handlers(self, clean_logging, mock_settings):
        """Test that setup_logging attaches StreamHandler and two RotatingFileHandlers."""
        setup_logging()

        root_logger = logging.getLogger()
        assert len(root_logger.handlers) == 3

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

    def test_has_two_rotating_file_handlers(self, clean_logging, mock_settings):
        """Test that two RotatingFileHandlers are configured (app.log and errors.log)."""
        setup_logging()

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]
        assert len(file_handlers) == 2

    def test_app_log_and_errors_log_exist(self, clean_logging, mock_settings, tmp_path):
        """Test that both app.log and errors.log files are created."""
        setup_logging()

        app_log = tmp_path / 'logs' / 'app.log'
        errors_log = tmp_path / 'logs' / 'errors.log'

        assert app_log.exists()
        assert errors_log.exists()

    def test_rotating_file_handler_configuration(self, clean_logging, mock_settings):
        """Test that RotatingFileHandlers have correct configuration."""
        setup_logging()

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]

        for handler in file_handlers:
            assert handler.maxBytes == 10 * 1024 * 1024
            assert handler.backupCount == 5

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

        monkeypatch.chdir(tmp_path)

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

        monkeypatch.chdir(tmp_path)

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

    def test_app_log_handler_uses_configured_level(self, clean_logging, mock_settings):
        """Test that app.log handler uses LOG_LEVEL from settings."""
        setup_logging()

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]

        app_log_handler = next(h for h in file_handlers if 'app.log' in h.baseFilename)
        assert app_log_handler.level == logging.INFO

    def test_error_log_handler_always_error(self, clean_logging, mock_settings):
        """Test that errors.log handler is always set to ERROR level."""
        setup_logging()

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]

        error_log_handler = next(h for h in file_handlers if 'errors.log' in h.baseFilename)
        assert error_log_handler.level == logging.ERROR


class TestDualChannelLogging:
    """Test that app.log and errors.log receive appropriate messages."""

    def test_info_message_in_app_log_not_errors_log(self, clean_logging, mock_settings, tmp_path):
        """Test that INFO messages go to app.log but not errors.log."""
        setup_logging()

        test_logger = logging.getLogger('test')
        test_logger.info('This is an info message')

        app_log = tmp_path / 'logs' / 'app.log'
        errors_log = tmp_path / 'logs' / 'errors.log'

        app_log_content = app_log.read_text()
        errors_log_content = errors_log.read_text()

        assert 'This is an info message' in app_log_content
        assert 'This is an info message' not in errors_log_content

    def test_error_message_in_both_logs(self, clean_logging, mock_settings, tmp_path):
        """Test that ERROR messages go to both app.log and errors.log."""
        setup_logging()

        test_logger = logging.getLogger('test')
        test_logger.error('This is an error message')

        app_log = tmp_path / 'logs' / 'app.log'
        errors_log = tmp_path / 'logs' / 'errors.log'

        app_log_content = app_log.read_text()
        errors_log_content = errors_log.read_text()

        assert 'This is an error message' in app_log_content
        assert 'This is an error message' in errors_log_content

    def test_critical_message_in_both_logs(self, clean_logging, mock_settings, tmp_path):
        """Test that CRITICAL messages go to both app.log and errors.log."""
        setup_logging()

        test_logger = logging.getLogger('test')
        test_logger.critical('This is a critical message')

        app_log = tmp_path / 'logs' / 'app.log'
        errors_log = tmp_path / 'logs' / 'errors.log'

        app_log_content = app_log.read_text()
        errors_log_content = errors_log.read_text()

        assert 'This is a critical message' in app_log_content
        assert 'This is a critical message' in errors_log_content

    def test_warning_in_app_log_not_errors_log(self, clean_logging, mock_settings, tmp_path):
        """Test that WARNING messages go to app.log but not errors.log."""
        setup_logging()

        test_logger = logging.getLogger('test')
        test_logger.warning('This is a warning message')

        app_log = tmp_path / 'logs' / 'app.log'
        errors_log = tmp_path / 'logs' / 'errors.log'

        app_log_content = app_log.read_text()
        errors_log_content = errors_log.read_text()

        assert 'This is a warning message' in app_log_content
        assert 'This is a warning message' not in errors_log_content


class TestDynamicLevelToggle:
    """Test the set_logging_level function for dynamic level changes."""

    def test_set_logging_level_to_debug(self, clean_logging, mock_settings):
        """Test that set_logging_level(True) changes handlers to DEBUG."""
        setup_logging()

        set_logging_level(debug=True)

        root_logger = logging.getLogger()

        stream_handler = next(
            h
            for h in root_logger.handlers
            if isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler)
        )
        assert stream_handler.level == logging.DEBUG

        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]
        app_log_handler = next(h for h in file_handlers if 'app.log' in h.baseFilename)
        assert app_log_handler.level == logging.DEBUG

    def test_set_logging_level_to_info(self, clean_logging, mock_settings):
        """Test that set_logging_level(False) changes handlers to INFO."""
        setup_logging()

        set_logging_level(debug=True)
        set_logging_level(debug=False)

        root_logger = logging.getLogger()

        stream_handler = next(
            h
            for h in root_logger.handlers
            if isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler)
        )
        assert stream_handler.level == logging.INFO

        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]
        app_log_handler = next(h for h in file_handlers if 'app.log' in h.baseFilename)
        assert app_log_handler.level == logging.INFO

    def test_error_log_handler_level_unchanged(self, clean_logging, mock_settings):
        """Test that errors.log handler level remains ERROR regardless of toggle."""
        setup_logging()

        set_logging_level(debug=True)

        root_logger = logging.getLogger()
        file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]
        error_log_handler = next(h for h in file_handlers if 'errors.log' in h.baseFilename)

        assert error_log_handler.level == logging.ERROR

        set_logging_level(debug=False)
        assert error_log_handler.level == logging.ERROR

    def test_set_logging_level_before_setup_raises_error(self, clean_logging):
        """Test that calling set_logging_level before setup_logging raises RuntimeError."""
        with pytest.raises(RuntimeError, match='Logging system not initialized'):
            set_logging_level(debug=True)

    def test_debug_messages_visible_after_toggle(self, clean_logging, mock_settings, tmp_path):
        """Test that DEBUG messages appear in app.log after toggling to debug mode."""
        setup_logging()

        test_logger = logging.getLogger('test')
        test_logger.debug('This debug message should not appear')

        set_logging_level(debug=True)
        test_logger.debug('This debug message should appear')

        app_log = tmp_path / 'logs' / 'app.log'
        app_log_content = app_log.read_text()

        assert 'This debug message should not appear' not in app_log_content
        assert 'This debug message should appear' in app_log_content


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
        setup_logging()
        root_logger = logging.getLogger()
        assert len(root_logger.handlers) == 3

        setup_logging()
        assert len(root_logger.handlers) == 3

        setup_logging()
        assert len(root_logger.handlers) == 3


class TestPersistence:
    """Test that log files persist across restarts (append mode)."""

    def test_logs_append_not_overwrite(self, clean_logging, mock_settings, tmp_path):
        """Test that log files are opened in append mode and don't overwrite existing content."""
        setup_logging()

        test_logger = logging.getLogger('test')
        test_logger.info('First message')

        app_log = tmp_path / 'logs' / 'app.log'
        first_content = app_log.read_text()
        assert 'First message' in first_content

        root_logger = logging.getLogger()
        root_logger.handlers.clear()

        setup_logging()
        test_logger.info('Second message')

        final_content = app_log.read_text()
        assert 'First message' in final_content
        assert 'Second message' in final_content
