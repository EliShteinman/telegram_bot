"""
Download Manager - Strategy selector for file downloads.

This manager implements the Strategy Pattern by selecting the appropriate
downloader based on URL type at runtime.
"""

import logging
from collections.abc import Callable

from bot.core.exceptions import UnsupportedURLError
from bot.core.messages import Messages
from bot.domain.models import DownloadResult
from bot.interfaces.downloader import IDownloader

LOGGER = logging.getLogger(__name__)


class DownloadManager:
    """
    Manages download strategy selection and execution.

    This service implements the Strategy Pattern controller. It maintains a list
    of available downloaders and selects the appropriate one based on the URL.

    Architecture:
        - Strategy Pattern (selects IDownloader implementation at runtime)
        - Dependency Injection (downloaders injected via __init__)
        - Uncle Bob Compliance (all methods ≤10 lines)
        - Open/Closed Principle (add downloaders without modifying this class)

    Example:
        ```python
        from bot.services.downloaders import (
            DownloadManager,
            HttpDownloader,
            YoutubeDownloader
        )

        manager = DownloadManager([
            YoutubeDownloader(download_dir="/tmp"),
            HttpDownloader(),
        ])

        result = await manager.download("https://youtube.com/...", "/tmp")
        if result.success:
            print(f"Downloaded to: {result.file_path}")
        ```

    Note:
        Downloaders are checked in the order they were provided. Place more
        specific downloaders (YouTube) before generic ones (HTTP).
    """

    def __init__(
        self,
        downloaders: list[IDownloader],
        logger: logging.Logger = LOGGER,
    ) -> None:
        """
        Initialize download manager.

        Args:
            downloaders: List of downloader implementations (order matters)
            logger: Logger instance for logging
        """
        self._downloaders = downloaders
        self._logger = logger

    # ========== DOWNLOAD ORCHESTRATION ==========

    async def download(
        self,
        url: str,
        destination: str,
        progress_callback: Callable[[int, int], None] | None = None,
        **kwargs,
    ) -> DownloadResult:
        """
        Download file using appropriate strategy.

        Args:
            url: URL to download from
            destination: Directory path for downloaded file
            progress_callback: Optional callback for progress updates
            **kwargs: Additional arguments passed to downloader (e.g., audio_only, format_id)

        Returns:
            DownloadResult indicating success/failure

        Raises:
            ValueError: If no downloader supports the URL
        """
        self._validate_url(url)

        downloader = self._select_downloader(url)

        if not downloader:
            return self._create_no_downloader_error(url)

        return await self._execute_download(
            downloader, url, destination, progress_callback, **kwargs
        )

    # ========== VALIDATION ==========

    def _validate_url(self, url: str) -> None:
        """Validate URL."""
        if not url or not isinstance(url, str):
            raise ValueError('URL must be a non-empty string')

    # ========== STRATEGY SELECTION ==========

    def _select_downloader(self, url: str) -> IDownloader | None:
        """Select appropriate downloader for URL."""
        for downloader in self._downloaders:
            if self._downloader_supports(downloader, url):
                self._log_downloader_selected(downloader, url)
                return downloader
        self._logger.warning(f'No downloader supports URL: {url}')
        return None

    def _downloader_supports(self, downloader: IDownloader, url: str) -> bool:
        """Check if downloader supports URL."""
        try:
            return downloader.supports(url)
        except Exception as e:
            self._logger.error(f'Error checking support for {downloader}: {e}')
            return False

    def _log_downloader_selected(self, downloader: IDownloader, url: str) -> None:
        """Log selected downloader."""
        downloader_name = downloader.__class__.__name__
        self._logger.info(f'Selected {downloader_name} for URL: {url}')

    # ========== DOWNLOAD EXECUTION ==========

    async def _execute_download(
        self,
        downloader: IDownloader,
        url: str,
        destination: str,
        progress_callback: Callable[[int, int], None] | None,
        **kwargs,
    ) -> DownloadResult:
        """Execute download with selected downloader."""
        try:
            return await downloader.download(
                url=url,
                destination=destination,
                progress_callback=progress_callback,
                **kwargs,
            )
        except Exception as e:
            return self._create_download_error(e)

    # ========== ERROR HANDLING ==========

    def _create_no_downloader_error(self, url: str) -> DownloadResult:
        """Create error result for unsupported URL."""
        return DownloadResult(
            success=False,
            error_message=Messages.DOWNLOAD_NO_DOWNLOADER_SUPPORT.format(url),
        )

    def _create_download_error(self, error: Exception) -> DownloadResult:
        """Create error result from exception."""
        self._logger.error(f'Download failed: {error}', exc_info=True)
        return DownloadResult(
            success=False,
            error_message=Messages.DOWNLOAD_FAILED_ERROR.format(str(error)),
        )
