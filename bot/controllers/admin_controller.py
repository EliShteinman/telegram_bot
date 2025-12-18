"""
Admin Controller - Handles administrative operations.

This controller provides business logic for admin-only features like
log file access and bot restart operations.
"""

import logging
import os
import shutil
from os import execl
from pathlib import Path
from sys import executable

from bot.core.config import Settings

LOGGER = logging.getLogger(__name__)


class AdminController:
    """
    Controller for administrative operations.

    Handles admin-only features such as:
    - Sending log files to authorized users
    - Restarting the bot process
    - Managing download directory cleanup

    Example Usage:
        ```python
        controller = AdminController(
            settings=settings,
            download_dir=Path('/tmp/downloads')
        )

        # Send log file
        log_path = controller.get_log_file_path()
        if controller.log_file_exists():
            # Send file via Telegram
            pass
        ```
    """

    def __init__(
        self,
        settings: Settings,
        download_dir: Path,
        logger: logging.Logger = LOGGER,
    ):
        """
        Initialize admin controller.

        Args:
            settings: Application settings instance
            download_dir: Path to downloads directory
            logger: Logger instance for this controller
        """
        self._settings = settings
        self._download_dir = download_dir
        self._logger = logger

    def get_log_file_path(self) -> str:
        """Get the path to the log file."""
        return str(self._settings.LOG_FILE)

    def log_file_exists(self) -> bool:
        """Check if log file exists."""
        log_path = self.get_log_file_path()
        return os.path.exists(log_path)

    def prepare_restart(self) -> bool:
        """
        Prepare for bot restart by cleaning up resources.

        Returns:
            True if preparation successful, False otherwise
        """
        try:
            self._cleanup_download_directory()
            self._recreate_download_directory()
            return True
        except Exception as e:
            self._logger.error(f'Restart preparation failed: {e}', exc_info=True)
            return False

    def _cleanup_download_directory(self) -> None:
        """Remove download directory if it exists."""
        if os.path.exists(self._download_dir):
            shutil.rmtree(self._download_dir)
            self._logger.info('Deleted DOWNLOAD_DIRECTORY successfully.')

    def _recreate_download_directory(self) -> None:
        """Create fresh download directory."""
        os.makedirs(self._download_dir, exist_ok=True)
        self._logger.info('Created new DOWNLOAD_DIRECTORY.')

    def execute_restart(self, user_id: int) -> None:
        """
        Execute bot restart.

        Args:
            user_id: ID of user initiating restart

        Note:
            This method does not return as it replaces the current process.
        """
        self._logger.info(f'{user_id}: Restarting...')
        execl(executable, executable, '-m', 'bot')

    def log_send_success(self, user_id: int) -> None:
        """Log successful log file send."""
        self._logger.info(f'Log file sent to {user_id}')

    def log_flood_wait(self, wait_seconds: int) -> None:
        """Log FloodWait error."""
        self._logger.warning(f'FloodWait error: {wait_seconds} seconds')

    def log_restart_error(self, error: Exception) -> None:
        """Log restart error."""
        self._logger.error(f'Restart error: {error}', exc_info=True)
