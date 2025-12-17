"""
IDownloader protocol - Contract for file download strategies.

This protocol defines the interface that all download strategies (HTTP, YouTube,
Telegram, etc.) must implement. It enables the Strategy Pattern for downloads.
"""

from collections.abc import Callable
from typing import Protocol

from bot.domain.models import DownloadResult


class IDownloader(Protocol):
    """
    Protocol for file download strategies.

    This protocol defines the interface that all download implementations must
    provide. Each downloader is responsible for:
    1. Determining if it can handle a given URL (supports)
    2. Downloading from that source (download)

    The Strategy Pattern allows the application to select the appropriate
    downloader at runtime based on the URL, without tight coupling.

    Example Implementation:
        ```python
        class YoutubeDownloader:
            def supports(self, url: str) -> bool:
                return 'youtube.com' in url or 'youtu.be' in url

            async def download(
                self,
                url: str,
                destination: str,
                progress_callback: Callable[[int, int], None] | None = None
            ) -> DownloadResult:
                # Use yt-dlp to download
                ...
        ```

    Usage with Strategy Pattern:
        ```python
        downloaders = [HttpDownloader(), YoutubeDownloader(), TelegramDownloader()]

        for downloader in downloaders:
            if downloader.supports(url):
                result = await downloader.download(url, "/tmp")
                break
        ```

    Note:
        This is a Protocol (structural subtyping). Classes don't need to
        explicitly inherit; they just need matching method signatures.
    """

    def supports(self, url: str) -> bool:
        """
        Check if this downloader can handle the given URL.

        This method is called by the DownloadManager to select the appropriate
        strategy for a given URL. Each downloader should return True only for
        URLs it can reliably download from.

        Args:
            url: The URL to check

        Returns:
            True if this downloader can handle the URL, False otherwise

        Example:
            ```python
            youtube_dl = YoutubeDownloader()
            assert youtube_dl.supports("https://youtube.com/watch?v=...") is True
            assert youtube_dl.supports("https://example.com/file.pdf") is False
            ```
        """
        ...

    async def download(
        self,
        url: str,
        destination: str,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> DownloadResult:
        """
        Download a file from the source URL to the local filesystem.

        Args:
            url: The URL to download from
            destination: Directory path where the file should be saved
            progress_callback: Optional callback for progress updates.
                Called with (bytes_downloaded, total_bytes) during download.

        Returns:
            DownloadResult indicating success/failure with file metadata

        Raises:
            ValueError: If URL is invalid or destination doesn't exist
            ConnectionError: If network request fails
            TimeoutError: If download takes too long

        Example:
            ```python
            downloader = HttpDownloader()
            result = await downloader.download(
                url="https://example.com/file.pdf",
                destination="/tmp",
                progress_callback=lambda current, total: print(f"{current}/{total}")
            )

            if result.success:
                print(f"Downloaded to: {result.file_path}")
            else:
                print(f"Error: {result.error_message}")
            ```
        """
        ...
