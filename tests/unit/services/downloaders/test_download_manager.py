"""
Unit tests for DownloadManager.

These tests verify strategy selection, download orchestration, error handling,
and validation with comprehensive mocking of downloader implementations.
"""

import logging
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest

from bot.core.messages import Messages
from bot.domain.models import DownloadResult
from bot.services.downloaders import DownloadManager


class TestDownloadManager:
    """Test suite for DownloadManager."""

    @pytest.fixture
    def temp_file(self):
        """Create a temporary file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.tmp') as f:
            f.write('Test content')
            temp_path = f.name

        yield Path(temp_path)

        Path(temp_path).unlink(missing_ok=True)

    @pytest.fixture
    def mock_downloader_youtube(self):
        """Create mock YouTube downloader."""
        downloader = Mock()
        downloader.__class__.__name__ = 'YoutubeDownloader'
        downloader.supports = Mock(
            side_effect=lambda url: 'youtube.com' in url or 'youtu.be' in url
        )
        downloader.download = AsyncMock()
        return downloader

    @pytest.fixture
    def mock_downloader_http(self):
        """Create mock HTTP downloader."""
        downloader = Mock()
        downloader.__class__.__name__ = 'HttpDownloader'
        downloader.supports = Mock(return_value=True)
        downloader.download = AsyncMock()
        return downloader

    @pytest.fixture
    def mock_logger(self):
        """Create mock logger."""
        return Mock(spec=logging.Logger)

    @pytest.fixture
    def manager_with_both_downloaders(self, mock_downloader_youtube, mock_downloader_http):
        """Create manager with YouTube and HTTP downloaders."""
        return DownloadManager([mock_downloader_youtube, mock_downloader_http])

    @pytest.fixture
    def manager_with_http_only(self, mock_downloader_http):
        """Create manager with HTTP downloader only."""
        return DownloadManager([mock_downloader_http])

    def test_initialization_success(self, mock_downloader_http, mock_logger):
        """Test successful manager initialization."""
        manager = DownloadManager([mock_downloader_http], logger=mock_logger)

        assert manager._downloaders == [mock_downloader_http]
        assert manager._logger == mock_logger

    def test_initialization_empty_list(self):
        """Test initialization with empty downloader list."""
        manager = DownloadManager([])

        assert manager._downloaders == []

    @pytest.mark.asyncio
    async def test_download_success_with_youtube(
        self, manager_with_both_downloaders, mock_downloader_youtube, temp_file
    ):
        """Test successful download with YouTube downloader."""
        mock_downloader_youtube.download.return_value = DownloadResult(
            success=True, file_path=temp_file
        )

        result = await manager_with_both_downloaders.download(
            url='https://youtube.com/watch?v=test',
            destination='/tmp',
        )

        assert result.success is True
        assert result.file_path == temp_file
        mock_downloader_youtube.download.assert_called_once()

    @pytest.mark.asyncio
    async def test_download_success_with_http(
        self, manager_with_both_downloaders, mock_downloader_http, temp_file
    ):
        """Test successful download with HTTP downloader."""
        mock_downloader_http.download.return_value = DownloadResult(
            success=True, file_path=temp_file
        )

        result = await manager_with_both_downloaders.download(
            url='https://example.com/file.pdf',
            destination='/tmp',
        )

        assert result.success is True
        assert result.file_path == temp_file
        mock_downloader_http.download.assert_called_once()

    @pytest.mark.asyncio
    async def test_download_youtube_takes_precedence(
        self,
        manager_with_both_downloaders,
        mock_downloader_youtube,
        mock_downloader_http,
        temp_file,
    ):
        """Test that YouTube downloader is selected before HTTP for YouTube URLs."""
        mock_downloader_youtube.download.return_value = DownloadResult(
            success=True, file_path=temp_file
        )

        result = await manager_with_both_downloaders.download(
            url='https://youtube.com/watch?v=test',
            destination='/tmp',
        )

        assert result.success is True
        mock_downloader_youtube.download.assert_called_once()
        mock_downloader_http.download.assert_not_called()

    @pytest.mark.asyncio
    async def test_download_with_progress_callback(
        self, manager_with_http_only, mock_downloader_http, temp_file
    ):
        """Test download with progress callback passed through."""
        mock_downloader_http.download.return_value = DownloadResult(
            success=True, file_path=temp_file
        )

        progress_calls = []

        def progress_callback(current, total):
            progress_calls.append((current, total))

        result = await manager_with_http_only.download(
            url='https://example.com/file.pdf',
            destination='/tmp',
            progress_callback=progress_callback,
        )

        assert result.success is True
        mock_downloader_http.download.assert_called_once_with(
            url='https://example.com/file.pdf',
            destination='/tmp',
            progress_callback=progress_callback,
        )

    @pytest.mark.asyncio
    async def test_download_with_kwargs(
        self, manager_with_http_only, mock_downloader_http, temp_file
    ):
        """Test download with additional kwargs passed through."""
        mock_downloader_http.download.return_value = DownloadResult(
            success=True, file_path=temp_file
        )

        result = await manager_with_http_only.download(
            url='https://example.com/audio.mp3',
            destination='/tmp',
            audio_only=True,
            format_id='best',
        )

        assert result.success is True
        mock_downloader_http.download.assert_called_once_with(
            url='https://example.com/audio.mp3',
            destination='/tmp',
            progress_callback=None,
            audio_only=True,
            format_id='best',
        )

    @pytest.mark.asyncio
    async def test_download_empty_url(self, manager_with_http_only):
        """Test download with empty URL raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            await manager_with_http_only.download(url='', destination='/tmp')

        assert 'URL must be a non-empty string' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_download_none_url(self, manager_with_http_only):
        """Test download with None URL raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            await manager_with_http_only.download(url=None, destination='/tmp')

        assert 'URL must be a non-empty string' in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_download_no_downloader_supports_url(self, manager_with_http_only):
        """Test download when no downloader supports URL."""
        mock_downloader = manager_with_http_only._downloaders[0]
        mock_downloader.supports = Mock(return_value=False)

        result = await manager_with_http_only.download(
            url='https://unsupported.com/file',
            destination='/tmp',
        )

        assert result.success is False
        assert (
            Messages.download_no_downloader_support('https://unsupported.com/file')
            in result.error_message
        )

    @pytest.mark.asyncio
    async def test_download_no_downloaders_available(self):
        """Test download with no downloaders in manager."""
        manager = DownloadManager([])

        result = await manager.download(
            url='https://example.com/file.pdf',
            destination='/tmp',
        )

        assert result.success is False
        assert result.error_message is not None
        assert (
            Messages.download_no_downloader_support('https://example.com/file.pdf')
            in result.error_message
        )

    @pytest.mark.asyncio
    async def test_download_downloader_raises_exception(
        self, manager_with_http_only, mock_downloader_http
    ):
        """Test download when downloader raises exception."""
        mock_downloader_http.download.side_effect = ConnectionError('Network error')

        result = await manager_with_http_only.download(
            url='https://example.com/file.pdf',
            destination='/tmp',
        )

        assert result.success is False
        assert Messages.download_failed_error('Network error') in result.error_message

    @pytest.mark.asyncio
    async def test_download_downloader_returns_failure(
        self, manager_with_http_only, mock_downloader_http
    ):
        """Test download when downloader returns failure result."""
        mock_downloader_http.download.return_value = DownloadResult(
            success=False, error_message='File not found'
        )

        result = await manager_with_http_only.download(
            url='https://example.com/file.pdf',
            destination='/tmp',
        )

        assert result.success is False
        assert result.error_message == 'File not found'

    @pytest.mark.asyncio
    async def test_download_supports_check_exception(self, manager_with_http_only, mock_logger):
        """Test that exceptions in supports() are caught and logged."""
        manager = DownloadManager([manager_with_http_only._downloaders[0]], logger=mock_logger)
        mock_downloader = manager._downloaders[0]
        with patch.object(mock_downloader, 'supports', side_effect=Exception('Supports check failed')):
            result = await manager.download(
                url='https://example.com/file.pdf',
                destination='/tmp',
            )

        assert result.success is False
        mock_logger.error.assert_called_once()
        assert 'Error checking support' in mock_logger.error.call_args[0][0]

    @pytest.mark.asyncio
    async def test_download_logs_selected_downloader(
        self, manager_with_http_only, mock_logger, temp_file
    ):
        """Test that selected downloader is logged."""
        manager = DownloadManager([manager_with_http_only._downloaders[0]], logger=mock_logger)
        mock_downloader = manager._downloaders[0]
        with patch.object(mock_downloader, 'download', new=AsyncMock(return_value=DownloadResult(success=True, file_path=temp_file))):
            await manager.download(
                url='https://example.com/file.pdf',
                destination='/tmp',
            )

        mock_logger.info.assert_called_once()
        assert 'Selected' in mock_logger.info.call_args[0][0]
        assert 'HttpDownloader' in mock_logger.info.call_args[0][0]

    @pytest.mark.asyncio
    async def test_download_logs_no_downloader_warning(self, manager_with_http_only, mock_logger):
        """Test that warning is logged when no downloader supports URL."""
        manager = DownloadManager([manager_with_http_only._downloaders[0]], logger=mock_logger)
        mock_downloader = manager._downloaders[0]
        with patch.object(mock_downloader, 'supports', return_value=False):
            await manager.download(
                url='https://unsupported.com/file',
                destination='/tmp',
            )

            mock_logger.warning.assert_called_once()
            assert 'No downloader supports URL' in mock_logger.warning.call_args[0][0]

    @pytest.mark.asyncio
    async def test_download_logs_exception_with_exc_info(self, manager_with_http_only, mock_logger):
        """Test that exceptions during download are logged with exc_info."""
        manager = DownloadManager([manager_with_http_only._downloaders[0]], logger=mock_logger)
        mock_downloader = manager._downloaders[0]
        with patch.object(mock_downloader, 'download', new=AsyncMock(side_effect=Exception('Download failed'))):
            await manager.download(
                url='https://example.com/file.pdf',
                destination='/tmp',
            )

            mock_logger.error.assert_called_once()
            assert mock_logger.error.call_args[1]['exc_info'] is True

    @pytest.mark.asyncio
    async def test_download_multiple_downloaders_fallback(self, temp_file):
        """Test that manager tries next downloader if first doesn't support URL."""
        first_downloader = Mock()
        first_downloader.__class__.__name__ = 'SpecializedDownloader'
        first_downloader.supports = Mock(return_value=False)
        first_downloader.download = AsyncMock()

        second_downloader = Mock()
        second_downloader.__class__.__name__ = 'GenericDownloader'
        second_downloader.supports = Mock(return_value=True)
        second_downloader.download = AsyncMock(
            return_value=DownloadResult(success=True, file_path=temp_file)
        )

        manager = DownloadManager([first_downloader, second_downloader])

        result = await manager.download(
            url='https://example.com/file.pdf',
            destination='/tmp',
        )

        assert result.success is True
        first_downloader.supports.assert_called_once()
        first_downloader.download.assert_not_called()
        second_downloader.supports.assert_called_once()
        second_downloader.download.assert_called_once()

    def test_validate_url_valid(self, manager_with_http_only):
        """Test URL validation with valid URL."""
        manager_with_http_only._validate_url('https://example.com/file.pdf')

    def test_validate_url_empty(self, manager_with_http_only):
        """Test URL validation with empty string."""
        with pytest.raises(ValueError) as exc_info:
            manager_with_http_only._validate_url('')

        assert 'URL must be a non-empty string' in str(exc_info.value)

    def test_validate_url_none(self, manager_with_http_only):
        """Test URL validation with None."""
        with pytest.raises(ValueError) as exc_info:
            manager_with_http_only._validate_url(None)

        assert 'URL must be a non-empty string' in str(exc_info.value)

    def test_select_downloader_finds_match(self, manager_with_both_downloaders):
        """Test downloader selection finds correct downloader."""
        downloader = manager_with_both_downloaders._select_downloader('https://youtube.com/watch')

        assert downloader is not None
        assert downloader.__class__.__name__ == 'YoutubeDownloader'

    def test_select_downloader_no_match(self, manager_with_http_only):
        """Test downloader selection when no match found."""
        mock_downloader = manager_with_http_only._downloaders[0]
        mock_downloader.supports = Mock(return_value=False)

        downloader = manager_with_http_only._select_downloader('https://unsupported.com/file')

        assert downloader is None

    def test_downloader_supports_success(self, manager_with_http_only):
        """Test checking if downloader supports URL."""
        mock_downloader = manager_with_http_only._downloaders[0]
        mock_downloader.supports = Mock(return_value=True)

        result = manager_with_http_only._downloader_supports(
            mock_downloader, 'https://example.com/file.pdf'
        )

        assert result is True
        mock_downloader.supports.assert_called_once_with('https://example.com/file.pdf')

    def test_downloader_supports_exception(self, manager_with_http_only, mock_logger):
        """Test that exception in supports() returns False."""
        manager = DownloadManager([manager_with_http_only._downloaders[0]], logger=mock_logger)
        mock_downloader = manager._downloaders[0]
        with patch.object(mock_downloader, 'supports', side_effect=Exception('Check failed')):
            result = manager._downloader_supports(mock_downloader, 'https://example.com/file.pdf')

            assert result is False

    def test_create_no_downloader_error(self, manager_with_http_only):
        """Test error result creation for unsupported URL."""
        result = manager_with_http_only._create_no_downloader_error('https://unsupported.com/file')

        assert result.success is False
        assert (
            Messages.download_no_downloader_support('https://unsupported.com/file')
            in result.error_message
        )

    def test_create_download_error(self, manager_with_http_only):
        """Test error result creation from exception."""
        error = ConnectionError('Network failure')

        result = manager_with_http_only._create_download_error(error)

        assert result.success is False
        assert Messages.download_failed_error('Network failure') in result.error_message
