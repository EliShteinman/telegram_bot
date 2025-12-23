"""
Unit tests for IDownloader protocol.

These tests verify that the protocol is correctly defined and that
implementations can be type-checked against it.
"""

from collections.abc import Callable
from pathlib import Path

import pytest

from bot.domain.models import DownloadResult
from bot.interfaces import IDownloader


class MockDownloader:
    """Mock implementation of IDownloader for testing."""

    def supports(self, url: str) -> bool:
        """Mock supports implementation - only handles example.com URLs."""
        return 'example.com' in url

    async def download(
        self,
        url: str,
        destination: str,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> DownloadResult:
        """Mock download implementation."""
        if progress_callback:
            progress_callback(100, 100)  # Simulate instant download

        # Create a temporary file to satisfy the DownloadResult validation
        dest_path = Path(destination)
        mock_file = dest_path / 'mock_download.txt'
        mock_file.parent.mkdir(parents=True, exist_ok=True)
        mock_file.write_text('mock content')

        return DownloadResult(
            success=True,
            file_path=mock_file,
            file_size=12,
            download_source=url,
        )


class TestIDownloader:
    """Test suite for IDownloader protocol."""

    def test_mock_implements_protocol(self):
        """Test that MockDownloader implements IDownloader protocol."""
        downloader: IDownloader = MockDownloader()

        # The fact that this type annotation works proves the protocol is satisfied
        assert downloader is not None

    def test_supports_signature(self):
        """Test that supports has correct signature."""
        downloader: IDownloader = MockDownloader()

        result = downloader.supports('https://example.com/file.pdf')

        assert isinstance(result, bool)
        assert result is True

    def test_supports_returns_false_for_unsupported_urls(self):
        """Test that supports correctly rejects unsupported URLs."""
        downloader: IDownloader = MockDownloader()

        result = downloader.supports('https://other-site.com/file.pdf')

        assert result is False

    @pytest.mark.asyncio
    async def test_download_signature(self, tmp_path):
        """Test that download has correct signature."""
        downloader: IDownloader = MockDownloader()

        result = await downloader.download(
            url='https://example.com/file.pdf', destination=str(tmp_path)
        )

        assert isinstance(result, DownloadResult)
        assert result.success is True
        assert result.file_path is not None

    @pytest.mark.asyncio
    async def test_download_with_progress_callback(self, tmp_path):
        """Test that download works with progress callback."""
        downloader: IDownloader = MockDownloader()
        progress_calls = []

        def callback(current: int, total: int):
            progress_calls.append((current, total))

        result = await downloader.download(
            url='https://example.com/file.pdf',
            destination=str(tmp_path),
            progress_callback=callback,
        )

        assert result is not None
        assert len(progress_calls) > 0  # Callback was invoked

    @pytest.mark.asyncio
    async def test_download_without_progress_callback(self, tmp_path):
        """Test that download works without progress callback."""
        downloader: IDownloader = MockDownloader()

        result = await downloader.download(
            url='https://example.com/file.pdf',
            destination=str(tmp_path),
            progress_callback=None,
        )

        assert result is not None
        assert result.success is True

    def test_protocol_structure(self):
        """Test that the protocol has the expected methods."""
        # Check that MockDownloader satisfies the protocol structurally
        mock = MockDownloader()
        assert hasattr(mock, 'supports')
        assert hasattr(mock, 'download')

    def test_strategy_pattern_usage(self):
        """Test that multiple downloaders can be used with strategy pattern."""
        downloaders: list[IDownloader] = [MockDownloader()]

        url = 'https://example.com/file.pdf'

        # Find appropriate downloader
        selected_downloader = None
        for downloader in downloaders:
            if downloader.supports(url):
                selected_downloader = downloader
                break

        assert selected_downloader is not None
        assert isinstance(selected_downloader, MockDownloader)
