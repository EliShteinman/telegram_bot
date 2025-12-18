"""
Upload Service - High-level orchestration for file uploads to Google Drive.

This service implements the IStorageProvider protocol and provides business
logic for uploading files with progress tracking, error handling, and
result formatting.
"""

import logging
from collections.abc import Callable
from mimetypes import guess_type
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from bot.core.exceptions import DriveUploadError, ValidationError
from bot.core.messages import Messages
from bot.domain.models import UploadResult
from bot.services.storage.google_drive_client import GoogleDriveClient

if TYPE_CHECKING:
    from bot.services.auth.credential_store import CredentialStore

LOGGER = logging.getLogger(__name__)

# Type alias for progress callback: (bytes_uploaded, total_bytes) -> None
ProgressCallback = Callable[[int, int], None]


class UploadService:
    """
    High-level service for uploading files to Google Drive.

    This service orchestrates file uploads by:
    - Validating file paths and parameters
    - Determining MIME types
    - Managing chunked uploads with resumable protocol
    - Tracking upload progress and invoking callbacks
    - Handling errors and converting to domain results
    - Returning structured UploadResult objects

    Thread Safety:
        This service is not thread-safe due to the underlying GoogleDriveClient.
        Each user should have their own UploadService instance.

    Observability:
        - DEBUG: Upload details, chunk progress
        - INFO: Upload started, completed
        - WARNING: Validation failures, rate limits
        - ERROR: Upload failures with full details
    """

    def __init__(self, client: GoogleDriveClient, parent_folder_id: str = 'root') -> None:
        """
        Initialize the upload service.

        Args:
            client: GoogleDriveClient instance for API operations
            parent_folder_id: Default parent folder ID for uploads

        Raises:
            ValidationError: If client is None
        """
        from bot.core.config import settings

        self._validate_client(client)
        self._client = client
        self._parent_folder_id = parent_folder_id
        self._chunk_size = settings.GDRIVE_UPLOAD_CHUNK_SIZE
        self._log_service_initialized()

    def _validate_client(self, client: GoogleDriveClient) -> None:
        """Validate that client is not None."""
        if client is None:
            LOGGER.error('Attempted to initialize UploadService with None client')
            raise ValidationError('client cannot be None')

    def _log_service_initialized(self) -> None:
        """Log service initialization."""
        LOGGER.debug(f'UploadService initialized with parent_folder_id={self._parent_folder_id}')

    async def upload_file(
        self,
        local_path: str,
        display_name: str,
        parent_id: str = 'root',
        mime_type: str | None = None,
        progress_callback: ProgressCallback | None = None,
    ) -> UploadResult:
        """
        Upload a file to Google Drive with optional progress tracking.

        Args:
            local_path: Absolute path to the file to upload
            display_name: Name to display in Google Drive
            parent_id: Parent folder ID (default: 'root')
            mime_type: MIME type (auto-detected if None)
            progress_callback: Optional callback for progress updates

        Returns:
            UploadResult with success status and file_id or error_message
        """
        parent_id = self._resolve_parent_id(parent_id)
        self._log_upload_start(local_path, display_name, parent_id)

        validation_result = self._validate_upload_path(local_path, display_name)
        if validation_result:
            return validation_result

        file_path = Path(local_path)
        file_size = self._get_file_size(file_path)
        mime_type = self._determine_mime_type(file_path, mime_type)
        self._log_upload_details(file_size, mime_type, display_name)

        try:
            media = self._create_media_upload(file_path, mime_type)
            result = await self._execute_upload_with_progress(
                media, display_name, mime_type, parent_id, file_size, progress_callback
            )
            self._log_upload_complete(result.file_id or '', display_name, file_size)
            return result
        except HttpError as e:
            return self._handle_upload_http_error(e, display_name, file_size)
        except Exception as e:
            return self._handle_upload_generic_error(e, display_name)

    def _resolve_parent_id(self, parent_id: str) -> str:
        """Resolve 'root' to the instance's parent folder ID."""
        return self._parent_folder_id if parent_id == 'root' else parent_id

    def _log_upload_start(self, local_path: str, display_name: str, parent_id: str) -> None:
        """Log the start of upload operation."""
        LOGGER.info(
            f'Starting upload: local_path={local_path}, display_name={display_name}, parent_id={parent_id}'
        )

    def _validate_upload_path(self, local_path: str, display_name: str) -> UploadResult | None:
        """Validate file path and display name. Returns error result if invalid."""
        file_path = Path(local_path)

        if not file_path.exists():
            error_msg = Messages.UPLOAD_FILE_NOT_FOUND.format(local_path)
            LOGGER.warning(error_msg, extra={'local_path': local_path})
            return UploadResult(success=False, error_message=error_msg)

        if not file_path.is_file():
            error_msg = Messages.UPLOAD_NOT_A_FILE.format(local_path)
            LOGGER.warning(error_msg, extra={'local_path': local_path})
            return UploadResult(success=False, error_message=error_msg)

        if not display_name:
            error_msg = Messages.UPLOAD_EMPTY_DISPLAY_NAME
            LOGGER.warning(error_msg)
            return UploadResult(success=False, error_message=error_msg)

        return None

    def _get_file_size(self, file_path: Path) -> int:
        """Get file size in bytes."""
        return file_path.stat().st_size

    def _determine_mime_type(self, file_path: Path, mime_type: str | None) -> str:
        """Determine MIME type, auto-detecting if not provided."""
        if mime_type is not None:
            return mime_type
        detected_mime = guess_type(str(file_path))[0]
        return detected_mime if detected_mime else 'application/octet-stream'

    def _log_upload_details(self, file_size: int, mime_type: str, display_name: str) -> None:
        """Log upload details before starting."""
        LOGGER.debug(
            f'Upload details: size={file_size} bytes, mime_type={mime_type}',
            extra={'file_size': file_size, 'mime_type': mime_type, 'display_name': display_name},
        )

    def _create_media_upload(self, file_path: Path, mime_type: str) -> MediaFileUpload:
        """Create MediaFileUpload object for chunked upload."""
        return MediaFileUpload(
            str(file_path),
            mimetype=mime_type,
            chunksize=self._chunk_size,
            resumable=True,
        )

    async def _execute_upload_with_progress(
        self,
        media: MediaFileUpload,
        display_name: str,
        mime_type: str,
        parent_id: str,
        file_size: int,
        progress_callback: ProgressCallback | None,
    ) -> UploadResult:
        """Execute the upload with progress tracking."""
        return await self._upload_with_progress(
            media, display_name, mime_type, parent_id, file_size, progress_callback
        )

    def _log_upload_complete(self, file_id: str, display_name: str, file_size: int) -> None:
        """Log successful upload completion."""
        LOGGER.info(
            f'Upload completed successfully: {display_name} (ID: {file_id})',
            extra={'file_id': file_id, 'display_name': display_name, 'file_size': file_size},
        )

    def _handle_upload_http_error(
        self, error: HttpError, display_name: str, file_size: int
    ) -> UploadResult:
        """Handle HTTP errors during upload."""
        error_msg = self._format_http_error(error)
        LOGGER.error(
            f'HTTP error during upload of {display_name}: {error_msg}',
            exc_info=True,
            extra={
                'error_code': error.resp.status,
                'display_name': display_name,
                'file_size': file_size,
            },
        )
        return UploadResult(success=False, error_message=error_msg)

    def _handle_upload_generic_error(self, error: Exception, display_name: str) -> UploadResult:
        """Handle generic exceptions during upload."""
        error_msg = f'Unexpected error: {str(error)}'
        LOGGER.error(
            f'Unexpected error during upload of {display_name}: {error_msg}',
            exc_info=True,
            extra={'error_type': type(error).__name__, 'display_name': display_name},
        )
        return UploadResult(success=False, error_message=error_msg)

    async def _upload_with_progress(
        self,
        media: MediaFileUpload,
        display_name: str,
        mime_type: str,
        parent_id: str,
        file_size: int,
        progress_callback: ProgressCallback | None,
    ) -> UploadResult:
        """
        Perform chunked upload with progress tracking.

        Args:
            media: MediaFileUpload object
            display_name: File name for Drive
            mime_type: MIME type
            parent_id: Parent folder ID
            file_size: Total file size in bytes
            progress_callback: Optional progress callback

        Returns:
            UploadResult with file_id on success
        """
        self._log_chunked_upload_start(display_name, file_size)
        file_metadata = self._prepare_file_metadata(display_name, mime_type, parent_id)
        file_id = await self._perform_chunked_upload(
            media, file_metadata, file_size, progress_callback
        )
        return self._build_upload_result(file_id, display_name)

    def _log_chunked_upload_start(self, display_name: str, file_size: int) -> None:
        """Log the initiation of chunked upload."""
        LOGGER.debug(
            f'Initiating chunked upload: {display_name} ({file_size} bytes)',
            extra={'display_name': display_name, 'file_size': file_size},
        )

    def _prepare_file_metadata(
        self, display_name: str, mime_type: str, parent_id: str
    ) -> dict[str, Any]:
        """Prepare metadata for file upload."""
        from bot.core.config import settings

        return {
            'name': display_name,
            'mimeType': mime_type,
            'parents': [parent_id],
            'description': settings.GDRIVE_UPLOAD_DESCRIPTION,
        }

    async def _perform_chunked_upload(
        self,
        media: MediaFileUpload,
        file_metadata: dict[str, Any],
        file_size: int,
        progress_callback: ProgressCallback | None,
    ) -> str:
        """Perform the actual chunked upload operation."""

        def _upload_chunks() -> str:
            request = self._create_upload_request_sync(media, file_metadata)
            response = self._upload_all_chunks(request, file_size, progress_callback)
            return self._extract_file_id_from_dict(response)

        return await self._client.execute_async(_upload_chunks)

    def _create_upload_request_sync(
        self, media: MediaFileUpload, file_metadata: dict[str, Any]
    ) -> Any:
        """Create the upload request object synchronously."""
        return self._client._service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id',
            supportsAllDrives=True,
        )

    def _upload_all_chunks(
        self,
        request: Any,
        file_size: int,
        progress_callback: ProgressCallback | None,
    ) -> Any:
        """Upload all chunks and return final response."""
        response = None
        last_progress = 0

        while response is None:
            status, response = request.next_chunk()
            if status:
                last_progress = self._process_chunk_status(
                    status, file_size, last_progress, progress_callback
                )

        return response

    def _process_chunk_status(
        self,
        status: Any,
        file_size: int,
        last_progress: int,
        progress_callback: ProgressCallback | None,
    ) -> int:
        """Process chunk upload status and return new progress percentage."""
        progress_percent = self._calculate_chunk_progress(status)
        bytes_uploaded = int(status.progress() * file_size)

        if progress_percent != last_progress:
            self._log_chunk_progress(progress_percent, bytes_uploaded, file_size)
            self._invoke_progress_callback(progress_callback, bytes_uploaded, file_size)

        return progress_percent

    def _calculate_chunk_progress(self, status: Any) -> int:
        """Calculate progress percentage from status."""
        return int(status.progress() * 100)

    def _log_chunk_progress(
        self, progress_percent: int, bytes_uploaded: int, file_size: int
    ) -> None:
        """Log chunk upload progress."""
        LOGGER.debug(
            f'Upload progress: {progress_percent}% ({bytes_uploaded}/{file_size} bytes)',
            extra={
                'progress_percent': progress_percent,
                'bytes_uploaded': bytes_uploaded,
                'file_size': file_size,
            },
        )

    def _invoke_progress_callback(
        self,
        progress_callback: ProgressCallback | None,
        bytes_uploaded: int,
        file_size: int,
    ) -> None:
        """Invoke the progress callback if provided."""
        if progress_callback:
            try:
                progress_callback(bytes_uploaded, file_size)
            except Exception as callback_error:
                LOGGER.warning(
                    f'Progress callback raised exception: {callback_error}',
                    exc_info=True,
                )

    def _extract_file_id_from_dict(self, response: Any) -> str:
        """Extract file ID from response dictionary."""
        file_id = response.get('id')
        if not file_id:
            raise DriveUploadError(Messages.UPLOAD_NO_FILE_ID)
        return str(file_id)

    def _build_upload_result(self, file_id: str, file_name: str) -> UploadResult:
        """Build successful upload result."""
        return UploadResult(success=True, file_id=file_id, file_name=file_name)

    def _format_http_error(self, error: HttpError) -> str:
        """
        Format HttpError into user-friendly error message.

        Args:
            error: HttpError from Google API

        Returns:
            Formatted error message string
        """
        status_code = error.resp.status

        if status_code == 403:
            return Messages.UPLOAD_PERMISSION_DENIED
        elif status_code == 404:
            return Messages.UPLOAD_FOLDER_NOT_FOUND
        elif status_code == 429:
            return Messages.UPLOAD_RATE_LIMIT
        elif status_code == 500:
            return Messages.UPLOAD_SERVER_ERROR
        elif status_code == 503:
            return Messages.UPLOAD_SERVICE_UNAVAILABLE
        else:
            return Messages.UPLOAD_HTTP_ERROR.format(status_code)

    @classmethod
    async def create_for_user(
        cls,
        user_id: int,
        credential_store: 'CredentialStore',  # type: ignore[name-defined]
        parent_folder_id: str = 'root',
    ) -> Optional['UploadService']:
        """
        Factory method to create an UploadService for a specific user.

        Args:
            user_id: Telegram user ID
            credential_store: CredentialStore instance
            parent_folder_id: Default parent folder ID

        Returns:
            UploadService instance, or None if user has no credentials
        """
        LOGGER.debug(f'Creating UploadService for user {user_id}')
        credentials = await credential_store.get(user_id)

        if credentials is None:
            LOGGER.warning(
                f'Cannot create UploadService for user {user_id}: no credentials found',
                extra={'user_id': user_id},
            )
            return None

        client = GoogleDriveClient(credentials=credentials)
        service = cls(client=client, parent_folder_id=parent_folder_id)

        LOGGER.info(
            f'UploadService created for user {user_id}',
            extra={'user_id': user_id, 'parent_folder_id': parent_folder_id},
        )

        return service
