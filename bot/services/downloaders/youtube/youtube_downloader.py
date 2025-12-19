"""
YouTube Downloader - Orchestrates YouTube video/audio downloads.

This downloader coordinates multiple specialized components to handle
YouTube downloads using yt-dlp with format selection and progress tracking.
"""

import asyncio
import concurrent.futures
import logging
import os
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import yt_dlp
from yt_dlp.utils import DownloadError

from bot.core.exceptions import InvalidURLError, ValidationError
from bot.core.messages import Messages
from bot.domain.models import DownloadResult
from bot.services.downloaders.youtube.format_query import YoutubeFormatQuery
from bot.services.downloaders.youtube.metadata_extractor import YoutubeMetadataExtractor
from bot.services.downloaders.youtube.options_builder import YoutubeOptionsBuilder
from bot.services.downloaders.youtube.progress_tracker import YoutubeProgressTracker

LOGGER = logging.getLogger(__name__)


class YoutubeDownloader:
    """
    Orchestrates YouTube video and audio downloads.

    This service implements the IDownloader protocol by coordinating
    specialized components for options building, progress tracking,
    metadata extraction, and format querying.

    Architecture:
        - Composition Pattern (delegates to specialized components)
        - Dependency Injection (components injected or constructed)
        - Uncle Bob Compliance (orchestration only, no logic)
        - Single Responsibility (coordinates downloads)
    """

    def __init__(
        self,
        download_dir: str,
        retries: int | None = None,
        logger: logging.Logger = LOGGER,
    ) -> None:
        """
        Initialize YouTube downloader.

        Args:
            download_dir: Directory for downloads
            retries: Number of retry attempts
            logger: Logger instance
        """
        from bot.core.config import settings

        self._download_dir = download_dir
        self._retries = retries if retries is not None else settings.YOUTUBE_DOWNLOAD_RETRIES
        self._logger = logger

        # Get the current event loop for thread-safe async operations in yt-dlp
        # This will be used by progress_tracker to bridge thread→loop boundary
        try:
            event_loop = asyncio.get_running_loop()
        except RuntimeError:
            # No running loop - progress callbacks will be skipped
            # Note: get_event_loop() is deprecated but needed for backward compat
            try:
                event_loop = asyncio.get_event_loop()
            except RuntimeError:
                event_loop = None

        self._options_builder = YoutubeOptionsBuilder(download_dir, self._retries)
        self._progress_tracker = YoutubeProgressTracker(logger, event_loop=event_loop)
        self._metadata_extractor = YoutubeMetadataExtractor()
        self._format_query = YoutubeFormatQuery(self._options_builder, logger)

    def supports(self, url: str) -> bool:
        """Check if this downloader can handle the URL."""
        return self._is_valid_url(url) and self._is_youtube_url(url)

    async def download(
        self,
        url: str,
        destination: str,
        progress_callback: Callable[[int, int], None] | None = None,
        audio_only: bool = False,
        format_id: str = 'best',
    ) -> DownloadResult:
        """Download video/audio from YouTube."""
        self._validate_inputs(url, destination)
        self._ensure_destination_exists(destination)
        self._progress_tracker.initialize()

        uuid_filename = self._generate_uuid_filename(audio_only)

        try:
            return await self._execute_download(
                url, uuid_filename, audio_only, format_id, progress_callback
            )
        except DownloadError as e:
            return self._create_error_result(Messages.download_failed_error(str(e)))
        except Exception as e:
            return self._create_error_result(Messages.download_failed_error(str(e)))
        finally:
            self._progress_tracker.cleanup()

    async def get_formats(self, url: str) -> list[dict]:
        """Retrieve available formats for a YouTube video."""
        return await self._format_query.get_formats(url)

    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid."""
        return bool(url and isinstance(url, str))

    def _is_youtube_url(self, url: str) -> bool:
        """Check if URL is YouTube."""
        return 'youtube.com' in url or 'youtu.be' in url

    def _validate_inputs(self, url: str, destination: str) -> None:
        """Validate download inputs."""
        if not self._is_valid_url(url):
            raise InvalidURLError(Messages.download_invalid_url(url))
        if not destination:
            raise ValidationError(Messages.download_empty_destination())

    def _ensure_destination_exists(self, destination: str) -> None:
        """Create destination directory if missing."""
        if not os.path.exists(destination):
            os.makedirs(destination, exist_ok=True)
            self._logger.debug(f'Created destination directory: {destination}')

    def _generate_uuid_filename(self, audio_only: bool) -> str:
        """Generate UUID-based filename."""
        extension = 'mp3' if audio_only else 'mp4'
        return f'{uuid.uuid4().hex}.{extension}'

    async def _execute_download(
        self,
        url: str,
        uuid_filename: str,
        audio_only: bool,
        format_id: str,
        progress_callback: Callable[[int, int], None] | None,
    ) -> DownloadResult:
        """Execute yt-dlp download."""
        self._logger.info(f'Downloading from YouTube: {url}')

        progress_hook = self._progress_tracker.create_progress_hook(progress_callback)
        ytdl_opts = self._options_builder.build_download_options(
            uuid_filename, audio_only, format_id, progress_hook
        )

        metadata = await self._download_with_ytdlp(url, ytdl_opts)

        display_name = self._metadata_extractor.extract_display_name(metadata, audio_only)
        file_path = os.path.join(self._download_dir, uuid_filename)

        if os.path.exists(file_path):
            return self._create_success_result(file_path, display_name, url)

        return self._create_error_result(
            Messages.download_failed_error('Downloaded file not found')
        )

    async def _download_with_ytdlp(self, url: str, opts: dict) -> dict:
        """Execute yt-dlp download in thread pool."""
        with concurrent.futures.ThreadPoolExecutor() as pool, yt_dlp.YoutubeDL(opts) as ytdl:
            metadata = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: ytdl.extract_info(url, download=True)
            )
        return cast(dict[str, Any], metadata)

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
        self._logger.error(error_message)
        return DownloadResult(
            success=False,
            error_message=error_message,
        )
