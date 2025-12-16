"""
Google Drive Client - Low-level wrapper around Google Drive API.

This service provides a thin abstraction over the googleapiclient library,
handling common operations like file creation, updates, and metadata retrieval.
It manages API authentication and provides async wrappers for blocking calls.
"""
import asyncio
import logging
from typing import Any, Callable, Dict, List, Optional, TypeVar

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

LOGGER = logging.getLogger(__name__)

T = TypeVar('T')


class GoogleDriveClient:
    """
    Low-level client for Google Drive API operations.

    This client wraps the googleapiclient library and provides:
    - Service initialization with OAuth credentials
    - Async wrappers for blocking API calls
    - Common file operations (create, update, get metadata, list)
    - Structured error handling for HttpError

    The client operates at the API level and doesn't handle business logic
    like progress tracking or result formatting - that's the responsibility
    of higher-level services.

    Example Usage:
        ```python
        # Initialize with user credentials
        client = GoogleDriveClient(credentials=user_creds)

        # Get file metadata
        metadata = await client.get_file_metadata(file_id='abc123')
        print(f"File: {metadata['name']}, Size: {metadata.get('size')}")

        # List files in a folder
        files = await client.list_files(folder_id='xyz789')
        for file in files:
            print(f"- {file['name']} ({file['mimeType']})")

        # Create a file
        file_metadata = await client.create_file(
            name='My Document',
            mime_type='application/vnd.google-apps.document',
            parent_id='root'
        )
        ```

    Thread Safety:
        The underlying googleapiclient service is not thread-safe.
        Each user should have their own GoogleDriveClient instance.

    Observability:
        - DEBUG: API call details, parameters
        - INFO: Successful operations
        - WARNING: Retriable errors, rate limits
        - ERROR: API failures with full HttpError details
    """

    def __init__(self, credentials: Credentials) -> None:
        """
        Initialize the Google Drive client with user credentials.

        Args:
            credentials: Google OAuth2 credentials for API access

        Raises:
            ValueError: If credentials are None or invalid

        Example:
            ```python
            creds = await credential_store.get(user_id=123)
            client = GoogleDriveClient(credentials=creds)
            ```

        Observability:
            - DEBUG: Service initialization
        """
        if credentials is None:
            LOGGER.error('Attempted to initialize GoogleDriveClient with None credentials')
            raise ValueError('credentials cannot be None')

        LOGGER.debug('Initializing Google Drive API service')

        try:
            # Build the Drive API service
            # cache_discovery=False prevents caching issues in production
            self._service = build(
                'drive', 'v3', credentials=credentials, cache_discovery=False
            )
            LOGGER.debug('Google Drive API service initialized successfully')

        except Exception as e:
            LOGGER.error(
                f'Failed to initialize Google Drive service: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def execute_async(self, func: Callable[[], T]) -> T:
        """
        Execute a blocking Google API call asynchronously.

        This method wraps synchronous googleapiclient calls to prevent
        blocking the event loop. It runs the API call in a thread pool.

        Args:
            func: Callable that performs the API operation

        Returns:
            Result of the API call

        Raises:
            HttpError: If the API call fails
            Exception: For other errors during execution

        Example:
            ```python
            result = await client.execute_async(
                lambda: self._service.files().get(fileId='123').execute()
            )
            ```

        Implementation Note:
            Uses asyncio.get_running_loop().run_in_executor() to offload
            blocking calls to a thread pool, keeping the event loop responsive.
        """
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, func)

    async def create_file(
        self,
        name: str,
        mime_type: str,
        parent_id: str = 'root',
        description: str | None = None,
        media_body: Any = None,
        supports_all_drives: bool = True,
    ) -> Dict[str, Any]:
        """
        Create a new file or folder in Google Drive.

        Args:
            name: Display name for the file/folder
            mime_type: MIME type (e.g., 'application/vnd.google-apps.folder')
            parent_id: Parent folder ID (default: 'root')
            description: Optional file description
            media_body: Optional MediaFileUpload for file content
            supports_all_drives: Whether to support shared drives

        Returns:
            File metadata dict from Drive API (contains 'id', 'name', etc.)

        Raises:
            HttpError: If the API call fails (quota, permissions, etc.)
            ValueError: If name or mime_type are empty

        Example:
            ```python
            # Create a folder
            folder = await client.create_file(
                name='My Folder',
                mime_type='application/vnd.google-apps.folder',
                parent_id='root'
            )
            folder_id = folder['id']

            # Create a file with content
            from googleapiclient.http import MediaFileUpload
            media = MediaFileUpload('local.txt', mimetype='text/plain')
            file = await client.create_file(
                name='uploaded.txt',
                mime_type='text/plain',
                media_body=media
            )
            ```

        Observability:
            - DEBUG: Operation details, parameters
            - INFO: Successful file creation
            - ERROR: API failures with error details
        """
        if not name:
            raise ValueError('name cannot be empty')
        if not mime_type:
            raise ValueError('mime_type cannot be empty')

        LOGGER.debug(
            f'Creating file: name={name}, mime_type={mime_type}, parent={parent_id}'
        )

        # Build file metadata
        file_metadata: Dict[str, Any] = {
            'name': name,
            'mimeType': mime_type,
            'parents': [parent_id],
        }

        if description:
            file_metadata['description'] = description

        try:
            # Prepare API request
            request_kwargs: Dict[str, Any] = {
                'body': file_metadata,
                'fields': 'id, name, mimeType, size, createdTime, modifiedTime',
                'supportsAllDrives': supports_all_drives,
            }

            if media_body:
                request_kwargs['media_body'] = media_body

            # Execute API call asynchronously
            result = await self.execute_async(
                lambda: self._service.files().create(**request_kwargs).execute()
            )

            LOGGER.info(
                f'File created successfully: {name} (ID: {result.get("id")})',
                extra={'file_id': result.get('id'), 'mime_type': mime_type},
            )

            return result  # type: ignore[no-any-return]

        except HttpError as e:
            LOGGER.error(
                f'Failed to create file "{name}": {e}',
                exc_info=True,
                extra={
                    'error_code': e.resp.status,
                    'mime_type': mime_type,
                    'parent_id': parent_id,
                },
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error creating file "{name}": {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def update_file(
        self,
        file_id: str,
        name: str | None = None,
        description: str | None = None,
        media_body: Any = None,
        supports_all_drives: bool = True,
    ) -> Dict[str, Any]:
        """
        Update an existing file's metadata or content.

        Args:
            file_id: ID of the file to update
            name: New name (optional)
            description: New description (optional)
            media_body: New content as MediaFileUpload (optional)
            supports_all_drives: Whether to support shared drives

        Returns:
            Updated file metadata dict

        Raises:
            HttpError: If the API call fails
            ValueError: If file_id is empty

        Example:
            ```python
            # Update file name
            updated = await client.update_file(
                file_id='abc123',
                name='New Name.txt'
            )

            # Update file content
            from googleapiclient.http import MediaFileUpload
            media = MediaFileUpload('new_content.txt', mimetype='text/plain')
            updated = await client.update_file(
                file_id='abc123',
                media_body=media
            )
            ```

        Observability:
            - DEBUG: Update operation details
            - INFO: Successful update
            - ERROR: API failures
        """
        if not file_id:
            raise ValueError('file_id cannot be empty')

        LOGGER.debug(f'Updating file: file_id={file_id}, name={name}')

        # Build update metadata
        file_metadata: Dict[str, Any] = {}
        if name:
            file_metadata['name'] = name
        if description:
            file_metadata['description'] = description

        try:
            request_kwargs: Dict[str, Any] = {
                'fileId': file_id,
                'fields': 'id, name, mimeType, size, modifiedTime',
                'supportsAllDrives': supports_all_drives,
            }

            if file_metadata:
                request_kwargs['body'] = file_metadata
            if media_body:
                request_kwargs['media_body'] = media_body

            result = await self.execute_async(
                lambda: self._service.files().update(**request_kwargs).execute()
            )

            LOGGER.info(
                f'File updated successfully: {file_id}',
                extra={'file_id': file_id, 'new_name': name},
            )

            return result  # type: ignore[no-any-return]

        except HttpError as e:
            LOGGER.error(
                f'Failed to update file {file_id}: {e}',
                exc_info=True,
                extra={'error_code': e.resp.status, 'file_id': file_id},
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error updating file {file_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def get_file_metadata(
        self,
        file_id: str,
        fields: str = 'id, name, mimeType, size, createdTime, modifiedTime',
        supports_all_drives: bool = True,
    ) -> Dict[str, Any]:
        """
        Retrieve metadata for a file or folder.

        Args:
            file_id: ID of the file
            fields: Comma-separated list of fields to retrieve
            supports_all_drives: Whether to support shared drives

        Returns:
            File metadata dict with requested fields

        Raises:
            HttpError: If file not found or API call fails
            ValueError: If file_id is empty

        Example:
            ```python
            # Get basic metadata
            metadata = await client.get_file_metadata(file_id='abc123')
            print(f"Name: {metadata['name']}")
            print(f"Size: {metadata.get('size', 'N/A')}")

            # Get specific fields
            metadata = await client.get_file_metadata(
                file_id='abc123',
                fields='id, name, webViewLink, permissions'
            )
            ```

        Observability:
            - DEBUG: Metadata request details
            - INFO: Successful metadata retrieval
            - WARNING: File not found
            - ERROR: API failures
        """
        if not file_id:
            raise ValueError('file_id cannot be empty')

        LOGGER.debug(f'Fetching metadata for file: {file_id}')

        try:
            result = await self.execute_async(
                lambda: self._service.files()
                .get(fileId=file_id, fields=fields, supportsAllDrives=supports_all_drives)
                .execute()
            )

            LOGGER.debug(
                f'Metadata retrieved for file {file_id}: {result.get("name")}',
                extra={'file_id': file_id, 'mime_type': result.get('mimeType')},
            )

            return result  # type: ignore[no-any-return]

        except HttpError as e:
            if e.resp.status == 404:
                LOGGER.warning(
                    f'File not found: {file_id}',
                    extra={'file_id': file_id, 'error_code': 404},
                )
            else:
                LOGGER.error(
                    f'Failed to get metadata for file {file_id}: {e}',
                    exc_info=True,
                    extra={'error_code': e.resp.status, 'file_id': file_id},
                )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error getting metadata for file {file_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def list_files(
        self,
        folder_id: str = 'root',
        page_size: int = 100,
        query: str | None = None,
        fields: str = 'files(id, name, mimeType, size)',
        supports_all_drives: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        List files in a folder.

        This method handles pagination automatically and returns all files
        that match the query.

        Args:
            folder_id: Parent folder ID (default: 'root')
            page_size: Number of results per page (max: 1000)
            query: Optional query string (e.g., "mimeType='image/png'")
            fields: Fields to retrieve for each file
            supports_all_drives: Whether to support shared drives

        Returns:
            List of file metadata dicts

        Raises:
            HttpError: If API call fails
            ValueError: If folder_id is empty

        Example:
            ```python
            # List all files in root
            files = await client.list_files()

            # List files in specific folder
            files = await client.list_files(folder_id='abc123')

            # List only PDFs
            files = await client.list_files(
                folder_id='abc123',
                query="mimeType='application/pdf'"
            )

            # Custom query
            files = await client.list_files(
                query="'abc123' in parents and trashed=false"
            )
            ```

        Observability:
            - DEBUG: List operation details, result count
            - INFO: Successful file listing
            - ERROR: API failures
        """
        if not folder_id:
            raise ValueError('folder_id cannot be empty')

        # Build query
        if query:
            full_query = query
        else:
            full_query = f"'{folder_id}' in parents and trashed=false"

        LOGGER.debug(
            f'Listing files: folder_id={folder_id}, query={full_query}, page_size={page_size}'
        )

        all_files: List[Dict[str, Any]] = []
        page_token: Optional[str] = None

        try:
            while True:
                # Execute list request
                request_kwargs: Dict[str, Any] = {
                    'q': full_query,
                    'spaces': 'drive',
                    'fields': f'nextPageToken, {fields}',
                    'pageSize': page_size,
                    'supportsAllDrives': supports_all_drives,
                    'includeItemsFromAllDrives': supports_all_drives,
                }

                if page_token:
                    request_kwargs['pageToken'] = page_token

                response = await self.execute_async(
                    lambda: self._service.files().list(**request_kwargs).execute()
                )

                # Collect files from this page
                files = response.get('files', [])
                all_files.extend(files)

                # Check for more pages
                page_token = response.get('nextPageToken')
                if not page_token:
                    break

            LOGGER.info(
                f'Listed {len(all_files)} files from folder {folder_id}',
                extra={'folder_id': folder_id, 'file_count': len(all_files)},
            )

            return all_files

        except HttpError as e:
            LOGGER.error(
                f'Failed to list files in folder {folder_id}: {e}',
                exc_info=True,
                extra={'error_code': e.resp.status, 'folder_id': folder_id},
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error listing files in folder {folder_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def copy_file(
        self,
        file_id: str,
        dest_parent_id: str,
        new_name: str | None = None,
        supports_all_drives: bool = True,
    ) -> Dict[str, Any]:
        """
        Copy a file to a new location.

        This creates a copy of the file in the destination folder.
        For folders, use CloneService which handles recursive copying.

        Args:
            file_id: ID of the file to copy
            dest_parent_id: Destination parent folder ID
            new_name: Optional new name for the copy
            supports_all_drives: Whether to support shared drives

        Returns:
            Copied file metadata dict

        Raises:
            HttpError: If API call fails
            ValueError: If file_id or dest_parent_id are empty

        Example:
            ```python
            # Copy file to new location
            copied = await client.copy_file(
                file_id='abc123',
                dest_parent_id='folder456'
            )

            # Copy with new name
            copied = await client.copy_file(
                file_id='abc123',
                dest_parent_id='folder456',
                new_name='Copy of Document.txt'
            )
            ```

        Observability:
            - DEBUG: Copy operation details
            - INFO: Successful copy
            - ERROR: API failures
        """
        if not file_id:
            raise ValueError('file_id cannot be empty')
        if not dest_parent_id:
            raise ValueError('dest_parent_id cannot be empty')

        LOGGER.debug(
            f'Copying file {file_id} to parent {dest_parent_id}, new_name={new_name}'
        )

        # Build copy metadata
        body: Dict[str, Any] = {'parents': [dest_parent_id]}
        if new_name:
            body['name'] = new_name

        try:
            result = await self.execute_async(
                lambda: self._service.files()
                .copy(fileId=file_id, body=body, supportsAllDrives=supports_all_drives)
                .execute()
            )

            LOGGER.info(
                f'File copied successfully: {file_id} -> {result.get("id")}',
                extra={
                    'source_file_id': file_id,
                    'copied_file_id': result.get('id'),
                    'dest_parent_id': dest_parent_id,
                },
            )

            return result  # type: ignore[no-any-return]

        except HttpError as e:
            LOGGER.error(
                f'Failed to copy file {file_id}: {e}',
                exc_info=True,
                extra={'error_code': e.resp.status, 'file_id': file_id},
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error copying file {file_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def delete_file(
        self, file_id: str, supports_all_drives: bool = True
    ) -> bool:
        """
        Delete a file or folder.

        This moves the file to trash. Use empty_trash() to permanently delete.

        Args:
            file_id: ID of the file/folder to delete
            supports_all_drives: Whether to support shared drives

        Returns:
            True if deletion succeeded, False if file not found

        Raises:
            HttpError: If API call fails (except 404)

        Example:
            ```python
            # Delete a file
            deleted = await client.delete_file(file_id='abc123')
            if deleted:
                print("File deleted")
            else:
                print("File not found")
            ```

        Observability:
            - DEBUG: Delete operation details
            - INFO: Successful deletion
            - WARNING: File not found
            - ERROR: API failures
        """
        if not file_id:
            raise ValueError('file_id cannot be empty')

        LOGGER.debug(f'Deleting file: {file_id}')

        try:
            await self.execute_async(
                lambda: self._service.files()
                .delete(fileId=file_id, supportsAllDrives=supports_all_drives)
                .execute()
            )

            LOGGER.info(
                f'File deleted successfully: {file_id}', extra={'file_id': file_id}
            )

            return True

        except HttpError as e:
            if e.resp.status == 404:
                LOGGER.warning(
                    f'Cannot delete file {file_id}: not found',
                    extra={'file_id': file_id, 'error_code': 404},
                )
                return False
            else:
                LOGGER.error(
                    f'Failed to delete file {file_id}: {e}',
                    exc_info=True,
                    extra={'error_code': e.resp.status, 'file_id': file_id},
                )
                raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error deleting file {file_id}: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def empty_trash(self) -> bool:
        """
        Empty the trash, permanently deleting all trashed files.

        This operation cannot be undone. All files in the trash will be
        permanently deleted.

        Returns:
            True if trash was emptied successfully

        Raises:
            HttpError: If API call fails

        Example:
            ```python
            # Empty trash
            success = await client.empty_trash()
            if success:
                print("Trash emptied")
            ```

        Observability:
            - DEBUG: Operation start
            - INFO: Successful trash emptying
            - ERROR: API failures
        """
        LOGGER.debug('Emptying trash')

        try:
            await self.execute_async(lambda: self._service.files().emptyTrash().execute())

            LOGGER.info('Trash emptied successfully')

            return True

        except HttpError as e:
            LOGGER.error(
                f'Failed to empty trash: {e}',
                exc_info=True,
                extra={'error_code': e.resp.status},
            )
            raise

        except Exception as e:
            LOGGER.error(
                f'Unexpected error emptying trash: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise
