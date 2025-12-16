"""
IStorageProvider protocol - Contract for cloud storage providers.

This protocol defines the interface that all storage providers (Google Drive,
Dropbox, S3, etc.) must implement. It enables the application to work with
any storage backend without tight coupling to a specific implementation.
"""
from typing import Protocol

from bot.domain.models import DriveFile, UploadResult


class IStorageProvider(Protocol):
    """
    Protocol for cloud storage providers.

    This protocol defines the minimum interface that any storage provider
    must implement to be compatible with the application. Implementations
    can add provider-specific methods, but must provide these core operations.

    The protocol uses async methods to support non-blocking I/O operations,
    which is critical for a Telegram bot handling multiple users concurrently.

    Example Implementation:
        ```python
        class GoogleDriveProvider:
            async def upload_file(
                self,
                local_path: str,
                display_name: str,
                parent_id: str = "root",
                mime_type: str | None = None
            ) -> UploadResult:
                # Implementation here
                ...

            async def delete_file(self, file_id: str) -> bool:
                # Implementation here
                ...

            async def get_file_metadata(self, file_id: str) -> DriveFile:
                # Implementation here
                ...

            async def clone_file(
                self,
                file_id: str,
                destination_parent_id: str = "root"
            ) -> DriveFile:
                # Implementation here
                ...
        ```

    Note:
        This is a Protocol (structural subtyping), not an abstract base class.
        Classes don't need to explicitly inherit from this protocol; they just
        need to implement the required methods with matching signatures.
    """

    async def upload_file(
        self,
        local_path: str,
        display_name: str,
        parent_id: str = 'root',
        mime_type: str | None = None,
    ) -> UploadResult:
        """
        Upload a local file to cloud storage.

        Args:
            local_path: Absolute path to the file on the local filesystem
            display_name: Name to display in the cloud storage (may differ from local filename)
            parent_id: Identifier of the parent folder (default: root)
            mime_type: MIME type of the file (auto-detected if None)

        Returns:
            UploadResult indicating success/failure with file metadata

        Raises:
            FileNotFoundError: If local_path does not exist
            PermissionError: If insufficient permissions to read local file
            ValueError: If display_name or parent_id is invalid
        """
        ...

    async def delete_file(self, file_id: str) -> bool:
        """
        Delete a file or folder from cloud storage.

        Args:
            file_id: Unique identifier of the file/folder to delete

        Returns:
            True if deletion succeeded, False otherwise

        Raises:
            ValueError: If file_id is invalid or empty
            PermissionError: If user lacks permission to delete the file
        """
        ...

    async def get_file_metadata(self, file_id: str) -> DriveFile:
        """
        Retrieve metadata for a file/folder without downloading it.

        Args:
            file_id: Unique identifier of the file/folder

        Returns:
            DriveFile containing all metadata

        Raises:
            ValueError: If file_id is invalid
            FileNotFoundError: If file_id does not exist
            PermissionError: If user lacks permission to access the file
        """
        ...

    async def clone_file(
        self, file_id: str, destination_parent_id: str = 'root'
    ) -> DriveFile:
        """
        Clone (copy) a file or folder to a new location.

        Args:
            file_id: Unique identifier of the file/folder to clone
            destination_parent_id: Parent folder for the cloned file (default: root)

        Returns:
            DriveFile representing the newly created clone

        Raises:
            ValueError: If file_id or destination_parent_id is invalid
            FileNotFoundError: If file_id does not exist
            PermissionError: If user lacks permission to clone the file
        """
        ...
