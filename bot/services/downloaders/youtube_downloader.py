"""
YouTube Downloader - Backward compatibility wrapper.

DEPRECATED: Import from bot.services.downloaders.youtube instead.
This module will be removed in a future version.
"""

import logging

from bot.services.downloaders.youtube import YoutubeDownloader

LOGGER = logging.getLogger(__name__)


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


__all__ = ['YoutubeDownloader', 'get_youtube_formats']
