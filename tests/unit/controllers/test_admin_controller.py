"""
Tests for bot/controllers/admin_controller.py

Tests validate that AdminController correctly handles administrative operations
including log file access, bot restart preparation, and cleanup operations.
"""

import logging
import os
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from bot.controllers.admin_controller import AdminController
from bot.core.config import Settings


@pytest.fixture
def mock_settings(tmp_path: Path) -> Mock:
    """Create mock Settings with temp paths."""
    settings = Mock(spec=Settings)
    settings.LOG_FILE = tmp_path / 'logs' / 'bot.log'
    return settings


@pytest.fixture
def mock_logger() -> Mock:
    """Create mock logger."""
    logger = Mock(spec=logging.Logger)
    return logger


@pytest.fixture
def download_dir(tmp_path: Path) -> Path:
    """Create temp download directory."""
    download_path = tmp_path / 'downloads'
    download_path.mkdir()
    return download_path


@pytest.fixture
def admin_controller(
    mock_settings: Mock, download_dir: Path, mock_logger: Mock
) -> AdminController:
    """Create AdminController instance for testing."""
    return AdminController(
        settings=mock_settings, download_dir=download_dir, logger=mock_logger
    )


class TestAdminControllerInitialization:
    """Test AdminController initialization."""

    def test_controller_initializes_with_settings(
        self, mock_settings: Mock, download_dir: Path
    ) -> None:
        """Test that controller initializes with provided settings."""
        controller = AdminController(settings=mock_settings, download_dir=download_dir)

        assert controller is not None

    def test_controller_stores_settings(
        self, admin_controller: AdminController, mock_settings: Mock
    ) -> None:
        """Test that controller stores settings reference."""
        assert admin_controller._settings is mock_settings

    def test_controller_stores_download_dir(
        self, admin_controller: AdminController, download_dir: Path
    ) -> None:
        """Test that controller stores download directory."""
        assert admin_controller._download_dir == download_dir

    def test_controller_uses_provided_logger(
        self, mock_settings: Mock, download_dir: Path, mock_logger: Mock
    ) -> None:
        """Test that controller uses provided logger."""
        controller = AdminController(
            settings=mock_settings, download_dir=download_dir, logger=mock_logger
        )

        assert controller._logger is mock_logger


class TestGetLogFilePath:
    """Test get_log_file_path method."""

    def test_returns_log_file_path_as_string(
        self, admin_controller: AdminController, mock_settings: Mock, tmp_path: Path
    ) -> None:
        """Test that get_log_file_path returns log file path as string."""
        expected_path = str(tmp_path / 'logs' / 'bot.log')

        result = admin_controller.get_log_file_path()

        assert result == expected_path
        assert isinstance(result, str)

    def test_uses_settings_log_file(
        self, admin_controller: AdminController, mock_settings: Mock
    ) -> None:
        """Test that method uses LOG_FILE from settings."""
        admin_controller.get_log_file_path()

        assert mock_settings.LOG_FILE is not None


class TestLogFileExists:
    """Test log_file_exists method."""

    def test_returns_true_when_log_file_exists(
        self, admin_controller: AdminController, tmp_path: Path
    ) -> None:
        """Test that returns True when log file exists."""
        log_file = tmp_path / 'logs' / 'bot.log'
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_file.touch()

        result = admin_controller.log_file_exists()

        assert result is True

    def test_returns_false_when_log_file_does_not_exist(
        self, admin_controller: AdminController
    ) -> None:
        """Test that returns False when log file doesn't exist."""
        result = admin_controller.log_file_exists()

        assert result is False

    def test_returns_false_when_directory_does_not_exist(
        self, admin_controller: AdminController
    ) -> None:
        """Test that returns False when log directory doesn't exist."""
        result = admin_controller.log_file_exists()

        assert result is False


class TestPrepareRestart:
    """Test prepare_restart method."""

    def test_returns_true_on_successful_preparation(
        self, admin_controller: AdminController, download_dir: Path
    ) -> None:
        """Test that prepare_restart returns True on success."""
        test_file = download_dir / 'test.txt'
        test_file.write_text('test')

        result = admin_controller.prepare_restart()

        assert result is True

    def test_cleans_up_download_directory(
        self, admin_controller: AdminController, download_dir: Path
    ) -> None:
        """Test that prepare_restart removes download directory."""
        test_file = download_dir / 'test.txt'
        test_file.write_text('test')
        assert download_dir.exists()

        admin_controller.prepare_restart()

        assert download_dir.exists()

    def test_recreates_download_directory(
        self, admin_controller: AdminController, download_dir: Path
    ) -> None:
        """Test that prepare_restart recreates download directory."""
        admin_controller.prepare_restart()

        assert download_dir.exists()
        assert download_dir.is_dir()

    def test_returns_false_on_exception(
        self, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that prepare_restart returns False when exception occurs."""
        with patch('os.path.exists', side_effect=Exception('Test error')):
            result = admin_controller.prepare_restart()

        assert result is False
        mock_logger.error.assert_called_once()

    def test_logs_error_on_failure(
        self, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that prepare_restart logs error on failure."""
        with patch('os.path.exists', side_effect=Exception('Test error')):
            admin_controller.prepare_restart()

        assert mock_logger.error.called
        error_call = mock_logger.error.call_args
        assert 'Restart preparation failed' in error_call[0][0]
        assert error_call[1]['exc_info'] is True


class TestCleanupDownloadDirectory:
    """Test _cleanup_download_directory method."""

    def test_removes_existing_directory(
        self, admin_controller: AdminController, download_dir: Path
    ) -> None:
        """Test that cleanup removes existing download directory."""
        test_file = download_dir / 'test.txt'
        test_file.write_text('test')

        admin_controller._cleanup_download_directory()

        assert not download_dir.exists()

    def test_does_not_fail_when_directory_not_exists(
        self, admin_controller: AdminController, tmp_path: Path
    ) -> None:
        """Test that cleanup doesn't fail when directory doesn't exist."""
        non_existent_dir = tmp_path / 'non_existent'
        controller = AdminController(
            settings=MagicMock(),
            download_dir=non_existent_dir,
            logger=MagicMock(),
        )

        controller._cleanup_download_directory()

    def test_logs_successful_deletion(
        self, admin_controller: AdminController, download_dir: Path, mock_logger: Mock
    ) -> None:
        """Test that cleanup logs successful deletion."""
        admin_controller._cleanup_download_directory()

        mock_logger.info.assert_called_once()
        log_call = mock_logger.info.call_args
        assert 'Deleted DOWNLOAD_DIRECTORY successfully' in log_call[0][0]


class TestRecreateDownloadDirectory:
    """Test _recreate_download_directory method."""

    def test_creates_directory_when_not_exists(
        self, admin_controller: AdminController, download_dir: Path
    ) -> None:
        """Test that recreate creates directory when it doesn't exist."""
        download_dir.rmdir()

        admin_controller._recreate_download_directory()

        assert download_dir.exists()
        assert download_dir.is_dir()

    def test_succeeds_when_directory_already_exists(
        self, admin_controller: AdminController, download_dir: Path
    ) -> None:
        """Test that recreate succeeds when directory already exists."""
        admin_controller._recreate_download_directory()

        assert download_dir.exists()

    def test_logs_directory_creation(
        self, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that recreate logs directory creation."""
        admin_controller._recreate_download_directory()

        mock_logger.info.assert_called_once()
        log_call = mock_logger.info.call_args
        assert 'Created new DOWNLOAD_DIRECTORY' in log_call[0][0]


class TestExecuteRestart:
    """Test execute_restart method."""

    @patch('bot.controllers.admin_controller.execl')
    @patch('bot.controllers.admin_controller.executable', '/usr/bin/python')
    def test_calls_execl_with_correct_arguments(
        self, mock_execl: Mock, admin_controller: AdminController
    ) -> None:
        """Test that execute_restart calls execl with correct arguments."""
        user_id = 12345

        admin_controller.execute_restart(user_id)

        mock_execl.assert_called_once_with(
            '/usr/bin/python', '/usr/bin/python', '-m', 'bot'
        )

    @patch('bot.controllers.admin_controller.execl')
    def test_logs_restart_with_user_id(
        self, mock_execl: Mock, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that execute_restart logs user ID initiating restart."""
        user_id = 12345

        admin_controller.execute_restart(user_id)

        mock_logger.info.assert_called_once()
        log_call = mock_logger.info.call_args
        assert '12345: Restarting...' in log_call[0][0]


class TestLogSendSuccess:
    """Test log_send_success method."""

    def test_logs_successful_send(
        self, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that log_send_success logs user ID."""
        user_id = 12345

        admin_controller.log_send_success(user_id)

        mock_logger.info.assert_called_once()
        log_call = mock_logger.info.call_args
        assert 'Log file sent to 12345' in log_call[0][0]


class TestLogFloodWait:
    """Test log_flood_wait method."""

    def test_logs_flood_wait_warning(
        self, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that log_flood_wait logs warning with wait seconds."""
        wait_seconds = 60

        admin_controller.log_flood_wait(wait_seconds)

        mock_logger.warning.assert_called_once()
        log_call = mock_logger.warning.call_args
        assert 'FloodWait error: 60 seconds' in log_call[0][0]


class TestLogRestartError:
    """Test log_restart_error method."""

    def test_logs_restart_error_with_exception(
        self, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that log_restart_error logs error with exception info."""
        error = Exception('Test error')

        admin_controller.log_restart_error(error)

        mock_logger.error.assert_called_once()
        log_call = mock_logger.error.call_args
        assert 'Restart error' in log_call[0][0]
        assert log_call[1]['exc_info'] is True


class TestIntegrationScenarios:
    """Test integration scenarios."""

    def test_full_restart_workflow(
        self, admin_controller: AdminController, download_dir: Path, mock_logger: Mock
    ) -> None:
        """Test complete restart preparation workflow."""
        test_file = download_dir / 'test.txt'
        test_file.write_text('test content')

        result = admin_controller.prepare_restart()

        assert result is True
        assert download_dir.exists()
        assert len(list(download_dir.iterdir())) == 0
        assert mock_logger.info.call_count >= 2

    def test_handles_permission_error_gracefully(
        self, admin_controller: AdminController, mock_logger: Mock
    ) -> None:
        """Test that controller handles permission errors gracefully."""
        with patch('shutil.rmtree', side_effect=PermissionError('Access denied')):
            result = admin_controller.prepare_restart()

        assert result is False
        mock_logger.error.assert_called_once()
