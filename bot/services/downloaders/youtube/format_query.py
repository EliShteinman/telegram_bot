"""
YouTube Format Query - Retrieves available video formats.

This class handles querying YouTube for available formats without
downloading the video content.
"""

import asyncio
import concurrent.futures
import logging
from typing import Any, cast

import yt_dlp

from bot.services.downloaders.youtube.options_builder import YoutubeOptionsBuilder

LOGGER = logging.getLogger(__name__)


class YoutubeFormatQuery:
    """
    Queries YouTube for available video formats.

    Responsibility: Extract format information from YouTube videos
    without downloading content.

    Architecture:
        - Single Responsibility (format query only)
        - Dependency Injection (options_builder injected)
        - Uncle Bob Compliance (all methods ≤10 lines)
    """

    def __init__(
        self,
        options_builder: YoutubeOptionsBuilder,
        logger: logging.Logger = LOGGER,
    ) -> None:
        """
        Initialize format query.

        Args:
            options_builder: Builder for yt-dlp options
            logger: Logger instance
        """
        self._options_builder = options_builder
        self._logger = logger

    async def get_formats(self, url: str) -> list[dict]:
        """
        Retrieve available formats for a YouTube video.

        Args:
            url: YouTube video URL

        Returns:
            List of format dictionaries with metadata, or empty list on error
        """
        ytdl_opts = self._options_builder.build_format_query_options()

        try:
            info_dict = await self._extract_info_without_download(url, ytdl_opts)
            return self._process_format_info(info_dict)
        except Exception as e:
            self._logger.error(f'Error retrieving formats: {e}')
            return []

    async def _extract_info_without_download(self, url: str, opts: dict) -> dict | None:
        """Extract video info without downloading."""
        with concurrent.futures.ThreadPoolExecutor() as pool, yt_dlp.YoutubeDL(opts) as ytdl:
            info_dict = await asyncio.get_event_loop().run_in_executor(
                pool, lambda: ytdl.extract_info(url, download=False)
            )
        return cast(dict[str, Any] | None, info_dict)

    def _process_format_info(self, info_dict: dict | None) -> list[dict]:
        """Process format information from info dict."""
        if not info_dict:
            return []

        formats = info_dict.get('formats', [])
        self._enrich_formats_with_metadata(formats, info_dict)
        return cast(list[dict[str, Any]], formats)

    def _enrich_formats_with_metadata(self, formats: list[dict], info_dict: dict) -> None:
        """Enrich format dicts with video metadata."""
        for fmt in formats:
            fmt['title'] = info_dict.get('title', 'Unknown')
            fmt['duration'] = info_dict.get('duration', 0)
            fmt['thumbnail'] = info_dict.get('thumbnail')
