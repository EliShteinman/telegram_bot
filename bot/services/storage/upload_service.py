"""
Upload Service - High-level orchestration for file uploads to Google Drive.

This service implements the IStorageProvider protocol and provides business
logic for uploading files with progress tracking, error handling, and
result formatting.
"""
import asyncio
import logging
from mimetypes import guess_type
from pathlib import Path
from typing import Callable, Optional

from google.oauth2.credentials import Credentials
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from bot.domain.models import UploadResult
from bot.services.storage.google_drive_client import GoogleDriveClient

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

    The service implements IStorageProvider protocol, allowing it to be
    used interchangeably with other storage providers via dependency injection.

    Example Usage:
        ```python
        # Initialize with credentials
        creds = await credential_store.get(user_id=123)
        client = GoogleDriveClient(credentials=creds)
        upload_service = UploadService(client=client, parent_folder_id='root')

        # Simple upload
        result = await upload_service.upload_file(
            local_path='/tmp/document.pdf',
            display_name='My Document.pdf'
        )

        if result.success:
            print(f"Uploaded! File ID: {result.file_id}")
        else:
            print(f"Failed: {result.error_message}")

        # Upload with progress tracking
        def on_progress(uploaded: int, total: int):
            percent = (uploaded / total) * 100
            print(f"Progress: {percent:.1f}%")

        result = await upload_service.upload_file(
            local_path='/tmp/large_file.zip',
            display_name='backup.zip',
            progress_callback=on_progress
        )
        ```

    Thread Safety:
        This service is not thread-safe due to the underlying GoogleDriveClient.
        Each user should have their own UploadService instance.

    Observability:
        - DEBUG: Upload details, chunk progress
        - INFO: Upload started, completed
        - WARNING: Validation failures, rate limits
        - ERROR: Upload failures with full details
    """

    # Chunk size for resumable uploads (10 MB)
    # Smaller chunks = more frequent progress updates, more API calls
    # Larger chunks = fewer API calls, less frequent updates
    CHUNK_SIZE = 10 * 1024 * 1024  # 10 MB

    def __init__(
        self, client: GoogleDriveClient, parent_folder_id: str = 'root'
    ) -> None:
        """
        Initialize the upload service.

        Args:
            client: GoogleDriveClient instance for API operations
            parent_folder_id: Default parent folder ID for uploads

        Raises:
            ValueError: If client is None

        Example:
            ```python
            creds = await credential_store.get(user_id=123)
            client = GoogleDriveClient(credentials=creds)
            service = UploadService(client=client, parent_folder_id='abc123')
            ```

        Observability:
            - DEBUG: Service initialization
        """
        if client is None:
            LOGGER.error('Attempted to initialize UploadService with None client')
            raise ValueError('client cannot be None')

        self._client = client
        self._parent_folder_id = parent_folder_id

        LOGGER.debug(
            f'UploadService initialized with parent_folder_id={parent_folder_id}'
        )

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

        This method:
        1. Validates the file path and parameters
        2. Determines the MIME type if not provided
        3. Creates a resumable upload with chunking
        4. Tracks progress and invokes callback periodically
        5. Handles errors and returns structured result

        Args:
            local_path: Absolute path to the file to upload
            display_name: Name to display in Google Drive
            parent_id: Parent folder ID (default: 'root')
            mime_type: MIME type (auto-detected if None)
            progress_callback: Optional callback for progress updates
                Signature: (bytes_uploaded: int, total_bytes: int) -> None

        Returns:
            UploadResult with success status and file_id or error_message

        Example:
            ```python
            # Basic upload
            result = await service.upload_file(
                local_path='/tmp/doc.pdf',
                display_name='Document.pdf'
            )

            # Upload with progress tracking
            def progress(uploaded, total):
                percent = (uploaded / total) * 100
                print(f"{percent:.1f}%")

            result = await service.upload_file(
                local_path='/tmp/large.zip',
                display_name='backup.zip',
                parent_id='folder_id_123',
                progress_callback=progress
            )
            ```

        Observability:
            - DEBUG: Upload parameters, chunk progress
            - INFO: Upload started, completed with file ID
            - WARNING: Validation errors, quota warnings
            - ERROR: Upload failures with exception details
        """
        # Use instance parent_folder_id if parent_id is 'root'
        if parent_id == 'root':
            parent_id = self._parent_folder_id

        LOGGER.info(
            f'Starting upload: local_path={local_path}, display_name={display_name}, '
            f'parent_id={parent_id}'
        )

        # Validation
        file_path = Path(local_path)

        if not file_path.exists():
            error_msg = f'File not found: {local_path}'
            LOGGER.warning(error_msg, extra={'local_path': local_path})
            return UploadResult(success=False, error_message=error_msg)

        if not file_path.is_file():
            error_msg = f'Path is not a file: {local_path}'
            LOGGER.warning(error_msg, extra={'local_path': local_path})
            return UploadResult(success=False, error_message=error_msg)

        if not display_name:
            error_msg = 'display_name cannot be empty'
            LOGGER.warning(error_msg)
            return UploadResult(success=False, error_message=error_msg)

        # Get file size for progress tracking
        file_size = file_path.stat().st_size

        # Determine MIME type
        if mime_type is None:
            detected_mime = guess_type(str(file_path))[0]
            mime_type = detected_mime if detected_mime else 'application/octet-stream'

        LOGGER.debug(
            f'Upload details: size={file_size} bytes, mime_type={mime_type}',
            extra={
                'file_size': file_size,
                'mime_type': mime_type,
                'display_name': display_name,
            },
        )

        try:
            # Create MediaFileUpload with resumable protocol
            media = MediaFileUpload(
                str(file_path),
                mimetype=mime_type,
                chunksize=self.CHUNK_SIZE,
                resumable=True,
            )

            # Prepare file upload with progress tracking
            result = await self._upload_with_progress(
                media=media,
                display_name=display_name,
                mime_type=mime_type,
                parent_id=parent_id,
                file_size=file_size,
                progress_callback=progress_callback,
            )

            LOGGER.info(
                f'Upload completed successfully: {display_name} (ID: {result.file_id})',
                extra={
                    'file_id': result.file_id,
                    'display_name': display_name,
                    'file_size': file_size,
                },
            )

            return result

        except HttpError as e:
            error_msg = self._format_http_error(e)
            LOGGER.error(
                f'HTTP error during upload of {display_name}: {error_msg}',
                exc_info=True,
                extra={
                    'error_code': e.resp.status,
                    'display_name': display_name,
                    'file_size': file_size,
                },
            )
            return UploadResult(success=False, error_message=error_msg)

        except Exception as e:
            error_msg = f'Unexpected error: {str(e)}'
            LOGGER.error(
                f'Unexpected error during upload of {display_name}: {error_msg}',
                exc_info=True,
                extra={'error_type': type(e).__name__, 'display_name': display_name},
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

        This internal method handles the resumable upload protocol:
        1. Initiates the upload request
        2. Uploads chunks sequentially
        3. Tracks progress and invokes callback
        4. Returns result when complete

        Args:
            media: MediaFileUpload object
            display_name: File name for Drive
            mime_type: MIME type
            parent_id: Parent folder ID
            file_size: Total file size in bytes
            progress_callback: Optional progress callback

        Returns:
            UploadResult with file_id on success

        Raises:
            HttpError: If upload fails
            Exception: For other errors
        """
        LOGGER.debug(
            f'Initiating chunked upload: {display_name} ({file_size} bytes)',
            extra={'display_name': display_name, 'file_size': file_size},
        )

        # Prepare metadata
        file_metadata = {
            'name': display_name,
            'mimeType': mime_type,
            'parents': [parent_id],
            'description': 'Uploaded via Telegram Bot',
        }

        # Create upload request
        # Note: We need to use the underlying service directly for resumable uploads
        # This is executed synchronously in a thread pool via execute_async
        def _perform_upload() -> str:
            """Execute the chunked upload synchronously."""
            request = self._client._service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id',
                supportsAllDrives=True,
            )

            response = None
            last_progress = 0

            # Upload chunks
            while response is None:
                status, response = request.next_chunk()

                if status:
                    # Calculate progress
                    progress = status.progress()
                    bytes_uploaded = int(progress * file_size)

                    # Log chunk progress
                    if int(progress * 100) != last_progress:
                        last_progress = int(progress * 100)
                        LOGGER.debug(
                            f'Upload progress: {last_progress}% ({bytes_uploaded}/{file_size} bytes)',
                            extra={
                                'progress_percent': last_progress,
                                'bytes_uploaded': bytes_uploaded,
                                'file_size': file_size,
                            },
                        )

                    # Invoke callback if provided
                    if progress_callback:
                        try:
                            progress_callback(bytes_uploaded, file_size)
                        except Exception as callback_error:
                            LOGGER.warning(
                                f'Progress callback raised exception: {callback_error}',
                                exc_info=True,
                            )

            # Upload complete
            file_id: str = response.get('id')
            if not file_id:
                raise ValueError('Upload completed but no file ID returned')

            return file_id

        # Execute upload in thread pool
        file_id = await self._client.execute_async(_perform_upload)

        return UploadResult(success=True, file_id=file_id)

    def _format_http_error(self, error: HttpError) -> str:
        """
        Format HttpError into user-friendly error message.

        Args:
            error: HttpError from Google API

        Returns:
            Formatted error message string

        Example:
            "Rate limit exceeded. Please try again later."
            "Insufficient permissions to access folder."
            "Network error: 503 Service Unavailable"
        """
        status_code = error.resp.status

        # Common error codes
        if status_code == 403:
            return 'Permission denied. Check folder access and API quota.'
        elif status_code == 404:
            return 'Parent folder not found. Please check the folder ID.'
        elif status_code == 429:
            return 'Rate limit exceeded. Please try again later.'
        elif status_code == 500:
            return 'Google Drive server error. Please try again later.'
        elif status_code == 503:
            return 'Google Drive service unavailable. Please try again later.'
        else:
            # Generic error message
            return f'Upload failed: HTTP {status_code}'

    @classmethod
    async def create_for_user(
        cls, user_id: int, credential_store: 'CredentialStore', parent_folder_id: str = 'root'  # type: ignore[name-defined]
    ) -> Optional['UploadService']:
        """
        Factory method to create an UploadService for a specific user.

        This convenience method retrieves credentials and initializes
        the service in one step.

        Args:
            user_id: Telegram user ID
            credential_store: CredentialStore instance
            parent_folder_id: Default parent folder ID

        Returns:
            UploadService instance, or None if user has no credentials

        Example:
            ```python
            store = CredentialStore()
            service = await UploadService.create_for_user(
                user_id=123,
                credential_store=store,
                parent_folder_id='abc123'
            )

            if service:
                result = await service.upload_file(...)
            else:
                print("User not authenticated")
            ```

        Observability:
            - DEBUG: Service creation attempt
            - INFO: Service created successfully
            - WARNING: User has no credentials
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
