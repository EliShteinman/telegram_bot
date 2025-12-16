"""
Clone Service - High-level orchestration for cloning files and folders.

This service handles the complex logic of recursively cloning entire folder
structures with all their contents.
"""
import logging
from typing import Optional

from googleapiclient.errors import HttpError

from bot.domain.models import DriveFile
from bot.services.storage.google_drive_client import GoogleDriveClient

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

    Example Usage:
        ```python
        # Initialize with client
        client = GoogleDriveClient(credentials=creds)
        clone_service = CloneService(client=client)

        # Clone a single file
        cloned_file = await clone_service.clone_file(
            file_id='abc123',
            dest_parent_id='folder456',
            new_name='Copy of Document.txt'
        )
        print(f"Cloned: {cloned_file.name} (ID: {cloned_file.id})")

        # Clone an entire folder (recursive)
        cloned_folder = await clone_service.clone_folder(
            folder_id='xyz789',
            dest_parent_id='root',
            new_name='Backup'
        )
        print(f"Cloned folder: {cloned_folder.name}")
        ```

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

        Example:
            ```python
            creds = await credential_store.get(user_id=123)
            client = GoogleDriveClient(credentials=creds)
            service = CloneService(client=client)
            ```

        Observability:
            - DEBUG: Service initialization
        """
        if client is None:
            LOGGER.error('Attempted to initialize CloneService with None client')
            raise ValueError('client cannot be None')

        self._client = client

        LOGGER.debug('CloneService initialized')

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

        Example:
            ```python
            # Clone file
            cloned = await service.clone_file(
                file_id='abc123',
                dest_parent_id='folder456'
            )

            # Clone with new name
            cloned = await service.clone_file(
                file_id='abc123',
                dest_parent_id='folder456',
                new_name='Copy of Document.txt'
            )
            ```

        Observability:
            - DEBUG: Clone operation details
            - INFO: File cloned successfully
            - ERROR: API failures
        """
        if not file_id:
            raise ValueError('file_id cannot be empty')
        if not dest_parent_id:
            raise ValueError('dest_parent_id cannot be empty')

        LOGGER.info(
            f'Cloning file {file_id} to parent {dest_parent_id}',
            extra={
                'file_id': file_id,
                'dest_parent_id': dest_parent_id,
                'new_name': new_name,
            },
        )

        try:
            # Copy the file
            result = await self._client.copy_file(
                file_id=file_id,
                dest_parent_id=dest_parent_id,
                new_name=new_name,
            )

            # Convert to DriveFile domain model
            cloned_file = DriveFile(
                id=result['id'],
                name=result.get('name', 'Unnamed'),
                mime_type=result.get('mimeType', 'application/octet-stream'),
                size=int(result.get('size', 0)) if result.get('size') else None,
                created_time=result.get('createdTime'),
                modified_time=result.get('modifiedTime'),
            )

            LOGGER.info(
                f'File cloned successfully: {file_id} -> {cloned_file.id}',
                extra={
                    'source_file_id': file_id,
                    'cloned_file_id': cloned_file.id,
                    'cloned_file_name': cloned_file.name,
                },
            )

            return cloned_file

        except HttpError as e:
            LOGGER.error(
                f'Failed to clone file {file_id}: {e}',
                exc_info=True,
                extra={'error_code': e.resp.status, 'file_id': file_id},
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error cloning file {file_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__, 'file_id': file_id},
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

        Example:
            ```python
            # Clone entire folder
            cloned = await service.clone_folder(
                folder_id='xyz789',
                dest_parent_id='root'
            )

            # Clone with new name
            cloned = await service.clone_folder(
                folder_id='xyz789',
                dest_parent_id='root',
                new_name='Backup 2024'
            )
            ```

        Observability:
            - DEBUG: Each recursion step, subfolder creation
            - INFO: Folder clone started/completed
            - WARNING: Empty folders
            - ERROR: API failures
        """
        if not folder_id:
            raise ValueError('folder_id cannot be empty')
        if not dest_parent_id:
            raise ValueError('dest_parent_id cannot be empty')

        LOGGER.info(
            f'Cloning folder {folder_id} to parent {dest_parent_id}',
            extra={
                'folder_id': folder_id,
                'dest_parent_id': dest_parent_id,
                'new_name': new_name,
            },
        )

        try:
            # Get source folder metadata to get its name
            source_metadata = await self._client.get_file_metadata(
                file_id=folder_id,
                fields='id, name, mimeType'
            )

            # Verify it's actually a folder
            if source_metadata.get('mimeType') != FOLDER_MIME_TYPE:
                raise ValueError(
                    f'File {folder_id} is not a folder (mimeType: {source_metadata.get("mimeType")})'
                )

            # Use new_name if provided, otherwise use source folder name
            folder_name = new_name if new_name else source_metadata.get('name', 'Unnamed Folder')

            # Create the new folder in destination
            new_folder_metadata = await self._client.create_file(
                name=folder_name,
                mime_type=FOLDER_MIME_TYPE,
                parent_id=dest_parent_id,
            )

            new_folder_id = new_folder_metadata['id']

            LOGGER.debug(
                f'Created destination folder: {folder_name} (ID: {new_folder_id})',
                extra={
                    'source_folder_id': folder_id,
                    'new_folder_id': new_folder_id,
                    'folder_name': folder_name,
                },
            )

            # List all children in source folder
            children = await self._client.list_files(
                folder_id=folder_id,
                fields='files(id, name, mimeType, size)',
            )

            if not children:
                LOGGER.warning(
                    f'Folder {folder_id} is empty',
                    extra={'folder_id': folder_id, 'folder_name': folder_name},
                )

            # Recursively clone each child
            for child in children:
                child_id = child['id']
                child_name = child.get('name', 'Unnamed')
                child_mime_type = child.get('mimeType')

                LOGGER.debug(
                    f'Processing child: {child_name} (ID: {child_id}, type: {child_mime_type})',
                    extra={
                        'child_id': child_id,
                        'child_name': child_name,
                        'child_mime_type': child_mime_type,
                        'parent_folder_id': new_folder_id,
                    },
                )

                if child_mime_type == FOLDER_MIME_TYPE:
                    # Recursively clone subfolder
                    LOGGER.debug(
                        f'Recursively cloning subfolder: {child_name}',
                        extra={'subfolder_id': child_id, 'subfolder_name': child_name},
                    )
                    await self.clone_folder(
                        folder_id=child_id,
                        dest_parent_id=new_folder_id,
                        new_name=None,  # Keep original name for subfolders
                    )
                else:
                    # Clone file
                    LOGGER.debug(
                        f'Cloning file: {child_name}',
                        extra={'file_id': child_id, 'file_name': child_name},
                    )
                    await self.clone_file(
                        file_id=child_id,
                        dest_parent_id=new_folder_id,
                        new_name=None,  # Keep original name for files
                    )

            # Create DriveFile for the cloned folder
            cloned_folder = DriveFile(
                id=new_folder_id,
                name=folder_name,
                mime_type=FOLDER_MIME_TYPE,
                size=None,  # Folders don't have size
                created_time=new_folder_metadata.get('createdTime'),
                modified_time=new_folder_metadata.get('modifiedTime'),
            )

            LOGGER.info(
                f'Folder cloned successfully: {folder_id} -> {new_folder_id} '
                f'({len(children)} items)',
                extra={
                    'source_folder_id': folder_id,
                    'cloned_folder_id': new_folder_id,
                    'folder_name': folder_name,
                    'item_count': len(children),
                },
            )

            return cloned_folder

        except HttpError as e:
            LOGGER.error(
                f'Failed to clone folder {folder_id}: {e}',
                exc_info=True,
                extra={'error_code': e.resp.status, 'folder_id': folder_id},
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error cloning folder {folder_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__, 'folder_id': folder_id},
            )
            raise
