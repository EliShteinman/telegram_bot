"""
Unit tests for YoutubeDownloader orchestrator.

These tests verify download orchestration, component composition,
validation, error handling, and result creation with 100% coverage.
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from yt_dlp.utils import DownloadError

from bot.core.exceptions import InvalidURLError, ValidationError
from bot.services.downloaders.youtube.youtube_downloader import YoutubeDownloader


class TestYoutubeDownloader:
    """Test suite for YoutubeDownloader orchestrator."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for downloads."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def temp_file(self, temp_dir):
        """Create temporary file for successful downloads."""
        file_path = os.path.join(temp_dir, 'test.mp4')
        with open(file_path, 'w') as f:
            f.write('test content')
        yield file_path
        Path(file_path).unlink(missing_ok=True)

    @pytest.fixture
    def downloader(self, temp_dir):
        """Create downloader instance."""
        return YoutubeDownloader(download_dir=temp_dir, retries=3)

    @pytest.fixture
    def downloader_default_retries(self, temp_dir):
        """Create downloader with default retries from settings."""
        return YoutubeDownloader(download_dir=temp_dir)

    @pytest.fixture
    def mock_logger(self):
        """Create mock logger."""
        return Mock()

    def test_initialization_with_retries(self, temp_dir):
        """Test downloader initialization with explicit retries."""
        downloader = YoutubeDownloader(download_dir=temp_dir, retries=5)

        assert downloader._download_dir == temp_dir
        assert downloader._retries == 5
        assert downloader._options_builder is not None
        assert downloader._progress_tracker is not None
        assert downloader._metadata_extractor is not None
        assert downloader._format_query is not None

    def test_initialization_default_retries(self, downloader_default_retries):
        """Test downloader initialization with default retries."""
        assert downloader_default_retries._retries is not None

    def test_supports_valid_youtube_url(self, downloader):
        """Test supports with valid YouTube URL."""
        assert downloader.supports('https://youtube.com/watch?v=test') is True

    def test_supports_valid_youtu_be_url(self, downloader):
        """Test supports with valid youtu.be URL."""
        assert downloader.supports('https://youtu.be/test123') is True

    def test_supports_invalid_url(self, downloader):
        """Test supports with invalid URL."""
        assert downloader.supports('') is False

    def test_supports_non_youtube_url(self, downloader):
        """Test supports with non-YouTube URL."""
        assert downloader.supports('https://example.com/video') is False

    @pytest.mark.asyncio
    async def test_download_invalid_url(self, downloader, temp_dir):
        """Test download with invalid URL raises error."""
        with pytest.raises(InvalidURLError):
            await downloader.download('', temp_dir)

    @pytest.mark.asyncio
    async def test_download_empty_destination(self, downloader):
        """Test download with empty destination raises error."""
        with pytest.raises(ValidationError):
            await downloader.download('https://youtube.com/watch?v=test', '')

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.youtube_downloader.yt_dlp.YoutubeDL')
    @patch('bot.services.downloaders.youtube.youtube_downloader.uuid.uuid4')
    async def test_download_success_video(self, mock_uuid, mock_ytdl_class, downloader, temp_dir):
        """Test successful video download."""
        mock_uuid.return_value = Mock(hex='test123')

        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {
            'title': 'Test Video',
            'duration': 120,
        }
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        file_path = os.path.join(temp_dir, 'test123.mp4')
        with open(file_path, 'w') as f:
            f.write('video content')

        result = await downloader.download(
            'https://youtube.com/watch?v=test',
            temp_dir,
            audio_only=False,
            format_id='best',
        )

        assert result.success is True
        assert result.file_path == Path(file_path)
        assert result.display_name.endswith('.mp4')
        assert 'Test Video' in result.display_name

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.youtube_downloader.yt_dlp.YoutubeDL')
    @patch('bot.services.downloaders.youtube.youtube_downloader.uuid.uuid4')
    async def test_download_success_audio(self, mock_uuid, mock_ytdl_class, downloader, temp_dir):
        """Test successful audio download."""
        mock_uuid.return_value = Mock(hex='test456')

        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {
            'title': 'Test Audio',
            'duration': 180,
        }
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        file_path = os.path.join(temp_dir, 'test456.mp3')
        with open(file_path, 'w') as f:
            f.write('audio content')

        result = await downloader.download(
            'https://youtube.com/watch?v=test',
            temp_dir,
            audio_only=True,
            format_id='140',
        )

        assert result.success is True
        assert result.file_path == Path(file_path)
        assert result.display_name.endswith('.mp3')

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.youtube_downloader.yt_dlp.YoutubeDL')
    @patch('bot.services.downloaders.youtube.youtube_downloader.uuid.uuid4')
    async def test_download_with_progress_callback(
        self, mock_uuid, mock_ytdl_class, downloader, temp_dir
    ):
        """Test download with progress callback."""
        mock_uuid.return_value = Mock(hex='test789')
        callback = Mock()

        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {'title': 'Test'}
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        file_path = os.path.join(temp_dir, 'test789.mp4')
        with open(file_path, 'w') as f:
            f.write('content')

        result = await downloader.download(
            'https://youtube.com/watch?v=test', temp_dir, progress_callback=callback
        )

        assert result.success is True

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.youtube_downloader.yt_dlp.YoutubeDL')
    @patch('bot.services.downloaders.youtube.youtube_downloader.uuid.uuid4')
    async def test_download_file_not_found(self, mock_uuid, mock_ytdl_class, downloader, temp_dir):
        """Test download when file is not found after download."""
        mock_uuid.return_value = Mock(hex='missing')

        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {'title': 'Test'}
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        result = await downloader.download('https://youtube.com/watch?v=test', temp_dir)

        assert result.success is False
        assert 'Downloaded file not found' in result.error_message

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.youtube_downloader.yt_dlp.YoutubeDL')
    async def test_download_ytdlp_download_error(self, mock_ytdl_class, downloader, temp_dir):
        """Test download handles yt-dlp DownloadError."""
        mock_ytdl = Mock()
        mock_ytdl.extract_info.side_effect = DownloadError('Video unavailable')
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        result = await downloader.download('https://youtube.com/watch?v=test', temp_dir)

        assert result.success is False
        assert 'Video unavailable' in result.error_message

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.youtube_downloader.yt_dlp.YoutubeDL')
    async def test_download_generic_exception(self, mock_ytdl_class, downloader, temp_dir):
        """Test download handles generic exceptions."""
        mock_ytdl = Mock()
        mock_ytdl.extract_info.side_effect = Exception('Network error')
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        result = await downloader.download('https://youtube.com/watch?v=test', temp_dir)

        assert result.success is False
        assert 'Network error' in result.error_message

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.youtube_downloader.yt_dlp.YoutubeDL')
    async def test_download_creates_destination(self, mock_ytdl_class, temp_dir):
        """Test download creates destination directory if missing."""
        new_dir = os.path.join(temp_dir, 'new_downloads')
        downloader = YoutubeDownloader(download_dir=temp_dir)

        mock_ytdl = Mock()
        mock_ytdl.extract_info.side_effect = Exception('Test error')
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        result = await downloader.download('https://youtube.com/watch?v=test', new_dir)

        assert os.path.exists(new_dir)
        assert result.success is False

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.format_query.yt_dlp.YoutubeDL')
    async def test_get_formats(self, mock_ytdl_class, downloader):
        """Test get_formats delegates to format_query."""
        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {
            'formats': [{'format_id': '18', 'ext': 'mp4'}],
            'title': 'Test',
        }
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        formats = await downloader.get_formats('https://youtube.com/watch?v=test')

        assert len(formats) > 0

    def test_is_valid_url_valid(self, downloader):
        """Test _is_valid_url with valid URL."""
        assert downloader._is_valid_url('https://example.com') is True

    def test_is_valid_url_empty(self, downloader):
        """Test _is_valid_url with empty string."""
        assert downloader._is_valid_url('') is False

    def test_is_valid_url_none(self, downloader):
        """Test _is_valid_url with None."""
        assert downloader._is_valid_url(None) is False  # type: ignore

    def test_is_youtube_url_youtube(self, downloader):
        """Test _is_youtube_url with YouTube URL."""
        assert downloader._is_youtube_url('https://youtube.com/watch?v=test') is True

    def test_is_youtube_url_youtu_be(self, downloader):
        """Test _is_youtube_url with youtu.be URL."""
        assert downloader._is_youtube_url('https://youtu.be/test') is True

    def test_is_youtube_url_other(self, downloader):
        """Test _is_youtube_url with non-YouTube URL."""
        assert downloader._is_youtube_url('https://vimeo.com/test') is False

    def test_validate_inputs_invalid_url(self, downloader):
        """Test _validate_inputs with invalid URL."""
        with pytest.raises(InvalidURLError):
            downloader._validate_inputs('', '/tmp')

    def test_validate_inputs_empty_destination(self, downloader):
        """Test _validate_inputs with empty destination."""
        with pytest.raises(ValidationError):
            downloader._validate_inputs('https://youtube.com/watch?v=test', '')

    def test_validate_inputs_valid(self, downloader):
        """Test _validate_inputs with valid inputs."""
        downloader._validate_inputs('https://youtube.com/watch?v=test', '/tmp')

    def test_ensure_destination_exists_creates_directory(self, downloader, temp_dir):
        """Test _ensure_destination_exists creates directory."""
        new_dir = os.path.join(temp_dir, 'new_folder')

        downloader._ensure_destination_exists(new_dir)

        assert os.path.exists(new_dir)

    def test_ensure_destination_exists_already_exists(self, downloader, temp_dir):
        """Test _ensure_destination_exists with existing directory."""
        downloader._ensure_destination_exists(temp_dir)

        assert os.path.exists(temp_dir)

    def test_generate_uuid_filename_video(self, downloader):
        """Test _generate_uuid_filename for video."""
        filename = downloader._generate_uuid_filename(audio_only=False)

        assert filename.endswith('.mp4')
        assert len(filename) == 36

    def test_generate_uuid_filename_audio(self, downloader):
        """Test _generate_uuid_filename for audio."""
        filename = downloader._generate_uuid_filename(audio_only=True)

        assert filename.endswith('.mp3')
        assert len(filename) == 36

    def test_create_success_result(self, downloader, temp_file):
        """Test _create_success_result creates proper result."""
        result = downloader._create_success_result(temp_file, 'test.mp4', 'https://youtube.com')

        assert result.success is True
        assert result.file_path == Path(temp_file)
        assert result.file_size > 0
        assert result.download_source == 'https://youtube.com'
        assert result.display_name == 'test.mp4'

    def test_create_error_result(self, downloader, mock_logger):
        """Test _create_error_result creates proper result."""
        downloader._logger = mock_logger

        result = downloader._create_error_result('Download failed')

        assert result.success is False
        assert result.error_message == 'Download failed'
        mock_logger.error.assert_called_once_with('Download failed')
