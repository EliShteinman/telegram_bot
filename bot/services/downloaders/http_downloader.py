"""
HTTP Downloader - Downloads files from direct HTTP/HTTPS URLs.

This downloader handles generic web downloads using SmartDL (primary)
with wget as a fallback mechanism for maximum compatibility.
"""

import asyncio
import concurrent.futures
import logging
import os
import uuid
from collections.abc import Callable
from pathlib import Path
from urllib.error import HTTPError

import wget
from pySmartDL import SmartDL

from bot.core.exceptions import DownloadError, InvalidURLError, ValidationError
from bot.core.messages import Messages
from bot.core.validators import safe_filename
from bot.domain.models import DownloadResult

LOGGER = logging.getLogger(__name__)


class HttpDownloader:
    """
    Downloads files from direct HTTP/HTTPS URLs.

    This service implements the IDownloader protocol for generic web downloads.
    It attempts SmartDL first (with progress tracking), then falls back to wget
    if SmartDL fails.

    Architecture:
        - Uses Strategy Pattern (implements IDownloader protocol)
        - Dependency Injection (logger injected via __init__)
        - Uncle Bob Compliance (all methods ≤10 lines)
        - Single Responsibility (only handles HTTP downloads)

    Example:
        ```python
        downloader = HttpDownloader()
        result = await downloader.download(
            url="https://example.com/file.pdf",
            destination="/tmp"
        )
        if result.success:
            print(f"Downloaded to: {result.file_path}")
        ```
    """

    def __init__(
        self,
        timeout: int | None = None,
        logger: logging.Logger = LOGGER,
    ) -> None:
        """
        Initialize HTTP downloader.

        Args:
            timeout: Download timeout in seconds (defaults to settings.HTTP_DOWNLOAD_TIMEOUT)
            logger: Logger instance for logging
        """
        from bot.core.config import settings

        self._timeout = timeout if timeout is not None else settings.HTTP_DOWNLOAD_TIMEOUT
        self._logger = logger

    # ========== PROTOCOL METHODS ==========

    def supports(self, url: str) -> bool:
        """Check if this downloader can handle the URL."""
        return self._is_valid_url(url) and self._is_http_url(url)

    async def download(
        self,
        url: str,
        destination: str,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> DownloadResult:
        """Download file from HTTP URL."""
        self._validate_inputs(url, destination)
        self._ensure_destination_exists(destination)

        display_name = self._extract_filename(url)
        local_file_path = self._build_uuid_file_path(url, destination)

        return await self._attempt_download(url, local_file_path, display_name, progress_callback)

    # ========== VALIDATION ==========

    def _validate_inputs(self, url: str, destination: str) -> None:
        """Validate download inputs."""
        if not self._is_valid_url(url):
            raise InvalidURLError(Messages.DOWNLOAD_INVALID_URL.format(url))
        if not destination:
            raise ValidationError(Messages.DOWNLOAD_EMPTY_DESTINATION)

    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid."""
        return bool(url and isinstance(url, str))

    def _is_http_url(self, url: str) -> bool:
        """Check if URL is HTTP/HTTPS."""
        return url.startswith('http://') or url.startswith('https://')

    def _ensure_destination_exists(self, destination: str) -> None:
        """Create destination directory if missing."""
        if not os.path.exists(destination):
            os.makedirs(destination, exist_ok=True)
            self._logger.debug(f'Created destination directory: {destination}')

    # ========== FILE PATH CONSTRUCTION ==========

    def _build_uuid_file_path(self, url: str, destination: str) -> str:
        """Build UUID-based file path."""
        extension = self._extract_extension(url)
        uuid_filename = f'{uuid.uuid4().hex}.{extension}'
        return os.path.join(destination, uuid_filename)

    def _extract_filename(self, url: str) -> str:
        """Extract safe filename from URL for display purposes."""
        base_url = url.split('?')[0]
        raw_filename = os.path.basename(base_url) or 'downloaded_file'
        return safe_filename(raw_filename)

    def _extract_extension(self, url: str) -> str:
        """Extract file extension from URL."""
        base_url = url.split('?')[0]
        filename = os.path.basename(base_url)
        _, ext = os.path.splitext(filename)
        return ext.lstrip('.') or 'bin'

    # ========== DOWNLOAD ORCHESTRATION ==========

    async def _attempt_download(
        self,
        url: str,
        file_path: str,
        display_name: str,
        progress_callback: Callable[[int, int], None] | None,
    ) -> DownloadResult:
        """Attempt download with SmartDL, fall back to wget."""
        try:
            return await self._download_with_smartdl(
                url, file_path, display_name, progress_callback
            )
        except (HTTPError, Exception) as e:
            self._logger.warning(f'SmartDL failed: {e}, falling back to wget')
            return await self._download_with_wget(url, file_path, display_name)

    # ========== SMARTDL DOWNLOAD ==========

    async def _download_with_smartdl(
        self,
        url: str,
        file_path: str,
        display_name: str,
        progress_callback: Callable[[int, int], None] | None,
    ) -> DownloadResult:
        """Download using SmartDL library."""
        self._logger.info(f'Downloading with SmartDL: {url}')

        downloader = self._create_smartdl(url, file_path)
        self._attach_progress_hook(downloader, progress_callback)

        await self._execute_smartdl(downloader)

        return self._create_success_result(downloader.get_dest(), display_name, url)

    def _create_smartdl(self, url: str, file_path: str) -> SmartDL:
        """Create SmartDL instance."""
        return SmartDL(url, file_path, progress_bar=False, timeout=self._timeout)

    def _attach_progress_hook(
        self,
        downloader: SmartDL,
        callback: Callable[[int, int], None] | None,
    ) -> None:
        """Attach progress callback to SmartDL."""
        if callback and hasattr(downloader, 'add_progress_hook'):
            hook = self._create_progress_hook(callback)
            downloader.add_progress_hook(hook)

    def _create_progress_hook(
        self,
        callback: Callable[[int, int], None],
    ) -> Callable:
        """Create SmartDL-compatible progress hook."""

        def hook(progress_obj) -> None:
            asyncio.create_task(
                self._invoke_callback(
                    callback,
                    progress_obj.downloaded,
                    progress_obj.total_size,
                )
            )

        return hook

    async def _invoke_callback(
        self,
        callback: Callable[[int, int], None],
        current: int,
        total: int,
    ) -> None:
        """Safely invoke progress callback."""
        try:
            callback(current, total)
        except Exception as e:
            self._logger.warning(f'Progress callback error: {e}')

    async def _execute_smartdl(self, downloader: SmartDL) -> None:
        """Execute SmartDL download in thread pool."""
        with concurrent.futures.ThreadPoolExecutor() as pool:
            await asyncio.get_event_loop().run_in_executor(pool, downloader.start)

    # ========== WGET DOWNLOAD ==========

    async def _download_with_wget(
        self,
        url: str,
        file_path: str,
        display_name: str,
    ) -> DownloadResult:
        """Download using wget as fallback."""
        self._logger.info(f'Downloading with wget: {url}')

        try:
            destination = os.path.dirname(file_path)
            downloaded_path = await self._execute_wget(url, destination)
            await self._rename_file(downloaded_path, file_path)
            return self._create_success_result(file_path, display_name, url)
        except HTTPError as e:
            error_msg = Messages.DOWNLOAD_FAILED_ERROR.format(f'HTTP error: {e}')
            return self._create_error_result(error_msg)
        except Exception as e:
            error_msg = Messages.DOWNLOAD_FAILED_ERROR.format(str(e))
            return self._create_error_result(error_msg)

    async def _rename_file(self, source: str, destination: str) -> None:
        """Rename file asynchronously to avoid blocking I/O."""
        loop = asyncio.get_event_loop()
        with concurrent.futures.ThreadPoolExecutor() as pool:
            await loop.run_in_executor(pool, os.rename, source, destination)

    async def _execute_wget(self, url: str, destination: str) -> str:
        """Execute wget download in thread pool."""
        with concurrent.futures.ThreadPoolExecutor() as pool:
            filename = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: wget.download(url, out=destination, bar=None)
            )
        return os.path.join(destination, filename)

    # ========== RESULT CREATION ==========

    def _create_success_result(self, file_path: str, display_name: str, url: str) -> DownloadResult:
        """Create successful DownloadResult."""
        return DownloadResult(
            success=True,
            file_path=Path(file_path),
            file_size=os.path.getsize(file_path),
            download_source=url,
            display_name=display_name,
        )

    def _create_error_result(self, error_message: str) -> DownloadResult:
        """Create failed DownloadResult."""
        return DownloadResult(
            success=False,
            error_message=error_message,
        )
