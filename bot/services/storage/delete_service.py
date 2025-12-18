"""
Delete Service - High-level orchestration for file deletion and trash management.

This service provides business logic for deleting files and managing trash,
with proper error handling and user-friendly result formatting.
"""

import logging
from typing import TYPE_CHECKING, Any, Optional

from googleapiclient.errors import HttpError

from bot.core.exceptions import DrivePermissionError, ValidationError
from bot.core.messages import Messages
from bot.services.storage.google_drive_client import GoogleDriveClient

if TYPE_CHECKING:
    from bot.services.auth.credential_store import CredentialStore

LOGGER = logging.getLogger(__name__)


class DeleteService:
    """
    High-level service for file deletion and trash management.

    This service orchestrates delete operations by:
    - Validating file IDs
    - Handling deletion with proper error handling
    - Managing trash operations
    - Providing user-friendly error messages

    Example Usage:
        ```python
        # Initialize with client
        client = GoogleDriveClient(credentials=creds)
        delete_service = DeleteService(client=client)

        # Delete a file
        success = await delete_service.delete_file(file_id='abc123')
        if success:
            print("File deleted successfully")
        else:
            print("File not found")

        # Empty trash
        success = await delete_service.empty_trash()
        if success:
            print("Trash emptied")
        ```

    Thread Safety:
        This service is not thread-safe due to the underlying GoogleDriveClient.
        Each user should have their own DeleteService instance.

    Observability:
        - DEBUG: Operation details, validation
        - INFO: Successful operations
        - WARNING: File not found, permission errors
        - ERROR: API failures with full details
    """

    def __init__(self, client: GoogleDriveClient) -> None:
        """
        Initialize the delete service.

        Args:
            client: GoogleDriveClient instance for API operations

        Raises:
            ValueError: If client is None

        Example:
            ```python
            creds = await credential_store.get(user_id=123)
            client = GoogleDriveClient(credentials=creds)
            service = DeleteService(client=client)
            ```

        Observability:
            - DEBUG: Service initialization
        """
        if client is None:
            LOGGER.error('Attempted to initialize DeleteService with None client')
            raise ValidationError('client cannot be None')

        self._client = client

        LOGGER.debug('DeleteService initialized')

    async def delete_file(self, file_id: str) -> bool:
        """
        Delete a file or folder from Google Drive.

        This moves the file to trash. The file can be recovered from trash
        unless empty_trash() is called.

        Args:
            file_id: Google Drive file/folder ID to delete

        Returns:
            True if deletion succeeded, False if file not found

        Example:
            ```python
            # Delete a file
            success = await service.delete_file(file_id='abc123')
            if success:
                print("File deleted")
            else:
                print("File not found")
            ```

        Observability:
            - DEBUG: Delete operation initiated
            - INFO: File deleted successfully
            - WARNING: File not found, permission denied
            - ERROR: API failures
        """
        if not file_id:
            LOGGER.warning('Delete attempted with empty file_id')
            raise ValidationError('file_id cannot be empty')

        LOGGER.info(f'Deleting file: {file_id}', extra={'file_id': file_id})

        try:
            deleted = await self._client.delete_file(file_id)

            if deleted:
                LOGGER.info(f'File deleted successfully: {file_id}', extra={'file_id': file_id})
            else:
                LOGGER.warning(
                    f'File not found for deletion: {file_id}',
                    extra={'file_id': file_id},
                )

            return deleted

        except HttpError as e:
            if e.resp.status == 403:
                LOGGER.warning(
                    f'Permission denied when deleting file {file_id}',
                    extra={'file_id': file_id, 'error_code': 403},
                )
                error_msg = Messages.DELETE_INSUFFICIENT_PERMISSIONS.format(file_id)
                raise DrivePermissionError(error_msg) from e
            else:
                LOGGER.error(
                    f'HTTP error during deletion of {file_id}: {e}',
                    exc_info=True,
                    extra={'error_code': e.resp.status, 'file_id': file_id},
                )
                raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error during deletion of {file_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__, 'file_id': file_id},
            )
            raise

    async def empty_trash(self) -> bool:
        """
        Empty the Google Drive trash.

        This permanently deletes all files in the trash. This operation
        cannot be undone.

        Returns:
            True if trash was emptied successfully

        Example:
            ```python
            # Empty trash
            success = await service.empty_trash()
            if success:
                print("Trash emptied - all deleted files permanently removed")
            ```

        Observability:
            - DEBUG: Empty trash operation initiated
            - INFO: Trash emptied successfully
            - ERROR: API failures
        """
        LOGGER.info('Emptying trash')

        try:
            success = await self._client.empty_trash()

            LOGGER.info('Trash emptied successfully')

            return success

        except HttpError as e:
            LOGGER.error(
                f'HTTP error during empty trash: {e}',
                exc_info=True,
                extra={'error_code': e.resp.status},
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error during empty trash: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    @classmethod
    async def create_for_user(
        cls, user_id: int, credential_store: 'CredentialStore'
    ) -> Optional['DeleteService']:
        """
        Factory method to create a DeleteService for a specific user.

        Args:
            user_id: Telegram user ID
            credential_store: CredentialStore instance

        Returns:
            DeleteService instance, or None if user has no credentials
        """
        LOGGER.debug(f'Creating DeleteService for user {user_id}')
        credentials = await credential_store.get(user_id)

        if credentials is None:
            return cls._handle_no_credentials(user_id)

        return cls._create_service_instance(credentials, user_id)

    @staticmethod
    def _handle_no_credentials(user_id: int) -> None:
        """Handle case when user has no credentials."""
        LOGGER.warning(
            f'Cannot create DeleteService for user {user_id}: no credentials found',
            extra={'user_id': user_id},
        )
        return None

    @classmethod
    def _create_service_instance(cls, credentials: Any, user_id: int) -> 'DeleteService':
        """Create and return a DeleteService instance."""
        client = GoogleDriveClient(credentials=credentials)
        service = cls(client=client)

        LOGGER.info(
            f'DeleteService created for user {user_id}',
            extra={'user_id': user_id},
        )

        return service
