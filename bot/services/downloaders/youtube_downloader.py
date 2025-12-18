"""
YouTube Downloader - Downloads videos/audio from YouTube and supported platforms.

This downloader handles YouTube downloads using yt-dlp with support for
format selection, audio extraction, and progress tracking.
"""

import asyncio
import concurrent.futures
import logging
import os
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yt_dlp
from yt_dlp.utils import DownloadError

from bot.core.exceptions import InvalidURLError, ValidationError
from bot.core.messages import Messages
from bot.core.validators import safe_filename
from bot.domain.models import DownloadResult

LOGGER = logging.getLogger(__name__)


class YoutubeDownloader:
    """
    Downloads videos and audio from YouTube and yt-dlp-supported platforms.

    This service implements the IDownloader protocol for YouTube downloads.
    It uses yt-dlp for downloading with support for format selection,
    audio extraction, and progress callbacks.

    Architecture:
        - Uses Strategy Pattern (implements IDownloader protocol)
        - Dependency Injection (logger, download_dir injected via __init__)
        - Uncle Bob Compliance (all methods ≤10 lines)
        - Single Responsibility (only handles YouTube/yt-dlp downloads)

    Example:
        ```python
        downloader = YoutubeDownloader(download_dir="/tmp")
        result = await downloader.download(
            url="https://youtube.com/watch?v=...",
            destination="/tmp",
            progress_callback=lambda c, t: print(f"{c}/{t}")
        )
        ```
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
            retries: Number of retry attempts (defaults to settings.YOUTUBE_DOWNLOAD_RETRIES)
            logger: Logger instance for logging
        """
        from bot.core.config import settings

        self._download_dir = download_dir
        self._retries = retries if retries is not None else settings.YOUTUBE_DOWNLOAD_RETRIES
        self._logger = logger
        self._progress_tracker: dict[str, Any] = {}
        self._stop_event = threading.Event()

    # ========== PROTOCOL METHODS ==========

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
        self._initialize_progress_tracker()

        uuid_filename = self._generate_uuid_filename(audio_only)

        try:
            return await self._execute_download(
                url, uuid_filename, audio_only, format_id, progress_callback
            )
        except DownloadError as e:
            error_msg = Messages.DOWNLOAD_FAILED_ERROR.format(str(e))
            return self._create_error_result(error_msg)
        except Exception as e:
            error_msg = Messages.DOWNLOAD_FAILED_ERROR.format(str(e))
            return self._create_error_result(error_msg)
        finally:
            self._cleanup_progress_tracker()

    # ========== UUID GENERATION ==========

    def _generate_uuid_filename(self, audio_only: bool) -> str:
        """Generate UUID-based filename."""
        extension = 'mp3' if audio_only else 'mp4'
        return f'{uuid.uuid4().hex}.{extension}'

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

    def _is_youtube_url(self, url: str) -> bool:
        """Check if URL is YouTube."""
        return 'youtube.com' in url or 'youtu.be' in url

    def _ensure_destination_exists(self, destination: str) -> None:
        """Create destination directory if missing."""
        if not os.path.exists(destination):
            os.makedirs(destination, exist_ok=True)
            self._logger.debug(f'Created destination directory: {destination}')

    # ========== PROGRESS TRACKING ==========

    def _initialize_progress_tracker(self) -> None:
        """Initialize progress tracking state."""
        self._progress_tracker = {
            'last_update': time.time(),
            'percent': 0,
            'needs_update': False,
        }
        self._stop_event.clear()

    def _cleanup_progress_tracker(self) -> None:
        """Cleanup progress tracking resources."""
        self._stop_event.set()

    def _create_progress_hook(
        self,
        callback: Callable[[int, int], None] | None,
    ) -> Callable:
        """Create yt-dlp-compatible progress hook."""

        def hook(progress_dict: dict) -> None:
            if progress_dict['status'] == 'downloading':
                self._update_progress(progress_dict, callback)

        return hook

    def _update_progress(
        self,
        progress_dict: dict,
        callback: Callable[[int, int], None] | None,
    ) -> None:
        """Update progress state and invoke callback."""
        current, total = self._extract_progress_values(progress_dict)
        if callback and total > 0:
            self._invoke_callback_safely(callback, current, total)

    def _extract_progress_values(self, progress_dict: dict) -> tuple[int, int]:
        """Extract current and total bytes from progress dict."""
        current = progress_dict.get('downloaded_bytes', 0)
        total = progress_dict.get('total_bytes') or progress_dict.get('total_bytes_estimate', 0)
        return current, total

    def _invoke_callback_safely(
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

    # ========== YT-DLP OPTIONS ==========

    def _build_ytdl_options(
        self,
        uuid_filename: str,
        audio_only: bool,
        format_id: str,
        progress_hook: Callable,
    ) -> dict:
        """Build yt-dlp options dict."""
        base_opts = self._get_base_options(uuid_filename, progress_hook)
        format_opts = self._get_format_options(audio_only, format_id)
        return {**base_opts, **format_opts}

    def _get_base_options(self, uuid_filename: str, progress_hook: Callable) -> dict:
        """Get base yt-dlp options."""
        base_name = os.path.splitext(uuid_filename)[0]
        outtmpl = os.path.join(self._download_dir, f'{base_name}.%(ext)s')
        return self._build_base_options_dict(outtmpl, progress_hook)

    def _build_base_options_dict(self, outtmpl: str, progress_hook: Callable) -> dict:
        """Build base options dictionary."""
        from bot.core.config import settings

        return {
            'outtmpl': outtmpl,
            'noplaylist': True,
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [progress_hook],
            'retries': self._retries,
            'fragment_retries': settings.YOUTUBE_FRAGMENT_RETRIES,
            'continuedl': True,
            'js_runtimes': {'node': {'executable': settings.NODE_EXECUTABLE_PATH}},
        }

    def _get_format_options(self, audio_only: bool, format_id: str) -> dict:
        """Get format-specific yt-dlp options."""
        if audio_only:
            return self._get_audio_options(format_id)
        return self._get_video_options(format_id)

    def _get_audio_options(self, format_id: str) -> dict:
        """Get audio download options."""
        from bot.core.config import settings

        return {
            'format': format_id if format_id != 'best' else 'bestaudio[ext=m4a]/bestaudio',
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': settings.YOUTUBE_AUDIO_QUALITY,
                }
            ],
        }

    def _get_video_options(self, format_id: str) -> dict:
        """Get video download options."""
        return {
            'format': format_id
            if format_id != 'best'
            else 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'merge_output_format': 'mp4',
        }

    # ========== DOWNLOAD EXECUTION ==========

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

        progress_hook = self._create_progress_hook(progress_callback)
        ytdl_opts = self._build_ytdl_options(uuid_filename, audio_only, format_id, progress_hook)

        metadata = await self._download_with_ytdlp(url, ytdl_opts)

        display_name = self._extract_display_name(metadata, audio_only)
        file_path = os.path.join(self._download_dir, uuid_filename)

        if os.path.exists(file_path):
            return self._create_success_result(file_path, display_name, url)
        error_msg = Messages.DOWNLOAD_FAILED_ERROR.format('Downloaded file not found')
        return self._create_error_result(error_msg)

    async def _download_with_ytdlp(self, url: str, opts: dict) -> dict:
        """Execute yt-dlp download in thread pool."""
        with concurrent.futures.ThreadPoolExecutor() as pool, yt_dlp.YoutubeDL(opts) as ytdl:
            metadata = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: ytdl.extract_info(url, download=True)
            )
        return metadata  # type: ignore[no-any-return]

    # ========== DISPLAY NAME EXTRACTION ==========

    def _extract_display_name(self, metadata: dict, audio_only: bool) -> str:
        """Extract display name from metadata with appropriate file extension."""
        raw_title = self._extract_raw_title(metadata)
        return self._format_display_name(raw_title, audio_only)

    def _extract_raw_title(self, metadata: dict) -> str:
        """Extract raw title from metadata."""
        if not metadata:
            return 'video'
        if self._is_playlist_metadata(metadata):
            return self._get_playlist_title(metadata)
        return metadata.get('title', 'video')

    def _is_playlist_metadata(self, metadata: dict) -> bool:
        """Check if metadata represents a playlist."""
        return 'entries' in metadata and bool(metadata['entries'])

    def _get_playlist_title(self, metadata: dict) -> str:
        """Extract title from playlist metadata."""
        first_entry = metadata['entries'][0]
        return first_entry.get('title', 'video') if first_entry else 'video'

    def _format_display_name(self, raw_title: str, audio_only: bool) -> str:
        """Format raw title into display name with extension."""
        sanitized = safe_filename(raw_title)
        extension = self._get_file_extension(audio_only)
        return f'{sanitized}{extension}'

    def _get_file_extension(self, audio_only: bool) -> str:
        """Get file extension based on download type."""
        return '.mp3' if audio_only else '.mp4'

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
        self._logger.error(error_message)
        return DownloadResult(
            success=False,
            error_message=error_message,
        )

    # ========== FORMAT RETRIEVAL ==========

    async def get_formats(self, url: str) -> list[dict]:
        """
        Retrieve available formats for a YouTube video without downloading.

        This method extracts format information from YouTube videos,
        useful for presenting format selection UI to users.

        Args:
            url: YouTube video URL

        Returns:
            List of format dictionaries with metadata, or empty list on error

        Example:
            ```python
            downloader = YoutubeDownloader(download_dir="/tmp")
            formats = await downloader.get_formats("https://youtube.com/watch?v=...")
            for fmt in formats:
                print(f"{fmt['format_id']}: {fmt['ext']} - {fmt.get('resolution', 'audio')}")
            ```
        """
        ytdl_opts = self._build_format_query_options()

        try:
            info_dict = await self._extract_info_without_download(url, ytdl_opts)
            return self._process_format_info(info_dict)
        except Exception as e:
            self._logger.error(f'Error retrieving formats: {e}')
            return []

    def _build_format_query_options(self) -> dict:
        """Build yt-dlp options for format query."""
        return {
            'noplaylist': True,
            'nocheckcertificate': True,
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
        }

    async def _extract_info_without_download(self, url: str, opts: dict) -> dict | None:
        """Extract video info without downloading."""
        with concurrent.futures.ThreadPoolExecutor() as pool, yt_dlp.YoutubeDL(opts) as ytdl:
            info_dict = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: ytdl.extract_info(url, download=False)
            )
        return info_dict  # type: ignore[no-any-return]

    def _process_format_info(self, info_dict: dict | None) -> list[dict]:
        """Process format information from info dict."""
        if not info_dict:
            return []

        formats = info_dict.get('formats', [])
        self._enrich_formats_with_metadata(formats, info_dict)
        return formats  # type: ignore[no-any-return]

    def _enrich_formats_with_metadata(self, formats: list[dict], info_dict: dict) -> None:
        """Enrich format dicts with video metadata."""
        for fmt in formats:
            fmt['title'] = info_dict.get('title', 'Unknown')
            fmt['duration'] = info_dict.get('duration', 0)
            fmt['thumbnail'] = info_dict.get('thumbnail')


async def get_youtube_formats(
    link: str,
    logger: logging.Logger = LOGGER,
) -> list[dict]:
    """
    Backward-compatible wrapper for YoutubeDownloader.get_formats().

    DEPRECATED: Use YoutubeDownloader.get_formats() instead.
    This function will be removed in a future version.

    Args:
        link: YouTube video URL
        logger: Logger instance (unused, kept for compatibility)

    Returns:
        List of format dictionaries with metadata, or empty list on error
    """
    downloader = YoutubeDownloader(download_dir='/tmp', logger=logger)
    return await downloader.get_formats(link)
