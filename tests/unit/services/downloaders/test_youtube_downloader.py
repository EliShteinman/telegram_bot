"""
Unit tests for YoutubeDownloader.

These tests verify YouTube download functionality, format selection,
progress tracking, and error handling with comprehensive mocking.
"""

import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from yt_dlp.utils import DownloadError

from bot.core.exceptions import InvalidURLError, ValidationError
from bot.core.messages import Messages
from bot.services.downloaders import YoutubeDownloader


class TestYoutubeDownloader:
    """Test suite for YoutubeDownloader."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def downloader(self, temp_dir):
        """Create YoutubeDownloader with temporary directory."""
        return YoutubeDownloader(download_dir=temp_dir, retries=3)

    @pytest.fixture
    def mock_logger(self):
        """Create mock logger."""
        return Mock()

    @pytest.fixture
    def temp_file(self, temp_dir):
        """Create temporary file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.mp4', dir=temp_dir) as f:
            f.write('Test video content')
            temp_path = f.name

        yield Path(temp_path)

        Path(temp_path).unlink(missing_ok=True)

    def test_initialization_default_retries(self, temp_dir):
        """Test initialization with default retries from settings."""
        downloader = YoutubeDownloader(download_dir=temp_dir)

        assert downloader._download_dir == temp_dir
        assert downloader._retries > 0
        assert downloader._logger is not None

    def test_initialization_custom_retries(self, temp_dir):
        """Test initialization with custom retries."""
        downloader = YoutubeDownloader(download_dir=temp_dir, retries=5)

        assert downloader._retries == 5

    def test_initialization_custom_logger(self, temp_dir, mock_logger):
        """Test initialization with custom logger."""
        downloader = YoutubeDownloader(download_dir=temp_dir, logger=mock_logger)

        assert downloader._logger == mock_logger

    def test_supports_youtube_com_url(self, downloader):
        """Test that youtube.com URLs are supported."""
        assert downloader.supports('https://youtube.com/watch?v=test') is True

    def test_supports_youtu_be_url(self, downloader):
        """Test that youtu.be URLs are supported."""
        assert downloader.supports('https://youtu.be/test') is True

    def test_supports_non_youtube_url(self, downloader):
        """Test that non-YouTube URLs are not supported."""
        assert downloader.supports('https://example.com/video.mp4') is False

    def test_supports_empty_url(self, downloader):
        """Test that empty URLs are not supported."""
        assert downloader.supports('') is False

    def test_supports_none_url(self, downloader):
        """Test that None URLs are not supported."""
        assert downloader.supports(None) is False  # type: ignore

    def test_is_valid_url_valid_string(self, downloader):
        """Test URL validation with valid string."""
        assert downloader._is_valid_url('https://youtube.com/watch?v=test') is True

    def test_is_valid_url_empty_string(self, downloader):
        """Test URL validation with empty string."""
        assert downloader._is_valid_url('') is False

    def test_is_valid_url_none(self, downloader):
        """Test URL validation with None."""
        assert downloader._is_valid_url(None) is False  # type: ignore

    def test_is_youtube_url_youtube_com(self, downloader):
        """Test YouTube URL detection for youtube.com."""
        assert downloader._is_youtube_url('https://youtube.com/watch?v=test') is True

    def test_is_youtube_url_youtu_be(self, downloader):
        """Test YouTube URL detection for youtu.be."""
        assert downloader._is_youtube_url('https://youtu.be/test') is True

    def test_is_youtube_url_non_youtube(self, downloader):
        """Test YouTube URL detection rejects non-YouTube URLs."""
        assert downloader._is_youtube_url('https://vimeo.com/12345') is False

    def test_validate_inputs_invalid_url(self, downloader):
        """Test validation raises error for invalid URL."""
        with pytest.raises(InvalidURLError):
            downloader._validate_inputs('', '/tmp')

    def test_validate_inputs_empty_destination(self, downloader):
        """Test validation raises error for empty destination."""
        with pytest.raises(ValidationError) as exc_info:
            downloader._validate_inputs('https://youtube.com/watch?v=test', '')

        assert Messages.DOWNLOAD_EMPTY_DESTINATION in str(exc_info.value)

    def test_validate_inputs_valid(self, downloader):
        """Test validation passes for valid inputs."""
        downloader._validate_inputs('https://youtube.com/watch?v=test', '/tmp')

    def test_generate_uuid_filename_video(self, downloader):
        """Test UUID filename generation for video."""
        filename = downloader._generate_uuid_filename(audio_only=False)

        assert filename.endswith('.mp4')
        assert len(filename) > 10

    def test_generate_uuid_filename_audio(self, downloader):
        """Test UUID filename generation for audio."""
        filename = downloader._generate_uuid_filename(audio_only=True)

        assert filename.endswith('.mp3')
        assert len(filename) > 10

    @patch('bot.services.downloaders.youtube_downloader.os.path.exists')
    @patch('bot.services.downloaders.youtube_downloader.os.makedirs')
    def test_ensure_destination_exists_creates_dir(
        self, mock_makedirs, mock_exists, downloader, mock_logger
    ):
        """Test that destination directory is created if missing."""
        mock_exists.return_value = False
        downloader._logger = mock_logger

        downloader._ensure_destination_exists('/tmp/test')

        mock_makedirs.assert_called_once_with('/tmp/test', exist_ok=True)
        mock_logger.debug.assert_called_once()

    @patch('bot.services.downloaders.youtube_downloader.os.path.exists')
    @patch('bot.services.downloaders.youtube_downloader.os.makedirs')
    def test_ensure_destination_exists_already_exists(self, mock_makedirs, mock_exists, downloader):
        """Test that destination directory is not created if exists."""
        mock_exists.return_value = True

        downloader._ensure_destination_exists('/tmp/test')

        mock_makedirs.assert_not_called()

    def test_initialize_progress_tracker(self, downloader):
        """Test progress tracker initialization."""
        downloader._initialize_progress_tracker()

        assert downloader._progress_tracker['percent'] == 0
        assert downloader._progress_tracker['needs_update'] is False
        assert 'last_update' in downloader._progress_tracker

    def test_cleanup_progress_tracker(self, downloader):
        """Test progress tracker cleanup."""
        downloader._initialize_progress_tracker()
        downloader._cleanup_progress_tracker()

        assert downloader._stop_event.is_set()

    def test_extract_progress_values(self, downloader):
        """Test progress value extraction from dict."""
        progress_dict = {'downloaded_bytes': 1000, 'total_bytes': 5000}

        current, total = downloader._extract_progress_values(progress_dict)

        assert current == 1000
        assert total == 5000

    def test_extract_progress_values_with_estimate(self, downloader):
        """Test progress value extraction uses estimate when total_bytes missing."""
        progress_dict = {'downloaded_bytes': 1000, 'total_bytes_estimate': 5000}

        current, total = downloader._extract_progress_values(progress_dict)

        assert current == 1000
        assert total == 5000

    def test_invoke_callback_safely_success(self, downloader):
        """Test successful callback invocation."""
        calls = []

        def callback(current, total):
            calls.append((current, total))

        downloader._invoke_callback_safely(callback, 50, 100)

        assert calls == [(50, 100)]

    def test_invoke_callback_safely_exception(self, downloader, mock_logger):
        """Test callback exception is caught and logged."""
        downloader._logger = mock_logger

        def bad_callback(current, total):
            raise Exception('Callback failed')

        downloader._invoke_callback_safely(bad_callback, 50, 100)

        mock_logger.warning.assert_called_once()

    def test_create_progress_hook(self, downloader):
        """Test progress hook creation."""
        callback = Mock()
        hook = downloader._create_progress_hook(callback)

        assert callable(hook)

    def test_update_progress_with_callback(self, downloader):
        """Test progress update with callback."""
        calls = []

        def callback(current, total):
            calls.append((current, total))

        progress_dict = {
            'status': 'downloading',
            'downloaded_bytes': 1000,
            'total_bytes': 5000,
        }

        downloader._update_progress(progress_dict, callback)

        assert len(calls) == 1

    def test_get_file_extension_video(self, downloader):
        """Test file extension for video."""
        extension = downloader._get_file_extension(audio_only=False)

        assert extension == '.mp4'

    def test_get_file_extension_audio(self, downloader):
        """Test file extension for audio."""
        extension = downloader._get_file_extension(audio_only=True)

        assert extension == '.mp3'

    def test_extract_raw_title_simple(self, downloader):
        """Test title extraction from metadata."""
        metadata = {'title': 'Test Video'}

        title = downloader._extract_raw_title(metadata)

        assert title == 'Test Video'

    def test_extract_raw_title_empty_metadata(self, downloader):
        """Test title extraction with empty metadata."""
        title = downloader._extract_raw_title({})

        assert title == 'video'

    def test_extract_raw_title_none_metadata(self, downloader):
        """Test title extraction with None metadata."""
        title = downloader._extract_raw_title(None)  # type: ignore

        assert title == 'video'

    def test_extract_raw_title_playlist(self, downloader):
        """Test title extraction from playlist metadata."""
        metadata = {'entries': [{'title': 'First Video'}], 'title': 'Playlist'}

        title = downloader._extract_raw_title(metadata)

        assert title == 'First Video'

    def test_is_playlist_metadata_true(self, downloader):
        """Test playlist metadata detection."""
        metadata = {'entries': [{'title': 'Video'}]}

        assert downloader._is_playlist_metadata(metadata) is True

    def test_is_playlist_metadata_false(self, downloader):
        """Test non-playlist metadata detection."""
        metadata = {'title': 'Video'}

        assert downloader._is_playlist_metadata(metadata) is False

    def test_get_playlist_title(self, downloader):
        """Test playlist title extraction."""
        metadata = {'entries': [{'title': 'First Video'}]}

        title = downloader._get_playlist_title(metadata)

        assert title == 'First Video'

    def test_format_display_name_video(self, downloader):
        """Test display name formatting for video."""
        display_name = downloader._format_display_name('Test Video', audio_only=False)

        assert display_name.endswith('.mp4')
        assert 'Test Video' in display_name

    def test_format_display_name_audio(self, downloader):
        """Test display name formatting for audio."""
        display_name = downloader._format_display_name('Test Audio', audio_only=True)

        assert display_name.endswith('.mp3')
        assert 'Test Audio' in display_name

    def test_build_format_query_options(self, downloader):
        """Test format query options building."""
        opts = downloader._build_format_query_options()

        assert opts['noplaylist'] is True
        assert opts['nocheckcertificate'] is True
        assert opts['skip_download'] is True

    def test_process_format_info_with_formats(self, downloader):
        """Test format info processing with valid data."""
        info_dict = {
            'formats': [{'format_id': '18', 'ext': 'mp4'}],
            'title': 'Test Video',
            'duration': 120,
        }

        formats = downloader._process_format_info(info_dict)

        assert len(formats) == 1
        assert formats[0]['title'] == 'Test Video'

    def test_process_format_info_none(self, downloader):
        """Test format info processing with None."""
        formats = downloader._process_format_info(None)

        assert formats == []

    def test_enrich_formats_with_metadata(self, downloader):
        """Test format enrichment with metadata."""
        formats = [{'format_id': '18'}]
        info_dict = {'title': 'Test Video', 'duration': 120, 'thumbnail': 'https://...'}

        downloader._enrich_formats_with_metadata(formats, info_dict)

        assert formats[0]['title'] == 'Test Video'
        assert formats[0]['duration'] == 120
        assert formats[0]['thumbnail'] == 'https://...'

    def test_get_audio_options(self, downloader):
        """Test audio download options."""
        opts = downloader._get_audio_options('best')

        assert 'postprocessors' in opts
        assert opts['postprocessors'][0]['key'] == 'FFmpegExtractAudio'
        assert opts['postprocessors'][0]['preferredcodec'] == 'mp3'

    def test_get_video_options_best(self, downloader):
        """Test video download options with best format."""
        opts = downloader._get_video_options('best')

        assert 'format' in opts
        assert opts['merge_output_format'] == 'mp4'

    def test_get_video_options_specific(self, downloader):
        """Test video download options with specific format."""
        opts = downloader._get_video_options('18')

        assert opts['format'] == '18'
        assert opts['merge_output_format'] == 'mp4'

    def test_get_format_options_audio(self, downloader):
        """Test format options for audio."""
        opts = downloader._get_format_options(audio_only=True, format_id='best')

        assert 'postprocessors' in opts

    def test_get_format_options_video(self, downloader):
        """Test format options for video."""
        opts = downloader._get_format_options(audio_only=False, format_id='best')

        assert 'format' in opts
        assert opts['merge_output_format'] == 'mp4'

    def test_create_success_result(self, downloader, temp_file):
        """Test successful result creation."""
        with patch(
            'bot.services.downloaders.youtube_downloader.os.path.getsize', return_value=2048
        ):
            result = downloader._create_success_result(
                str(temp_file), 'test.mp4', 'https://youtube.com/watch?v=test'
            )

        assert result.success is True
        assert result.file_path == temp_file
        assert result.file_size == 2048
        assert result.download_source == 'https://youtube.com/watch?v=test'
        assert result.display_name == 'test.mp4'

    def test_create_error_result(self, downloader, mock_logger):
        """Test error result creation."""
        downloader._logger = mock_logger
        result = downloader._create_error_result('Download failed')

        assert result.success is False
        assert result.error_message == 'Download failed'
        mock_logger.error.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube_downloader.yt_dlp.YoutubeDL')
    @patch('bot.services.downloaders.youtube_downloader.os.path.exists')
    @patch('bot.services.downloaders.youtube_downloader.os.makedirs')
    @patch('bot.services.downloaders.youtube_downloader.os.path.getsize')
    async def test_download_success_video(
        self, mock_getsize, mock_makedirs, mock_exists, mock_ytdl_class, downloader, temp_file
    ):
        """Test successful video download."""
        mock_exists.return_value = True
        mock_getsize.return_value = 1024000

        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {'title': 'Test Video', 'duration': 120}
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        with patch(
            'bot.services.downloaders.youtube_downloader.os.path.exists',
            side_effect=lambda p: p == str(temp_file) or mock_exists.return_value,
        ):
            result = await downloader.download(
                url='https://youtube.com/watch?v=test',
                destination=str(temp_file.parent),
            )

        assert result.success is True

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube_downloader.yt_dlp.YoutubeDL')
    async def test_download_download_error(self, mock_ytdl_class, downloader, temp_dir):
        """Test download handles DownloadError."""
        mock_ytdl = Mock()
        mock_ytdl.extract_info.side_effect = DownloadError('Download failed')
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        result = await downloader.download(
            url='https://youtube.com/watch?v=test',
            destination=temp_dir,
        )

        assert result.success is False
        assert 'Download failed' in result.error_message

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube_downloader.yt_dlp.YoutubeDL')
    async def test_get_formats_success(self, mock_ytdl_class, downloader):
        """Test successful format retrieval."""
        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {
            'formats': [{'format_id': '18', 'ext': 'mp4'}],
            'title': 'Test Video',
            'duration': 120,
        }
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        formats = await downloader.get_formats('https://youtube.com/watch?v=test')

        assert len(formats) == 1
        assert formats[0]['title'] == 'Test Video'

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube_downloader.yt_dlp.YoutubeDL')
    async def test_get_formats_exception(self, mock_ytdl_class, downloader, mock_logger):
        """Test format retrieval handles exceptions."""
        downloader._logger = mock_logger
        mock_ytdl_class.side_effect = Exception('YT-DLP error')

        formats = await downloader.get_formats('https://youtube.com/watch?v=test')

        assert formats == []
        mock_logger.error.assert_called_once()


@pytest.mark.asyncio
async def test_get_youtube_formats_backward_compatibility():
    """Test backward compatibility wrapper for get_youtube_formats."""
    from bot.services.downloaders.youtube_downloader import get_youtube_formats

    with patch('bot.services.downloaders.youtube_downloader.yt_dlp.YoutubeDL') as mock_ytdl_class:
        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {
            'formats': [{'format_id': '18'}],
            'title': 'Test',
        }
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        formats = await get_youtube_formats('https://youtube.com/watch?v=test')

        assert len(formats) == 1
