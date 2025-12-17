"""
YouTube Downloader - Downloads videos/audio from YouTube and supported platforms.

This downloader handles YouTube downloads using yt-dlp with support for
format selection, audio extraction, and progress tracking.
"""

import asyncio
import concurrent.futures
import glob
import logging
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yt_dlp
from yt_dlp.utils import DownloadError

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
        retries: int = 3,
        logger: logging.Logger = LOGGER,
    ) -> None:
        """
        Initialize YouTube downloader.

        Args:
            download_dir: Directory for downloads
            retries: Number of retry attempts (default: 3)
            logger: Logger instance for logging
        """
        self._download_dir = download_dir
        self._retries = retries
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

        try:
            return await self._execute_download(url, audio_only, format_id, progress_callback)
        except DownloadError as e:
            return self._create_error_result(f'Download error: {e}')
        except Exception as e:
            return self._create_error_result(f'Unexpected error: {e}')
        finally:
            self._cleanup_progress_tracker()

    # ========== VALIDATION ==========

    def _validate_inputs(self, url: str, destination: str) -> None:
        """Validate download inputs."""
        if not self._is_valid_url(url):
            raise ValueError(f'Invalid URL: {url}')
        if not destination:
            raise ValueError('Destination path cannot be empty')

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
        audio_only: bool,
        format_id: str,
        progress_hook: Callable,
    ) -> dict:
        """Build yt-dlp options dict."""
        base_opts = self._get_base_options(progress_hook)
        format_opts = self._get_format_options(audio_only, format_id)
        return {**base_opts, **format_opts}

    def _get_base_options(self, progress_hook: Callable) -> dict:
        """Get base yt-dlp options."""
        return {
            'outtmpl': os.path.join(self._download_dir, '%(title).150s.%(ext)s'),
            'noplaylist': True,
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [progress_hook],
            'retries': self._retries,
            'fragment_retries': 10,
            'continuedl': True,
        }

    def _get_format_options(self, audio_only: bool, format_id: str) -> dict:
        """Get format-specific yt-dlp options."""
        if audio_only:
            return self._get_audio_options(format_id)
        return self._get_video_options(format_id)

    def _get_audio_options(self, format_id: str) -> dict:
        """Get audio download options."""
        return {
            'format': format_id if format_id != 'best' else 'bestaudio[ext=m4a]/bestaudio',
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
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
        audio_only: bool,
        format_id: str,
        progress_callback: Callable[[int, int], None] | None,
    ) -> DownloadResult:
        """Execute yt-dlp download."""
        self._logger.info(f'Downloading from YouTube: {url}')

        progress_hook = self._create_progress_hook(progress_callback)
        ytdl_opts = self._build_ytdl_options(audio_only, format_id, progress_hook)

        metadata = await self._download_with_ytdlp(url, ytdl_opts)

        return await self._find_downloaded_file(metadata, audio_only, url)

    async def _download_with_ytdlp(self, url: str, opts: dict) -> dict:
        """Execute yt-dlp download in thread pool."""
        with concurrent.futures.ThreadPoolExecutor() as pool, yt_dlp.YoutubeDL(opts) as ytdl:
            metadata = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: ytdl.extract_info(url, download=True)
            )
        return metadata  # type: ignore[no-any-return]

    # ========== FILE DISCOVERY ==========

    async def _find_downloaded_file(
        self,
        metadata: dict,
        audio_only: bool,
        url: str,
    ) -> DownloadResult:
        """Find downloaded file from metadata."""
        self._logger.info('Download complete, searching for file')

        if not metadata:
            return self._create_error_result('No metadata returned from yt-dlp')

        file_path = self._search_for_file(metadata, audio_only)

        if file_path:
            return self._create_success_result(file_path, url)
        return self._create_error_result('Downloaded file not found')

    def _search_for_file(self, metadata: dict, audio_only: bool) -> str | None:
        """Search for downloaded file using metadata."""
        if 'entries' in metadata and metadata['entries']:
            return self._find_playlist_file(metadata['entries'], audio_only)
        return self._find_single_file(metadata, audio_only)

    def _find_playlist_file(
        self,
        entries: list[dict],
        audio_only: bool,
    ) -> str | None:
        """Find file from playlist entries."""
        for entry in entries:
            if entry:
                file_path = self._find_single_file(entry, audio_only)
                if file_path:
                    return file_path
        return self._find_newest_file()

    def _find_single_file(self, metadata: dict, audio_only: bool) -> str | None:
        """Find file from single video metadata."""
        title = safe_filename(metadata.get('title', 'video'))
        extension = 'mp3' if audio_only else 'mp4'
        expected_path = os.path.join(self._download_dir, f'{title}.{extension}')

        file_path = self._find_matching_file(expected_path)
        if not file_path:
            file_path = self._find_newest_file()

        return file_path

    def _find_matching_file(self, expected_path: str) -> str | None:
        """Find file matching expected path pattern."""
        pattern = f'{os.path.splitext(expected_path)[0]}.*'
        matching_files = glob.glob(pattern)

        if matching_files:
            self._logger.info(f'Found file: {matching_files[0]}')
            return matching_files[0]
        return None

    def _find_newest_file(self) -> str | None:
        """Find newest file in download directory."""
        all_files = glob.glob(os.path.join(self._download_dir, '*'))
        if all_files:
            newest = max(all_files, key=os.path.getctime)
            self._logger.info(f'Found newest file: {newest}')
            return newest
        return None

    # ========== RESULT CREATION ==========

    def _create_success_result(self, file_path: str, url: str) -> DownloadResult:
        """Create successful DownloadResult."""
        return DownloadResult(
            success=True,
            file_path=Path(file_path),
            file_size=os.path.getsize(file_path),
            download_source=url,
        )

    def _create_error_result(self, error_message: str) -> DownloadResult:
        """Create failed DownloadResult."""
        self._logger.error(error_message)
        return DownloadResult(
            success=False,
            error_message=error_message,
        )


async def get_youtube_formats(
    link: str,
    logger: logging.Logger = LOGGER,
) -> list[dict]:
    """
    Retrieve available formats for a YouTube video without downloading.

    This utility function extracts format information from YouTube videos,
    useful for presenting format selection UI to users.

    Args:
        link: YouTube video URL
        logger: Logger instance

    Returns:
        List of format dictionaries with metadata, or empty list on error

    Example:
        ```python
        formats = await get_youtube_formats("https://youtube.com/watch?v=...")
        for fmt in formats:
            print(f"{fmt['format_id']}: {fmt['ext']} - {fmt.get('resolution', 'audio')}")
        ```
    """
    ytdl_opts = {
        'noplaylist': True,
        'nocheckcertificate': True,
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
    }

    try:
        with concurrent.futures.ThreadPoolExecutor() as pool, yt_dlp.YoutubeDL(ytdl_opts) as ytdl:
            info_dict = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: ytdl.extract_info(link, download=False)
            )

            if info_dict:
                formats = info_dict.get('formats', [])
                _enrich_formats(formats, info_dict)
                return formats  # type: ignore[no-any-return]
            return []

    except Exception as e:
        logger.error(f'Error retrieving formats: {e}')
        return []


def _enrich_formats(formats: list[dict], info_dict: dict) -> None:
    """Enrich format dicts with video metadata."""
    for fmt in formats:
        fmt['title'] = info_dict.get('title', 'Unknown')
        fmt['duration'] = info_dict.get('duration', 0)
        fmt['thumbnail'] = info_dict.get('thumbnail')
