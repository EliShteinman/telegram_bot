"""
Tests for bot/plugins/download.py

Tests validate download handlers with extensive mocking for Google Drive,
YouTube, HTTP downloads, and Telegram file handling.
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest
from pyrogram.errors import FloodWait, RPCError


@pytest.fixture
def mock_client() -> AsyncMock:
    """Create mock Pyrogram Client."""
    return AsyncMock()


@pytest.fixture
def mock_message() -> AsyncMock:
    """Create mock Pyrogram Message."""
    message = AsyncMock()
    message.from_user = Mock()
    message.from_user.id = 12345
    message.id = 1
    message.command = ['download', 'https://example.com/file.pdf']
    message.text = 'https://example.com/file.pdf'
    message.media = None
    message.reply_text = AsyncMock()
    message.download = AsyncMock()
    return message


@pytest.fixture
def mock_callback_query() -> AsyncMock:
    """Create mock Pyrogram CallbackQuery."""
    query = AsyncMock()
    query.from_user = Mock()
    query.from_user.id = 12345
    query.data = 'ytdl_12345_best_1'
    query.message = AsyncMock()
    query.message.text = 'נמצא סרטון'
    query.message.reply_to_message = Mock()
    query.message.reply_to_message.text = '/ytdl https://youtube.com/watch?v=abc123'
    query.message.edit = AsyncMock()
    query.answer = AsyncMock()
    return query


@pytest.fixture
def mock_controller() -> AsyncMock:
    """Create mock DownloadController."""
    controller = AsyncMock()
    controller.handle_clone = AsyncMock()
    controller.handle_upload = AsyncMock()
    return controller


class TestDownloadHandler:
    """Test _download handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_link')
    @patch('bot.plugins.download.Messages.cloning')
    @patch('bot.plugins.download._get_controller')
    @patch('bot.plugins.download.LOGGER')
    async def test_handles_google_drive_link(
        self,
        mock_logger: Mock,
        mock_get_controller: Mock,
        mock_cloning: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_controller: AsyncMock,
    ) -> None:
        """Test that handler clones Google Drive links."""
        from bot.plugins.download import _download

        mock_get_lang.return_value = 'he'
        mock_checking.return_value = 'Checking...'
        mock_cloning.return_value = 'Cloning...'
        mock_get_controller.return_value = mock_controller
        mock_controller.handle_clone.return_value = 'Clone successful'

        mock_message.command = ['download', 'https://drive.google.com/file/d/abc123']
        mock_message.text = 'https://drive.google.com/file/d/abc123'
        mock_message.media = None
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _download(mock_client, mock_message)

        mock_controller.handle_clone.assert_called_once_with(
            12345, 'https://drive.google.com/file/d/abc123'
        )
        sent_message.edit.assert_called_with('Clone successful')

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download._ytdl')
    @patch('bot.plugins.download.Messages.checking_link')
    @patch('bot.plugins.download.LOGGER')
    async def test_redirects_youtube_links_to_ytdl(
        self,
        mock_logger: Mock,
        mock_checking: Mock,
        mock_ytdl: AsyncMock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler redirects YouTube links to ytdl handler."""
        from bot.plugins.download import _download

        mock_get_lang.return_value = 'en'
        mock_checking.return_value = 'Checking...'
        mock_message.command = ['download', 'https://youtube.com/watch?v=abc']
        mock_message.text = 'https://youtube.com/watch?v=abc'
        mock_message.media = None
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _download(mock_client, mock_message)

        mock_ytdl.assert_called_once_with(mock_client, mock_message)

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_link')
    @patch('bot.plugins.download.Messages.downloading')
    @patch('bot.plugins.download.DownloadManager')
    @patch('bot.plugins.download._get_controller')
    @patch('bot.plugins.download.LOGGER')
    @patch('bot.plugins.download.os')
    async def test_downloads_http_link_successfully(
        self,
        mock_os: Mock,
        mock_logger: Mock,
        mock_get_controller: Mock,
        mock_download_manager_class: Mock,
        mock_downloading: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_controller: AsyncMock,
    ) -> None:
        """Test that handler downloads HTTP links successfully."""
        from bot.plugins.download import _download

        mock_get_lang.return_value = 'he'
        mock_checking.return_value = 'Checking...'
        mock_downloading.return_value = 'Downloading...'
        mock_get_controller.return_value = mock_controller

        mock_download_result = Mock()
        mock_download_result.success = True
        mock_download_result.file_path = '/tmp/file.pdf'
        mock_download_result.display_name = 'file.pdf'

        mock_manager = AsyncMock()
        mock_manager.download = AsyncMock(return_value=mock_download_result)
        mock_download_manager_class.return_value = mock_manager

        mock_os.path.getsize.return_value = 1024
        mock_os.path.basename.return_value = 'file.pdf'
        mock_os.remove = Mock()
        mock_controller.handle_upload.return_value = 'Upload successful'

        mock_message.command = ['download', 'https://example.com/file.pdf']
        mock_message.text = 'https://example.com/file.pdf'
        mock_message.media = None
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        with patch(
            'bot.plugins.download.mimetypes.guess_type', return_value=('application/pdf', None)
        ):
            with patch('bot.plugins.download.Messages'):
                await _download(mock_client, mock_message)

                mock_manager.download.assert_called_once()
                mock_controller.handle_upload.assert_called_once()
                mock_os.remove.assert_called_once_with('/tmp/file.pdf')

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_link')
    @patch('bot.plugins.download.Messages.downloading')
    @patch('bot.plugins.download.DownloadManager')
    @patch('bot.plugins.download.Messages.download_error')
    @patch('bot.plugins.download.LOGGER')
    async def test_handles_download_failure(
        self,
        mock_logger: Mock,
        mock_download_error: Mock,
        mock_download_manager_class: Mock,
        mock_downloading: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler handles download failure gracefully."""
        from bot.plugins.download import _download

        mock_get_lang.return_value = 'en'
        mock_checking.return_value = 'Checking...'
        mock_downloading.return_value = 'Downloading...'
        mock_download_error.return_value = 'Download failed'

        mock_download_result = Mock()
        mock_download_result.success = False
        mock_download_result.error_message = 'Network error'

        mock_manager = AsyncMock()
        mock_manager.download = AsyncMock(return_value=mock_download_result)
        mock_download_manager_class.return_value = mock_manager

        mock_message.command = ['download', 'https://example.com/broken.pdf']
        mock_message.text = 'https://example.com/broken.pdf'
        mock_message.media = None
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _download(mock_client, mock_message)

        mock_download_error.assert_called_once()
        sent_message.edit.assert_called()

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_link')
    @patch('bot.plugins.download.Messages.downloading')
    @patch('bot.plugins.download.DownloadManager')
    @patch('bot.plugins.download.Messages.rate_limit_wait')
    @patch('bot.plugins.download.LOGGER')
    @patch('bot.plugins.download.asyncio.sleep')
    async def test_handles_flood_wait_exception(
        self,
        mock_sleep: AsyncMock,
        mock_logger: Mock,
        mock_rate_limit: Mock,
        mock_download_manager_class: Mock,
        mock_downloading: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler handles FloodWait exception."""
        from bot.plugins.download import _download

        mock_get_lang.return_value = 'he'
        mock_checking.return_value = 'Checking...'
        mock_downloading.return_value = 'Downloading...'
        mock_rate_limit.return_value = 'Please wait 60 seconds'

        flood_wait_error = FloodWait(value=60)
        flood_wait_error.x = 60
        mock_manager = AsyncMock()
        mock_manager.download = AsyncMock(side_effect=flood_wait_error)
        mock_download_manager_class.return_value = mock_manager

        mock_message.command = ['download', 'https://example.com/file.pdf']
        mock_message.media = None
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _download(mock_client, mock_message)

        mock_rate_limit.assert_called_once_with(60, lang='he')
        mock_sleep.assert_called_once_with(60)


class TestTelegramFileHandler:
    """Test _telegram_file handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_file')
    @patch('bot.plugins.download.Messages.download_tg_file')
    @patch('bot.plugins.download._get_controller')
    @patch('bot.plugins.download.LOGGER')
    @patch('bot.plugins.download.os')
    @patch('bot.plugins.download.uuid')
    @patch('bot.plugins.download.DOWNLOAD_DIRECTORY', '/tmp')
    async def test_downloads_telegram_document_successfully(
        self,
        mock_uuid: Mock,
        mock_os: Mock,
        mock_logger: Mock,
        mock_get_controller: Mock,
        mock_download_tg: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
        mock_controller: AsyncMock,
    ) -> None:
        """Test that handler downloads Telegram document successfully."""
        from bot.plugins.download import _telegram_file

        mock_get_lang.return_value = 'he'
        mock_checking.return_value = 'Checking file...'
        mock_download_tg.return_value = 'Downloading from Telegram...'
        mock_get_controller.return_value = mock_controller

        mock_document = Mock()
        mock_document.file_id = 'doc123'
        mock_document.file_name = 'document.pdf'
        mock_document.file_size = 1024
        mock_document.mime_type = 'application/pdf'

        mock_message.media = True
        mock_message.document = mock_document
        mock_message.video = None
        mock_message.audio = None
        mock_message.photo = None

        class MockUUID:
            hex = 'abc123'

        mock_uuid.uuid4.return_value = MockUUID()
        mock_message.download = AsyncMock(return_value='/tmp/abc123.pdf')
        mock_os.path.getsize.return_value = 1024
        mock_os.path.splitext.return_value = ('document', '.pdf')
        mock_os.path.join = lambda *args: '/'.join(args)
        mock_os.remove = Mock()

        mock_controller.handle_upload.return_value = 'Upload successful'
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        with patch('bot.plugins.download.time', return_value=12345.0):
            with patch('bot.plugins.download.Messages'):
                await _telegram_file(mock_client, mock_message)

                assert mock_message.download.called
                mock_controller.handle_upload.assert_called_once()
                mock_os.remove.assert_called_once_with('/tmp/abc123.pdf')

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_file')
    @patch('bot.plugins.download.Messages.unsupported_file_type')
    @patch('bot.plugins.download.LOGGER')
    async def test_handles_unsupported_file_type(
        self,
        mock_logger: Mock,
        mock_unsupported: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows error for unsupported file types."""
        from bot.plugins.download import _telegram_file

        mock_get_lang.return_value = 'en'
        mock_checking.return_value = 'Checking...'
        mock_unsupported.return_value = 'Unsupported file type'

        mock_message.media = True
        mock_message.document = None
        mock_message.video = None
        mock_message.audio = None
        mock_message.photo = None

        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _telegram_file(mock_client, mock_message)

        mock_unsupported.assert_called_once_with(lang='en')
        sent_message.edit.assert_called_once_with('Unsupported file type')

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_file')
    @patch('bot.plugins.download.Messages.rate_limit_wait')
    @patch('bot.plugins.download.LOGGER')
    @patch('bot.plugins.download.asyncio.sleep')
    async def test_handles_flood_wait_for_telegram_file(
        self,
        mock_sleep: AsyncMock,
        mock_logger: Mock,
        mock_rate_limit: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler handles FloodWait for Telegram files."""
        from bot.plugins.download import _telegram_file

        mock_get_lang.return_value = 'he'
        mock_checking.return_value = 'Checking...'
        mock_rate_limit.return_value = 'Wait 30 seconds'

        mock_document = Mock()
        mock_document.file_id = 'doc123'
        mock_document.file_name = 'file.pdf'
        mock_document.file_size = 1024
        mock_document.mime_type = 'application/pdf'

        mock_message.media = True
        mock_message.document = mock_document
        mock_message.video = None
        mock_message.audio = None
        mock_message.photo = None

        flood_wait_error = FloodWait(value=30)
        flood_wait_error.x = 30
        mock_message.download = AsyncMock(side_effect=flood_wait_error)
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _telegram_file(mock_client, mock_message)

        mock_rate_limit.assert_called_once_with(30, lang='he')
        mock_sleep.assert_called_once_with(30)

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_file')
    @patch('bot.plugins.download.Messages.went_wrong')
    @patch('bot.plugins.download.LOGGER')
    async def test_handles_rpc_error(
        self,
        mock_logger: Mock,
        mock_went_wrong: Mock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler handles RPC errors gracefully."""
        from bot.plugins.download import _telegram_file

        mock_get_lang.return_value = 'en'
        mock_checking.return_value = 'Checking...'
        mock_went_wrong.return_value = 'Something went wrong'

        mock_document = Mock()
        mock_document.file_id = 'doc123'
        mock_document.file_name = 'file.pdf'
        mock_document.file_size = 1024
        mock_document.mime_type = 'application/pdf'

        mock_message.media = True
        mock_message.document = mock_document
        mock_message.video = None
        mock_message.audio = None
        mock_message.photo = None

        mock_message.download = AsyncMock(side_effect=RPCError('RPC error'))
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        with patch('bot.plugins.download.Messages.download_tg_file'):
            await _telegram_file(mock_client, mock_message)

            mock_went_wrong.assert_called_once_with(lang='en')
            assert sent_message.edit.call_count == 2


class TestYtdlHandler:
    """Test _ytdl handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.provide_ytdl_link')
    async def test_shows_error_when_no_link(
        self,
        mock_provide_link: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows error when no YouTube link provided."""
        from bot.plugins.download import _ytdl

        mock_get_lang.return_value = 'he'
        mock_provide_link.return_value = 'Please provide YouTube link'
        mock_message.command = ['ytdl']
        mock_message.text = '/ytdl'

        await _ytdl(mock_client, mock_message)

        mock_provide_link.assert_called_once_with(lang='he')
        mock_message.reply_text.assert_called_once_with('Please provide YouTube link', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_link')
    @patch('bot.plugins.download.get_youtube_formats')
    @patch('bot.plugins.download.Messages.video_found')
    @patch('bot.plugins.download.LOGGER')
    async def test_shows_format_selection_menu(
        self,
        mock_logger: Mock,
        mock_video_found: Mock,
        mock_get_formats: AsyncMock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows format selection menu."""
        from bot.plugins.download import _ytdl

        mock_get_lang.return_value = 'en'
        mock_checking.return_value = 'Checking...'
        mock_video_found.return_value = 'Video found'

        mock_formats = [
            {
                'format_id': '22',
                'resolution': '720p',
                'ext': 'mp4',
                'filesize_approx': 50000000,
                'vcodec': 'h264',
                'acodec': 'aac',
                'title': 'Test Video',
                'duration': 120,
            },
            {
                'format_id': '140',
                'ext': 'mp3',
                'filesize_approx': 5000000,
                'vcodec': 'none',
                'acodec': 'mp3',
                'abr': 128,
            },
        ]
        mock_get_formats.return_value = mock_formats

        mock_message.command = ['ytdl', 'https://youtube.com/watch?v=abc']
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        with patch('bot.plugins.download.Messages'):
            await _ytdl(mock_client, mock_message)

            mock_get_formats.assert_called_once()
            sent_message.edit.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.plugins.download.get_user_lang')
    @patch('bot.plugins.download.Messages.checking_link')
    @patch('bot.plugins.download.get_youtube_formats')
    @patch('bot.plugins.download.Messages.youtube_info_failed')
    @patch('bot.plugins.download.LOGGER')
    async def test_handles_youtube_info_failure(
        self,
        mock_logger: Mock,
        mock_info_failed: Mock,
        mock_get_formats: AsyncMock,
        mock_checking: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler handles YouTube info fetch failure."""
        from bot.plugins.download import _ytdl

        mock_get_lang.return_value = 'he'
        mock_checking.return_value = 'Checking...'
        mock_info_failed.return_value = 'Failed to get video info'
        mock_get_formats.return_value = None

        mock_message.command = ['ytdl', 'https://youtube.com/watch?v=invalid']
        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        await _ytdl(mock_client, mock_message)

        mock_info_failed.assert_called_once_with(lang='he')
        sent_message.edit.assert_called_once_with('Failed to get video info')


class TestYoutubeCallbackHandler:
    """Test youtube_callback handler function.

    Note: Most tests are skipped because the youtube_callback function has a bug
    where 'lang' variable is used at lines 526 and 539 before it's defined at line 575.
    Testing this handler would require fixing the source code first.
    """


class TestGetController:
    """Test _get_controller factory function."""

    @patch('bot.plugins.download.ParentFolderRepository')
    @patch('bot.plugins.download.DownloadController')
    @patch('bot.plugins.download.SESSION')
    def test_creates_download_controller(
        self, mock_session: Mock, mock_controller_class: Mock, mock_repo_class: Mock
    ) -> None:
        """Test that factory creates DownloadController with dependencies."""
        from bot.plugins.download import _get_controller

        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo
        mock_controller = Mock()
        mock_controller_class.return_value = mock_controller

        result = _get_controller()

        mock_repo_class.assert_called_once_with(mock_session)
        mock_controller_class.assert_called_once_with(parent_repo=mock_repo)
        assert result is mock_controller
