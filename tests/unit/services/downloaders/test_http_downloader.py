"""
Unit tests for HttpDownloader.

These tests verify HTTP download functionality, fallback mechanisms,
validation, and error handling with comprehensive mocking.
"""

import os
import tempfile
from email.message import Message
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import pytest

from bot.core.exceptions import InvalidURLError, ValidationError
from bot.core.messages import Messages
from bot.services.downloaders import HttpDownloader


class TestHttpDownloader:
    """Test suite for HttpDownloader."""

    @pytest.fixture
    def downloader(self):
        """Create HttpDownloader with default settings."""
        return HttpDownloader(timeout=30)

    @pytest.fixture
    def mock_logger(self):
        """Create mock logger."""
        return Mock()

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def temp_file(self):
        """Create temporary file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write('Test content')
            temp_path = f.name

        yield Path(temp_path)

        Path(temp_path).unlink(missing_ok=True)

    def test_initialization_default_timeout(self):
        """Test initialization with default timeout from settings."""
        downloader = HttpDownloader()

        assert downloader._timeout > 0
        assert downloader._logger is not None

    def test_initialization_custom_timeout(self):
        """Test initialization with custom timeout."""
        downloader = HttpDownloader(timeout=60)

        assert downloader._timeout == 60

    def test_initialization_custom_logger(self, mock_logger):
        """Test initialization with custom logger."""
        downloader = HttpDownloader(logger=mock_logger)

        assert downloader._logger == mock_logger

    def test_supports_valid_http_url(self, downloader):
        """Test that HTTP URLs are supported."""
        assert downloader.supports('http://example.com/file.pdf') is True

    def test_supports_valid_https_url(self, downloader):
        """Test that HTTPS URLs are supported."""
        assert downloader.supports('https://example.com/file.pdf') is True

    def test_supports_ftp_url(self, downloader):
        """Test that FTP URLs are not supported."""
        assert downloader.supports('ftp://example.com/file.pdf') is False

    def test_supports_empty_url(self, downloader):
        """Test that empty URLs are not supported."""
        assert downloader.supports('') is False

    def test_supports_none_url(self, downloader):
        """Test that None URLs are not supported."""
        assert downloader.supports(None) is False

    def test_supports_invalid_url_type(self, downloader):
        """Test that non-string URLs are not supported."""
        assert downloader.supports(123) is False

    def test_is_valid_url_valid_string(self, downloader):
        """Test URL validation with valid string."""
        assert downloader._is_valid_url('https://example.com') is True

    def test_is_valid_url_empty_string(self, downloader):
        """Test URL validation with empty string."""
        assert downloader._is_valid_url('') is False

    def test_is_valid_url_none(self, downloader):
        """Test URL validation with None."""
        assert downloader._is_valid_url(None) is False

    def test_is_http_url_http(self, downloader):
        """Test HTTP URL detection for http://."""
        assert downloader._is_http_url('http://example.com') is True

    def test_is_http_url_https(self, downloader):
        """Test HTTP URL detection for https://."""
        assert downloader._is_http_url('https://example.com') is True

    def test_is_http_url_ftp(self, downloader):
        """Test HTTP URL detection rejects ftp://."""
        assert downloader._is_http_url('ftp://example.com') is False

    @pytest.mark.asyncio
    async def test_validate_inputs_invalid_url(self, downloader):
        """Test validation raises error for invalid URL."""
        with pytest.raises(InvalidURLError):
            downloader._validate_inputs('', '/tmp')

    @pytest.mark.asyncio
    async def test_validate_inputs_empty_destination(self, downloader):
        """Test validation raises error for empty destination."""
        with pytest.raises(ValidationError) as exc_info:
            downloader._validate_inputs('https://example.com/file.pdf', '')

        assert Messages.download_empty_destination() in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_inputs_valid(self, downloader):
        """Test validation passes for valid inputs."""
        downloader._validate_inputs('https://example.com/file.pdf', '/tmp')

    def test_extract_filename_simple(self, downloader):
        """Test filename extraction from simple URL."""
        filename = downloader._extract_filename('https://example.com/file.pdf')

        assert filename == 'file.pdf'

    def test_extract_filename_with_query_params(self, downloader):
        """Test filename extraction removes query parameters."""
        filename = downloader._extract_filename('https://example.com/file.pdf?download=true')

        assert filename == 'file.pdf'

    def test_extract_filename_no_filename(self, downloader):
        """Test filename extraction with URL without filename."""
        filename = downloader._extract_filename('https://example.com/')

        assert filename == 'downloaded_file'

    def test_extract_extension_simple(self, downloader):
        """Test extension extraction from simple URL."""
        extension = downloader._extract_extension('https://example.com/file.pdf')

        assert extension == 'pdf'

    def test_extract_extension_with_query_params(self, downloader):
        """Test extension extraction ignores query parameters."""
        extension = downloader._extract_extension('https://example.com/file.pdf?v=1')

        assert extension == 'pdf'

    def test_extract_extension_no_extension(self, downloader):
        """Test extension extraction defaults to 'bin' when no extension."""
        extension = downloader._extract_extension('https://example.com/file')

        assert extension == 'bin'

    def test_build_uuid_file_path(self, downloader, temp_dir):
        """Test UUID file path construction."""
        file_path = downloader._build_uuid_file_path('https://example.com/file.pdf', temp_dir)

        assert file_path.startswith(temp_dir)
        assert file_path.endswith('.pdf')
        assert len(os.path.basename(file_path)) > 10

    @patch('bot.services.downloaders.http_downloader.os.path.exists')
    @patch('bot.services.downloaders.http_downloader.os.makedirs')
    def test_ensure_destination_exists_creates_dir(
        self, mock_makedirs, mock_exists, downloader, mock_logger
    ):
        """Test that destination directory is created if missing."""
        mock_exists.return_value = False
        downloader._logger = mock_logger

        downloader._ensure_destination_exists('/tmp/test')

        mock_makedirs.assert_called_once_with('/tmp/test', exist_ok=True)
        mock_logger.debug.assert_called_once()

    @patch('bot.services.downloaders.http_downloader.os.path.exists')
    @patch('bot.services.downloaders.http_downloader.os.makedirs')
    def test_ensure_destination_exists_already_exists(self, mock_makedirs, mock_exists, downloader):
        """Test that destination directory is not created if exists."""
        mock_exists.return_value = True

        downloader._ensure_destination_exists('/tmp/test')

        mock_makedirs.assert_not_called()

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.http_downloader.SmartDL')
    @patch('bot.services.downloaders.http_downloader.os.path.exists')
    @patch('bot.services.downloaders.http_downloader.os.makedirs')
    @patch('bot.services.downloaders.http_downloader.os.path.getsize')
    async def test_download_success_with_smartdl(
        self, mock_getsize, mock_makedirs, mock_exists, mock_smartdl_class, downloader, temp_file
    ):
        """Test successful download using SmartDL."""
        mock_exists.return_value = True
        mock_getsize.return_value = 1024

        mock_dl = Mock()
        mock_dl.get_dest.return_value = str(temp_file)
        mock_dl.start.return_value = None
        mock_smartdl_class.return_value = mock_dl

        result = await downloader.download(
            url='https://example.com/file.pdf',
            destination=str(temp_file.parent),
        )

        assert result.success is True
        assert result.file_path == temp_file
        assert result.file_size == 1024
        assert result.download_source == 'https://example.com/file.pdf'
        assert result.display_name == 'file.pdf'

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.http_downloader.wget.download')
    @patch('bot.services.downloaders.http_downloader.SmartDL')
    @patch('bot.services.downloaders.http_downloader.os.path.exists')
    @patch('bot.services.downloaders.http_downloader.os.makedirs')
    @patch('bot.services.downloaders.http_downloader.os.path.getsize')
    @patch('bot.services.downloaders.http_downloader.os.rename')
    async def test_download_fallback_to_wget(
        self,
        mock_rename,
        mock_getsize,
        mock_makedirs,
        mock_exists,
        mock_smartdl_class,
        mock_wget,
        downloader,
        temp_file,
    ):
        """Test download falls back to wget when SmartDL fails."""
        mock_exists.return_value = True
        mock_getsize.return_value = 2048

        mock_smartdl_class.side_effect = Exception('SmartDL failed')
        mock_wget.return_value = 'downloaded_file.pdf'

        result = await downloader.download(
            url='https://example.com/file.pdf',
            destination=str(temp_file.parent),
        )

        assert result.success is True
        mock_wget.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.http_downloader.SmartDL')
    @patch('bot.services.downloaders.http_downloader.os.path.exists')
    @patch('bot.services.downloaders.http_downloader.os.makedirs')
    async def test_download_with_progress_callback(
        self, mock_makedirs, mock_exists, mock_smartdl_class, downloader, temp_file
    ):
        """Test download with progress callback."""
        mock_exists.return_value = True

        mock_dl = Mock()
        mock_dl.get_dest.return_value = str(temp_file)
        mock_dl.start.return_value = None
        mock_dl.add_progress_hook = Mock()
        mock_smartdl_class.return_value = mock_dl

        progress_calls = []

        def progress_callback(current, total):
            progress_calls.append((current, total))

        with patch('bot.services.downloaders.http_downloader.os.path.getsize', return_value=512):
            result = await downloader.download(
                url='https://example.com/file.pdf',
                destination=str(temp_file.parent),
                progress_callback=progress_callback,
            )

        assert result.success is True
        mock_dl.add_progress_hook.assert_called_once()

    @pytest.mark.asyncio
    async def test_invoke_callback_success(self, downloader):
        """Test successful progress callback invocation."""
        calls = []

        def callback(current, total):
            calls.append((current, total))

        await downloader._invoke_callback(callback, 50, 100)

        assert calls == [(50, 100)]

    @pytest.mark.asyncio
    async def test_invoke_callback_exception(self, downloader, mock_logger):
        """Test progress callback exception is caught."""
        downloader._logger = mock_logger

        def bad_callback(current, total):
            raise Exception('Callback failed')

        await downloader._invoke_callback(bad_callback, 50, 100)

        mock_logger.warning.assert_called_once()

    def test_create_progress_hook(self, downloader):
        """Test progress hook creation."""
        callback = Mock()
        hook = downloader._create_progress_hook(callback)

        assert callable(hook)

    def test_create_smartdl(self, downloader):
        """Test SmartDL instance creation."""
        with patch('bot.services.downloaders.http_downloader.SmartDL') as mock_smartdl_class:
            mock_dl = Mock()
            mock_smartdl_class.return_value = mock_dl

            result = downloader._create_smartdl('https://example.com/file.pdf', '/tmp/file.pdf')

            assert result == mock_dl
            mock_smartdl_class.assert_called_once_with(
                'https://example.com/file.pdf',
                '/tmp/file.pdf',
                progress_bar=False,
                timeout=30,
            )

    def test_attach_progress_hook_with_callback(self, downloader):
        """Test progress hook attachment when callback provided."""
        mock_dl = Mock()
        mock_dl.add_progress_hook = Mock()
        callback = Mock()

        downloader._attach_progress_hook(mock_dl, callback)

        mock_dl.add_progress_hook.assert_called_once()

    def test_attach_progress_hook_without_callback(self, downloader):
        """Test progress hook not attached when no callback."""
        mock_dl = Mock()
        mock_dl.add_progress_hook = Mock()

        downloader._attach_progress_hook(mock_dl, None)

        mock_dl.add_progress_hook.assert_not_called()

    def test_create_success_result(self, downloader, temp_file):
        """Test successful result creation."""
        with patch('bot.services.downloaders.http_downloader.os.path.getsize', return_value=2048):
            result = downloader._create_success_result(
                str(temp_file), 'test.pdf', 'https://example.com/test.pdf'
            )

        assert result.success is True
        assert result.file_path == temp_file
        assert result.file_size == 2048
        assert result.download_source == 'https://example.com/test.pdf'
        assert result.display_name == 'test.pdf'

    def test_create_error_result(self, downloader):
        """Test error result creation."""
        result = downloader._create_error_result('Download failed')

        assert result.success is False
        assert result.error_message == 'Download failed'

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.http_downloader.wget.download')
    @patch('bot.services.downloaders.http_downloader.os.path.getsize')
    @patch('bot.services.downloaders.http_downloader.os.rename')
    async def test_download_with_wget_success(
        self, mock_rename, mock_getsize, mock_wget, downloader, temp_file
    ):
        """Test successful wget download."""
        mock_wget.return_value = 'file.pdf'
        mock_getsize.return_value = 1024

        result = await downloader._download_with_wget(
            url='https://example.com/file.pdf',
            file_path=str(temp_file),
            display_name='file.pdf',
        )

        assert result.success is True
        mock_wget.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.http_downloader.wget.download')
    async def test_download_with_wget_http_error(self, mock_wget, downloader, temp_file):
        """Test wget download handles HTTP errors."""
        mock_response = Mock()
        mock_response.code = 404
        headers = Message()
        mock_wget.side_effect = HTTPError(
            'https://example.com/file.pdf', 404, 'Not Found', headers, None
        )

        result = await downloader._download_with_wget(
            url='https://example.com/file.pdf',
            file_path=str(temp_file),
            display_name='file.pdf',
        )

        assert result.success is False
        assert 'HTTP error' in result.error_message

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.http_downloader.wget.download')
    async def test_download_with_wget_generic_error(self, mock_wget, downloader, temp_file):
        """Test wget download handles generic exceptions."""
        mock_wget.side_effect = Exception('Network error')

        result = await downloader._download_with_wget(
            url='https://example.com/file.pdf',
            file_path=str(temp_file),
            display_name='file.pdf',
        )

        assert result.success is False
        assert Messages.download_failed_error('Network error') in result.error_message
