"""
Download services - Strategy Pattern implementations for file downloads.

This package contains all download strategy implementations (HTTP, YouTube, etc.)
and the DownloadManager that selects the appropriate strategy at runtime.

Architecture:
    - Each downloader implements the IDownloader protocol
    - DownloadManager iterates through downloaders and selects the first that supports the URL
    - All download logic is decoupled from presentation layer (Telegram handlers)

Example:
    ```python
    from bot.services.downloaders import DownloadManager, HttpDownloader, YoutubeDownloader

    manager = DownloadManager([
        HttpDownloader(),
        YoutubeDownloader(),
    ])

    result = await manager.download("https://example.com/file.pdf", "/tmp")
    if result.success:
        print(f"Downloaded to: {result.file_path}")
    ```
"""

from bot.services.downloaders.download_manager import DownloadManager
from bot.services.downloaders.http_downloader import HttpDownloader
from bot.services.downloaders.youtube_downloader import YoutubeDownloader

__all__ = [
    'DownloadManager',
    'HttpDownloader',
    'YoutubeDownloader',
]
