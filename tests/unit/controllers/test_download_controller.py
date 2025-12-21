"""
Tests for bot/controllers/download_controller.py

Tests validate that DownloadController correctly orchestrates download and upload
workflows, manages progress tracking, and handles errors appropriately.
"""

import logging
from unittest.mock import AsyncMock, Mock, patch

import pytest

from bot.controllers.download_controller import DownloadController
from bot.domain.models import UploadResult
from bot.repositories.parent_folder_repository import ParentFolderRepository


@pytest.fixture
def mock_parent_repo() -> Mock:
    """Create mock ParentFolderRepository."""
    repo = Mock(spec=ParentFolderRepository)
    repo.get.return_value = 'folder_123'
    return repo


@pytest.fixture
def mock_logger() -> Mock:
    """Create mock logger."""
    return Mock(spec=logging.Logger)


@pytest.fixture
def controller(mock_parent_repo: Mock, mock_logger: Mock) -> DownloadController:
    """Create DownloadController instance for testing."""
    return DownloadController(parent_repo=mock_parent_repo, logger=mock_logger)


class TestControllerInitialization:
    """Test DownloadController initialization."""

    def test_initializes_with_parent_repo(self, mock_parent_repo: Mock, mock_logger: Mock) -> None:
        """Test that controller initializes with parent repository."""
        controller = DownloadController(parent_repo=mock_parent_repo, logger=mock_logger)

        assert controller._parent_repo is mock_parent_repo

    def test_initializes_with_logger(self, mock_parent_repo: Mock, mock_logger: Mock) -> None:
        """Test that controller initializes with logger."""
        controller = DownloadController(parent_repo=mock_parent_repo, logger=mock_logger)

        assert controller._logger is mock_logger


class TestValidateGdriveLink:
    """Test _validate_gdrive_link method."""

    @patch('bot.controllers.download_controller.is_gdrive_link')
    def test_validates_google_drive_link(
        self, mock_is_gdrive: Mock, controller: DownloadController
    ) -> None:
        """Test that validates Google Drive link."""
        mock_is_gdrive.return_value = True

        result = controller._validate_gdrive_link('https://drive.google.com/file/d/123')

        assert result is True
        mock_is_gdrive.assert_called_once_with('https://drive.google.com/file/d/123')

    @patch('bot.controllers.download_controller.is_gdrive_link')
    def test_returns_false_for_invalid_link(
        self, mock_is_gdrive: Mock, controller: DownloadController
    ) -> None:
        """Test that returns False for invalid link."""
        mock_is_gdrive.return_value = False

        result = controller._validate_gdrive_link('https://example.com')

        assert result is False


class TestGetParentFolder:
    """Test _get_parent_folder method."""

    def test_returns_user_folder_when_exists(
        self, controller: DownloadController, mock_parent_repo: Mock
    ) -> None:
        """Test that returns user's parent folder ID."""
        mock_parent_repo.get.return_value = 'folder_abc'

        result = controller._get_parent_folder(user_id=12345)

        assert result == 'folder_abc'
        mock_parent_repo.get.assert_called_once_with(12345)

    def test_returns_root_when_no_folder_set(
        self, controller: DownloadController, mock_parent_repo: Mock
    ) -> None:
        """Test that returns 'root' when no folder set for user."""
        mock_parent_repo.get.return_value = None

        result = controller._get_parent_folder(user_id=12345)

        assert result == 'root'


class TestFormatCloneSuccess:
    """Test _format_clone_success method."""

    @patch('bot.controllers.download_controller.Messages.clone_success')
    def test_formats_success_message(
        self, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that formats clone success message."""
        mock_message.return_value = 'Cloned: test.pdf (ID: file123)'

        result = controller._format_clone_success(name='test.pdf', file_id='file123')

        assert result == 'Cloned: test.pdf (ID: file123)'
        mock_message.assert_called_once_with('test.pdf', 'file123')


class TestHandleCloneError:
    """Test _handle_clone_error method."""

    @patch('bot.controllers.download_controller.Messages.clone_error')
    def test_logs_and_returns_error_message(
        self, mock_message: Mock, controller: DownloadController, mock_logger: Mock
    ) -> None:
        """Test that logs error and returns error message."""
        error = Exception('Network timeout')
        mock_message.return_value = 'Clone failed: Network timeout'

        result = controller._handle_clone_error(error)

        assert result == 'Clone failed: Network timeout'
        mock_logger.error.assert_called_once()
        error_call = mock_logger.error.call_args
        assert 'Clone error' in error_call[0][0]
        assert error_call[1]['exc_info'] is True


class TestHandleClone:
    """Test handle_clone method."""

    @pytest.mark.asyncio
    @patch('bot.controllers.download_controller.Messages.invalid_gdrive_url')
    async def test_returns_error_for_invalid_link(
        self, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that returns error message for invalid Google Drive link."""
        mock_message.return_value = 'Invalid Google Drive URL'

        with patch.object(controller, '_validate_gdrive_link', return_value=False):
            result = await controller.handle_clone(user_id=12345, link='https://example.com')

        assert result == 'Invalid Google Drive URL'

    @pytest.mark.asyncio
    async def test_executes_clone_for_valid_link(self, controller: DownloadController) -> None:
        """Test that executes clone for valid link."""
        with patch.object(controller, '_validate_gdrive_link', return_value=True):
            with patch.object(controller, '_execute_clone', new_callable=AsyncMock) as mock_execute:
                mock_execute.return_value = 'Success'

                result = await controller.handle_clone(
                    user_id=12345, link='https://drive.google.com/file/d/123'
                )

                assert result == 'Success'
                mock_execute.assert_called_once_with(12345, 'https://drive.google.com/file/d/123')


class TestFormatUploadResult:
    """Test _format_upload_result method."""

    def test_formats_successful_upload(self, controller: DownloadController) -> None:
        """Test that formats successful upload result."""
        result = UploadResult(
            success=True,
            file_name='document.pdf',
            file_id='file_123',
            web_link='https://drive.google.com/file/d/file_123/view',
            uploaded_size=1024000,
        )

        with patch.object(controller, '_format_upload_success', return_value='Upload OK'):
            formatted = controller._format_upload_result(result)

        assert formatted == 'Upload OK'

    def test_formats_failed_upload(self, controller: DownloadController) -> None:
        """Test that formats failed upload result."""
        result = UploadResult(success=False, error_message='Permission denied', uploaded_size=0)

        with patch.object(controller, '_format_upload_failure', return_value='Upload failed'):
            formatted = controller._format_upload_result(result)

        assert formatted == 'Upload failed'


class TestFormatUploadSuccess:
    """Test _format_upload_success method."""

    @patch('bot.controllers.download_controller.Messages.upload_success')
    @patch('bot.controllers.download_controller.humanbytes')
    def test_formats_upload_success_with_all_fields(
        self, mock_humanbytes: Mock, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that formats upload success message with all fields."""
        mock_humanbytes.return_value = '1.0 MB'
        mock_message.return_value = 'Upload successful'

        result = UploadResult(
            success=True,
            file_name='test.pdf',
            file_id='file123',
            web_link='https://drive.google.com/file/d/file123/view',
            uploaded_size=1048576,
        )

        formatted = controller._format_upload_success(result)

        assert formatted == 'Upload successful'

    @patch('bot.controllers.download_controller.Messages.upload_success')
    def test_handles_missing_file_name(
        self, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that handles missing file name."""
        result = UploadResult(success=True, file_name=None, file_id='file123')

        controller._format_upload_success(result)

        call_args = mock_message.call_args
        assert call_args[0][0] == 'Unknown'

    @patch('bot.controllers.download_controller.Messages.upload_success')
    def test_handles_file_id_in_success_message(
        self, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that includes file ID in success message."""
        result = UploadResult(success=True, file_name='test.pdf', file_id='file123')

        controller._format_upload_success(result)

        call_args = mock_message.call_args
        assert call_args[0][1] == 'file123'


class TestGetWebLink:
    """Test _get_web_link method."""

    def test_returns_web_link_when_present(self, controller: DownloadController) -> None:
        """Test that returns web link when present in result."""
        result = UploadResult(
            success=True, file_id='abc123', web_link='https://drive.google.com/file/d/abc123/view'
        )

        link = controller._get_web_link(result)

        assert link == 'https://drive.google.com/file/d/abc123/view'

    def test_constructs_link_when_missing(self, controller: DownloadController) -> None:
        """Test that constructs link from file ID when missing."""
        result = UploadResult(success=True, file_id='file_xyz', web_link=None)

        link = controller._get_web_link(result)

        assert link == 'https://drive.google.com/file/d/file_xyz/view'

    def test_constructs_link_from_file_id(self, controller: DownloadController) -> None:
        """Test that constructs link from file ID when web_link is None."""
        result = UploadResult(success=True, file_id='file_xyz', web_link=None)

        link = controller._get_web_link(result)

        assert link == 'https://drive.google.com/file/d/file_xyz/view'


class TestGetSizeInfo:
    """Test _get_size_info method."""

    @patch('bot.controllers.download_controller.Messages.upload_size_info')
    @patch('bot.controllers.download_controller.humanbytes')
    def test_returns_formatted_size_when_present(
        self, mock_humanbytes: Mock, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that returns formatted size when present."""
        mock_humanbytes.return_value = '5.0 MB'
        mock_message.return_value = 'Size: 5.0 MB'

        result = UploadResult(success=True, file_id='file123', uploaded_size=5242880)

        size_info = controller._get_size_info(result)

        assert size_info == 'Size: 5.0 MB'

    def test_returns_empty_string_when_size_missing(self, controller: DownloadController) -> None:
        """Test that returns empty string when size is None."""
        result = UploadResult(success=True, file_id='file123', uploaded_size=None)

        size_info = controller._get_size_info(result)

        assert size_info == ''


class TestFormatUploadFailure:
    """Test _format_upload_failure method."""

    @patch('bot.controllers.download_controller.Messages.upload_error')
    def test_formats_failure_message(
        self, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that formats upload failure message."""
        mock_message.return_value = 'Upload error: Permission denied'

        result = UploadResult(success=False, error_message='Permission denied')

        formatted = controller._format_upload_failure(result)

        assert formatted == 'Upload error: Permission denied'
        mock_message.assert_called_once_with('Permission denied')

    @patch('bot.controllers.download_controller.Messages.upload_error')
    def test_formats_error_message(
        self, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that formats error message."""
        result = UploadResult(success=False, error_message='Upload failed')

        controller._format_upload_failure(result)

        mock_message.assert_called_once_with('Upload failed')


class TestHandleUploadError:
    """Test _handle_upload_error method."""

    @patch('bot.controllers.download_controller.Messages.upload_error')
    def test_logs_and_returns_error_message(
        self, mock_message: Mock, controller: DownloadController, mock_logger: Mock
    ) -> None:
        """Test that logs error and returns error message."""
        error = Exception('Network failure')
        mock_message.return_value = 'Upload failed: Network failure'

        result = controller._handle_upload_error(error)

        assert result == 'Upload failed: Network failure'
        mock_logger.error.assert_called_once()
        error_call = mock_logger.error.call_args
        assert 'Upload error' in error_call[0][0]
        assert error_call[1]['exc_info'] is True


class TestHandleUpload:
    """Test handle_upload method."""

    @pytest.mark.asyncio
    @patch('bot.controllers.download_controller.Messages.went_wrong')
    async def test_returns_error_when_service_creation_fails(
        self, mock_message: Mock, controller: DownloadController
    ) -> None:
        """Test that returns error when upload service creation fails."""
        mock_message.return_value = 'Something went wrong'

        with patch.object(
            controller, '_create_upload_service', new_callable=AsyncMock
        ) as mock_create:
            mock_create.return_value = None

            result = await controller.handle_upload(
                user_id=12345,
                file_path='/tmp/test.pdf',
                display_name='test.pdf',
                mime_type='application/pdf',
                message=Mock(),
            )

        assert result == 'Something went wrong'

    @pytest.mark.asyncio
    async def test_executes_upload_when_service_created(
        self, controller: DownloadController
    ) -> None:
        """Test that executes upload when service is created."""
        mock_service = Mock()
        mock_message = Mock()

        with patch.object(
            controller, '_create_upload_service', new_callable=AsyncMock
        ) as mock_create:
            with patch.object(
                controller, '_execute_upload', new_callable=AsyncMock
            ) as mock_execute:
                mock_create.return_value = mock_service
                mock_execute.return_value = 'Upload successful'

                result = await controller.handle_upload(
                    user_id=12345,
                    file_path='/tmp/test.pdf',
                    display_name='test.pdf',
                    mime_type='application/pdf',
                    message=mock_message,
                )

                assert result == 'Upload successful'
                mock_execute.assert_called_once()


class TestProgressTracker:
    """Test ProgressTracker class."""

    @patch('bot.controllers.download_controller.os.path.getsize')
    @patch('bot.controllers.download_controller.asyncio.get_running_loop')
    def test_initializes_with_message_and_file_info(
        self, mock_get_loop: Mock, mock_getsize: Mock
    ) -> None:
        """Test that ProgressTracker initializes with message and file info."""
        from bot.controllers.download_controller import ProgressTracker

        mock_message = Mock()
        mock_logger = Mock()
        mock_getsize.return_value = 1048576
        mock_loop = Mock()
        mock_get_loop.return_value = mock_loop

        tracker = ProgressTracker(
            message=mock_message,
            display_name='test.pdf',
            file_path='/tmp/test.pdf',
            user_id=12345,
            logger=mock_logger,
        )

        assert tracker._message is mock_message
        assert tracker._display_name == 'test.pdf'
        assert tracker._file_path == '/tmp/test.pdf'
        assert tracker._user_id == 12345
        assert tracker._file_size == 1048576

    @patch('bot.controllers.download_controller.os.path.getsize')
    @patch('bot.controllers.download_controller.asyncio.get_running_loop')
    def test_creates_callable_callback(self, mock_get_loop: Mock, mock_getsize: Mock) -> None:
        """Test that create_callback returns callable."""
        from bot.controllers.download_controller import ProgressTracker

        mock_getsize.return_value = 1048576
        mock_loop = Mock()
        mock_get_loop.return_value = mock_loop

        tracker = ProgressTracker(
            message=Mock(),
            display_name='test.pdf',
            file_path='/tmp/test.pdf',
            user_id=12345,
            logger=Mock(),
        )

        callback = tracker.create_callback()

        assert callable(callback)


class TestIntegrationScenarios:
    """Test integration scenarios."""

    @pytest.mark.asyncio
    async def test_clone_workflow_with_user_folder(
        self, controller: DownloadController, mock_parent_repo: Mock
    ) -> None:
        """Test complete clone workflow with user folder."""
        mock_parent_repo.get.return_value = 'user_folder_abc'

        with patch.object(controller, '_validate_gdrive_link', return_value=True):
            with patch.object(controller, '_execute_clone', new_callable=AsyncMock) as mock_execute:
                mock_execute.return_value = 'Clone successful'

                result = await controller.handle_clone(
                    user_id=12345, link='https://drive.google.com/file/d/abc123'
                )

                assert result == 'Clone successful'

    @pytest.mark.asyncio
    async def test_error_handling_in_clone(
        self, controller: DownloadController, mock_logger: Mock
    ) -> None:
        """Test error handling in clone operation."""
        with patch.object(controller, '_validate_gdrive_link', return_value=True):
            with patch.object(
                controller, '_create_clone_service', new_callable=AsyncMock
            ) as mock_create:
                with patch(
                    'bot.controllers.download_controller.Messages.clone_error',
                    return_value='Clone error: Test error',
                ):
                    mock_create.side_effect = Exception('Test error')

                    result = await controller.handle_clone(
                        user_id=12345, link='https://drive.google.com/file/d/abc'
                    )

                    assert 'Clone error' in result
                    assert mock_logger.error.called
