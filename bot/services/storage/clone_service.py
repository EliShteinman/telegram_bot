"""
Clone Service - High-level orchestration for cloning files and folders.

This service handles the complex logic of recursively cloning entire folder
structures with all their contents.
"""

import logging
from typing import TYPE_CHECKING, Any, Optional

from googleapiclient.errors import HttpError

from bot.core.exceptions import ValidationError
from bot.domain.models import DriveFile
from bot.services.storage.google_drive_client import GoogleDriveClient

if TYPE_CHECKING:
    from bot.services.auth.credential_store import CredentialStore

LOGGER = logging.getLogger(__name__)

# Google Drive folder MIME type
FOLDER_MIME_TYPE = 'application/vnd.google-apps.folder'


class CloneService:
    """
    High-level service for cloning files and folders.

    This service orchestrates clone operations by:
    - Copying individual files
    - Recursively cloning entire folder structures
    - Tracking cloned items
    - Providing detailed logging for debugging

    The service handles the complexity of recursive folder cloning,
    creating new folders and copying all contents while maintaining
    the directory structure.

    Thread Safety:
        This service is not thread-safe due to the underlying GoogleDriveClient.
        Each user should have their own CloneService instance.

    Observability:
        - DEBUG: Each step of recursion, file copies
        - INFO: Clone operations started/completed
        - WARNING: Empty folders, permission issues
        - ERROR: API failures with full details
    """

    def __init__(self, client: GoogleDriveClient) -> None:
        """
        Initialize the clone service.

        Args:
            client: GoogleDriveClient instance for API operations

        Raises:
            ValueError: If client is None
        """
        self._validate_client(client)
        self._client = client
        LOGGER.debug('CloneService initialized')

    def _validate_client(self, client: GoogleDriveClient) -> None:
        """Validate that client is not None."""
        if client is None:
            LOGGER.error('Attempted to initialize CloneService with None client')
            raise ValidationError('client cannot be None')

    async def clone_file(
        self,
        file_id: str,
        dest_parent_id: str,
        new_name: str | None = None,
    ) -> DriveFile:
        """
        Clone a single file to a new location.

        This creates a copy of the file in the destination folder.
        For folders, use clone_folder() instead.

        Args:
            file_id: ID of the file to clone
            dest_parent_id: Destination parent folder ID
            new_name: Optional new name for the clone

        Returns:
            DriveFile domain model of the cloned file

        Raises:
            ValueError: If file_id or dest_parent_id are empty
            HttpError: If API call fails
        """
        self._validate_clone_params(file_id, dest_parent_id)
        self._log_clone_start(file_id, dest_parent_id, new_name)

        try:
            result = await self._execute_file_copy(file_id, dest_parent_id, new_name)
            cloned_file = self._convert_to_domain_model(result)
            self._log_clone_success(file_id, cloned_file)
            return cloned_file
        except HttpError as e:
            self._handle_http_error(e, file_id, 'clone file')
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, file_id, 'clone file')
            raise  # For mypy

    def _validate_clone_params(self, file_id: str, dest_parent_id: str) -> None:
        """Validate file clone parameters."""
        if not file_id:
            raise ValidationError('file_id cannot be empty')
        if not dest_parent_id:
            raise ValidationError('dest_parent_id cannot be empty')

    def _log_clone_start(self, file_id: str, dest_parent_id: str, new_name: str | None) -> None:
        """Log the start of a file clone operation."""
        LOGGER.info(
            f'Cloning file {file_id} to parent {dest_parent_id}',
            extra={'file_id': file_id, 'dest_parent_id': dest_parent_id, 'new_name': new_name},
        )

    async def _execute_file_copy(
        self, file_id: str, dest_parent_id: str, new_name: str | None
    ) -> dict[str, Any]:
        """Execute the file copy operation via client."""
        return await self._client.copy_file(
            file_id=file_id, dest_parent_id=dest_parent_id, new_name=new_name
        )

    def _convert_to_domain_model(self, result: dict[str, Any]) -> DriveFile:
        """Convert API result to DriveFile domain model."""
        return DriveFile(
            id=result['id'],
            name=result.get('name', 'Unnamed'),
            mime_type=result.get('mimeType', 'application/octet-stream'),
            size=int(result.get('size', 0)) if result.get('size') else None,
            created_time=result.get('createdTime'),
            modified_time=result.get('modifiedTime'),
        )

    def _log_clone_success(self, source_id: str, cloned_file: DriveFile) -> None:
        """Log successful file clone operation."""
        LOGGER.info(
            f'File cloned successfully: {source_id} -> {cloned_file.id}',
            extra={
                'source_file_id': source_id,
                'cloned_file_id': cloned_file.id,
                'cloned_file_name': cloned_file.name,
            },
        )

    def _handle_http_error(self, error: HttpError, item_id: str, operation: str) -> None:
        """Handle HTTP errors from API calls."""
        LOGGER.error(
            f'Failed to {operation} {item_id}: {error}',
            exc_info=True,
            extra={'error_code': error.resp.status, 'item_id': item_id},
        )
        raise

    def _handle_generic_error(self, error: Exception, item_id: str, operation: str) -> None:
        """Handle generic exceptions during operations."""
        LOGGER.error(
            f'Unexpected error during {operation} {item_id}: {error}',
            exc_info=True,
            extra={'error_type': type(error).__name__, 'item_id': item_id},
        )
        raise

    async def clone_folder(
        self,
        folder_id: str,
        dest_parent_id: str,
        new_name: str | None = None,
    ) -> DriveFile:
        """
        Clone an entire folder recursively.

        This creates a new folder in the destination and recursively copies
        all files and subfolders, maintaining the directory structure.

        Args:
            folder_id: ID of the folder to clone
            dest_parent_id: Destination parent folder ID
            new_name: Optional new name for the cloned folder

        Returns:
            DriveFile domain model of the cloned folder

        Raises:
            ValueError: If folder_id or dest_parent_id are empty
            HttpError: If API call fails
        """
        self._validate_folder_params(folder_id, dest_parent_id)
        self._log_folder_clone_start(folder_id, dest_parent_id, new_name)

        try:
            source_metadata = await self._fetch_source_metadata(folder_id)
            self._verify_is_folder(source_metadata, folder_id)
            folder_name = self._determine_folder_name(source_metadata, new_name)
            new_folder_id = await self._create_destination_folder(folder_name, dest_parent_id)
            self._log_folder_created(folder_id, new_folder_id, folder_name)
            children = await self._fetch_folder_children(folder_id)
            self._warn_if_empty(folder_id, folder_name, children)
            await self._clone_all_children(children, new_folder_id)
            result = self._build_folder_result(new_folder_id, folder_name)
            self._log_folder_success(folder_id, new_folder_id, folder_name, len(children))
            return result
        except HttpError as e:
            self._handle_http_error(e, folder_id, 'clone folder')
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, folder_id, 'clone folder')
            raise  # For mypy

    def _validate_folder_params(self, folder_id: str, dest_parent_id: str) -> None:
        """Validate folder clone parameters."""
        if not folder_id:
            raise ValidationError('folder_id cannot be empty')
        if not dest_parent_id:
            raise ValidationError('dest_parent_id cannot be empty')

    def _log_folder_clone_start(
        self, folder_id: str, dest_parent_id: str, new_name: str | None
    ) -> None:
        """Log the start of folder clone operation."""
        LOGGER.info(
            f'Cloning folder {folder_id} to parent {dest_parent_id}',
            extra={'folder_id': folder_id, 'dest_parent_id': dest_parent_id, 'new_name': new_name},
        )

    async def _fetch_source_metadata(self, folder_id: str) -> dict[str, Any]:
        """Fetch metadata for the source folder."""
        return await self._client.get_file_metadata(file_id=folder_id, fields='id, name, mimeType')

    def _verify_is_folder(self, metadata: dict[str, Any], folder_id: str) -> None:
        """Verify that the item is actually a folder."""
        if metadata.get('mimeType') != FOLDER_MIME_TYPE:
            raise ValidationError(
                f'File {folder_id} is not a folder (mimeType: {metadata.get("mimeType")})'
            )

    def _determine_folder_name(self, metadata: dict[str, Any], new_name: str | None) -> str:
        """Determine the name for the destination folder."""
        return new_name if new_name else metadata.get('name', 'Unnamed Folder')

    async def _create_destination_folder(self, folder_name: str, dest_parent_id: str) -> str:
        """Create the destination folder and return its ID."""
        new_folder_metadata = await self._client.create_file(
            name=folder_name, mime_type=FOLDER_MIME_TYPE, parent_id=dest_parent_id
        )
        folder_id: str = new_folder_metadata['id']
        return folder_id

    def _log_folder_created(self, source_id: str, new_id: str, folder_name: str) -> None:
        """Log successful folder creation."""
        LOGGER.debug(
            f'Created destination folder: {folder_name} (ID: {new_id})',
            extra={
                'source_folder_id': source_id,
                'new_folder_id': new_id,
                'folder_name': folder_name,
            },
        )

    async def _fetch_folder_children(self, folder_id: str) -> list[dict[str, Any]]:
        """Fetch all children of the source folder."""
        return await self._client.list_files(
            folder_id=folder_id, fields='files(id, name, mimeType, size)'
        )

    def _warn_if_empty(
        self, folder_id: str, folder_name: str, children: list[dict[str, Any]]
    ) -> None:
        """Log a warning if the folder is empty."""
        if not children:
            LOGGER.warning(
                f'Folder {folder_id} is empty',
                extra={'folder_id': folder_id, 'folder_name': folder_name},
            )

    async def _clone_all_children(
        self, children: list[dict[str, Any]], dest_folder_id: str
    ) -> None:
        """Clone all children (files and subfolders) to destination."""
        for child in children:
            await self._clone_single_child(child, dest_folder_id)

    async def _clone_single_child(self, child: dict[str, Any], dest_folder_id: str) -> None:
        """Clone a single child item (file or folder)."""
        child_id = child['id']
        child_name = child.get('name', 'Unnamed')
        child_mime_type = child.get('mimeType')

        self._log_child_processing(child_id, child_name, child_mime_type, dest_folder_id)

        if child_mime_type == FOLDER_MIME_TYPE:
            await self._clone_child_folder(child_id, child_name, dest_folder_id)
        else:
            await self._clone_child_file(child_id, child_name, dest_folder_id)

    def _log_child_processing(
        self, child_id: str, child_name: str, mime_type: str | None, parent_id: str
    ) -> None:
        """Log the processing of a child item."""
        LOGGER.debug(
            f'Processing child: {child_name} (ID: {child_id}, type: {mime_type})',
            extra={
                'child_id': child_id,
                'child_name': child_name,
                'child_mime_type': mime_type,
                'parent_folder_id': parent_id,
            },
        )

    async def _clone_child_folder(
        self, child_id: str, child_name: str, dest_folder_id: str
    ) -> None:
        """Clone a child folder recursively."""
        LOGGER.debug(
            f'Recursively cloning subfolder: {child_name}',
            extra={'subfolder_id': child_id, 'subfolder_name': child_name},
        )
        await self.clone_folder(folder_id=child_id, dest_parent_id=dest_folder_id)

    async def _clone_child_file(self, child_id: str, child_name: str, dest_folder_id: str) -> None:
        """Clone a child file."""
        LOGGER.debug(
            f'Cloning file: {child_name}',
            extra={'file_id': child_id, 'file_name': child_name},
        )
        await self.clone_file(file_id=child_id, dest_parent_id=dest_folder_id)

    def _build_folder_result(self, folder_id: str, folder_name: str) -> DriveFile:
        """Build the DriveFile result for the cloned folder."""
        return DriveFile(
            id=folder_id,
            name=folder_name,
            mime_type=FOLDER_MIME_TYPE,
            size=None,
            created_time=None,
            modified_time=None,
        )

    def _log_folder_success(
        self, source_id: str, new_id: str, folder_name: str, item_count: int
    ) -> None:
        """Log successful folder clone operation."""
        LOGGER.info(
            f'Folder cloned successfully: {source_id} -> {new_id} ({item_count} items)',
            extra={
                'source_folder_id': source_id,
                'cloned_folder_id': new_id,
                'folder_name': folder_name,
                'item_count': item_count,
            },
        )

    @classmethod
    async def create_for_user(
        cls, user_id: int, credential_store: 'CredentialStore'
    ) -> Optional['CloneService']:
        """
        Factory method to create a CloneService for a specific user.

        Args:
            user_id: Telegram user ID
            credential_store: CredentialStore instance

        Returns:
            CloneService instance, or None if user has no credentials
        """
        LOGGER.debug(f'Creating CloneService for user {user_id}')
        credentials = await credential_store.get(user_id)

        if credentials is None:
            return cls._handle_no_credentials(user_id)

        return cls._create_service_instance(credentials, user_id)

    @staticmethod
    def _handle_no_credentials(user_id: int) -> None:
        """Handle case when user has no credentials."""
        LOGGER.warning(
            f'Cannot create CloneService for user {user_id}: no credentials found',
            extra={'user_id': user_id},
        )
        return None

    @classmethod
    def _create_service_instance(cls, credentials: Any, user_id: int) -> 'CloneService':
        """Create and return a CloneService instance."""
        client = GoogleDriveClient(credentials=credentials)
        service = cls(client=client)

        LOGGER.info(
            f'CloneService created for user {user_id}',
            extra={'user_id': user_id},
        )

        return service
