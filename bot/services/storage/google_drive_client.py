"""
Google Drive Client - Low-level wrapper around Google Drive API.

This service provides a thin abstraction over the googleapiclient library,
handling common operations like file creation, updates, and metadata retrieval.
It manages API authentication and provides async wrappers for blocking calls.
"""

import asyncio
import logging
from collections.abc import Callable
from typing import Any, TypeVar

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
        """Initialize the Google Drive client with user credentials."""
        self._validate_credentials(credentials)
        self._service = self._build_service(credentials)

    def _validate_credentials(self, credentials: Credentials) -> None:
        """Validate that credentials are not None."""
        if credentials is None:
            LOGGER.error('Attempted to initialize GoogleDriveClient with None credentials')
            raise ValueError('credentials cannot be None')

    def _build_service(self, credentials: Credentials) -> Any:
        """Build and return the Google Drive API service."""
        LOGGER.debug('Initializing Google Drive API service')
        try:
            service = build('drive', 'v3', credentials=credentials, cache_discovery=False)
            LOGGER.debug('Google Drive API service initialized successfully')
            return service
        except Exception as e:
            LOGGER.error(
                f'Failed to initialize Google Drive service: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    async def execute_async(self, func: Callable[[], T]) -> T:
        """Execute a blocking Google API call asynchronously in thread pool."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, func)

    # ========== CREATE FILE ==========

    async def create_file(
        self,
        name: str,
        mime_type: str,
        parent_id: str = 'root',
        description: str | None = None,
        media_body: Any = None,
        supports_all_drives: bool = True,
    ) -> dict[str, Any]:
        """Create a new file or folder in Google Drive."""
        self._validate_create_params(name, mime_type)
        self._log_create_start(name, mime_type, parent_id)

        try:
            file_metadata = self._build_file_metadata(name, mime_type, parent_id, description)
            request_kwargs = self._prepare_create_request(
                file_metadata, media_body, supports_all_drives
            )
            result = await self._execute_create_request(request_kwargs)
            self._log_create_success(result, name, mime_type)
            return result
        except HttpError as e:
            self._handle_api_error(e, 'create file', name)
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, 'create file', name)
            raise  # For mypy

    def _validate_create_params(self, name: str, mime_type: str) -> None:
        """Validate create file parameters."""
        if not name:
            raise ValueError('name cannot be empty')
        if not mime_type:
            raise ValueError('mime_type cannot be empty')

    def _log_create_start(self, name: str, mime_type: str, parent_id: str) -> None:
        """Log the start of file creation."""
        LOGGER.debug(f'Creating file: name={name}, mime_type={mime_type}, parent={parent_id}')

    def _build_file_metadata(
        self, name: str, mime_type: str, parent_id: str, description: str | None
    ) -> dict[str, Any]:
        """Build file metadata dict for API request."""
        metadata: dict[str, Any] = {
            'name': name,
            'mimeType': mime_type,
            'parents': [parent_id],
        }
        if description:
            metadata['description'] = description
        return metadata

    def _prepare_create_request(
        self, file_metadata: dict[str, Any], media_body: Any, supports_all_drives: bool
    ) -> dict[str, Any]:
        """Prepare create request kwargs."""
        request_kwargs: dict[str, Any] = {
            'body': file_metadata,
            'fields': 'id, name, mimeType, size, createdTime, modifiedTime',
            'supportsAllDrives': supports_all_drives,
        }
        if media_body:
            request_kwargs['media_body'] = media_body
        return request_kwargs

    async def _execute_create_request(self, request_kwargs: dict[str, Any]) -> dict[str, Any]:
        """Execute the create file API request."""
        result = await self.execute_async(
            lambda: self._service.files().create(**request_kwargs).execute()
        )
        return result  # type: ignore[no-any-return]

    def _log_create_success(self, result: dict[str, Any], name: str, mime_type: str) -> None:
        """Log successful file creation."""
        LOGGER.info(
            f'File created successfully: {name} (ID: {result.get("id")})',
            extra={'file_id': result.get('id'), 'mime_type': mime_type},
        )

    # ========== UPDATE FILE ==========

    async def update_file(
        self,
        file_id: str,
        name: str | None = None,
        description: str | None = None,
        media_body: Any = None,
        supports_all_drives: bool = True,
    ) -> dict[str, Any]:
        """Update an existing file's metadata or content."""
        self._validate_file_id(file_id, 'update')
        self._log_update_start(file_id, name)

        try:
            file_metadata = self._build_update_metadata(name, description)
            request_kwargs = self._prepare_update_request(
                file_id, file_metadata, media_body, supports_all_drives
            )
            result = await self._execute_update_request(request_kwargs)
            self._log_update_success(result, file_id)
            return result
        except HttpError as e:
            self._handle_api_error(e, 'update file', file_id)
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, 'update file', file_id)
            raise  # For mypy

    def _validate_file_id(self, file_id: str, operation: str) -> None:
        """Validate that file_id is not empty."""
        if not file_id:
            raise ValueError(f'file_id cannot be empty for {operation}')

    def _log_update_start(self, file_id: str, name: str | None) -> None:
        """Log the start of file update."""
        LOGGER.debug(f'Updating file: file_id={file_id}, new_name={name}')

    def _build_update_metadata(self, name: str | None, description: str | None) -> dict[str, Any]:
        """Build update metadata dict."""
        metadata: dict[str, Any] = {}
        if name:
            metadata['name'] = name
        if description:
            metadata['description'] = description
        return metadata

    def _prepare_update_request(
        self, file_id: str, metadata: dict[str, Any], media_body: Any, supports_all_drives: bool
    ) -> dict[str, Any]:
        """Prepare update request kwargs."""
        request_kwargs: dict[str, Any] = {
            'fileId': file_id,
            'body': metadata,
            'fields': 'id, name, mimeType, modifiedTime',
            'supportsAllDrives': supports_all_drives,
        }
        if media_body:
            request_kwargs['media_body'] = media_body
        return request_kwargs

    async def _execute_update_request(self, request_kwargs: dict[str, Any]) -> dict[str, Any]:
        """Execute the update file API request."""
        result = await self.execute_async(
            lambda: self._service.files().update(**request_kwargs).execute()
        )
        return result  # type: ignore[no-any-return]

    def _log_update_success(self, result: dict[str, Any], file_id: str) -> None:
        """Log successful file update."""
        LOGGER.info(
            f'File updated successfully: {file_id}',
            extra={'file_id': file_id, 'new_name': result.get('name')},
        )

    # ========== GET FILE METADATA ==========

    async def get_file_metadata(
        self,
        file_id: str,
        fields: str = 'id, name, mimeType, size, createdTime, modifiedTime',
        supports_all_drives: bool = True,
    ) -> dict[str, Any]:
        """Get metadata for a specific file."""
        self._validate_file_id(file_id, 'get metadata')
        self._log_get_metadata_start(file_id, fields)

        try:
            request_kwargs = self._prepare_get_metadata_request(
                file_id, fields, supports_all_drives
            )
            result = await self._execute_get_metadata_request(request_kwargs)
            self._log_get_metadata_success(result, file_id)
            return result
        except HttpError as e:
            self._handle_api_error(e, 'get file metadata', file_id)
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, 'get file metadata', file_id)
            raise  # For mypy

    def _log_get_metadata_start(self, file_id: str, fields: str) -> None:
        """Log the start of metadata retrieval."""
        LOGGER.debug(f'Getting file metadata: file_id={file_id}, fields={fields}')

    def _prepare_get_metadata_request(
        self, file_id: str, fields: str, supports_all_drives: bool
    ) -> dict[str, Any]:
        """Prepare get metadata request kwargs."""
        return {
            'fileId': file_id,
            'fields': fields,
            'supportsAllDrives': supports_all_drives,
        }

    async def _execute_get_metadata_request(self, request_kwargs: dict[str, Any]) -> dict[str, Any]:
        """Execute the get metadata API request."""
        result = await self.execute_async(
            lambda: self._service.files().get(**request_kwargs).execute()
        )
        return result  # type: ignore[no-any-return]

    def _log_get_metadata_success(self, result: dict[str, Any], file_id: str) -> None:
        """Log successful metadata retrieval."""
        LOGGER.info(
            f'Retrieved metadata for file {file_id}: {result.get("name")}',
            extra={'file_id': file_id, 'mime_type': result.get('mimeType')},
        )

    # ========== LIST FILES ==========

    async def list_files(
        self,
        folder_id: str = 'root',
        page_size: int = 100,
        query: str | None = None,
        fields: str = 'files(id, name, mimeType, size)',
        supports_all_drives: bool = True,
    ) -> list[dict[str, Any]]:
        """List files in a folder with automatic pagination."""
        self._validate_folder_id(folder_id)
        full_query = self._build_list_query(folder_id, query)
        self._log_list_start(folder_id, full_query, page_size)

        try:
            all_files = await self._fetch_paginated_files(
                full_query, page_size, fields, supports_all_drives
            )
            self._log_list_success(folder_id, len(all_files))
            return all_files
        except HttpError as e:
            self._handle_api_error(e, 'list files', folder_id)
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, 'list files', folder_id)
            raise  # For mypy

    def _validate_folder_id(self, folder_id: str) -> None:
        """Validate that folder_id is not empty."""
        if not folder_id:
            raise ValueError('folder_id cannot be empty')

    def _build_list_query(self, folder_id: str, query: str | None) -> str:
        """Build the query string for listing files."""
        if query:
            return query
        return f"'{folder_id}' in parents and trashed=false"

    def _log_list_start(self, folder_id: str, query: str, page_size: int) -> None:
        """Log the start of file listing."""
        LOGGER.debug(f'Listing files: folder_id={folder_id}, query={query}, page_size={page_size}')

    async def _fetch_paginated_files(
        self, query: str, page_size: int, fields: str, supports_all_drives: bool
    ) -> list[dict[str, Any]]:
        """Fetch all files using pagination."""
        all_files: list[dict[str, Any]] = []
        page_token: str | None = None

        while True:
            request_kwargs = self._prepare_list_request(
                query, page_size, fields, supports_all_drives, page_token
            )
            response = await self._execute_list_request(request_kwargs)
            files = response.get('files', [])
            all_files.extend(files)

            page_token = response.get('nextPageToken')
            if not page_token:
                break

        return all_files

    def _prepare_list_request(
        self,
        query: str,
        page_size: int,
        fields: str,
        supports_all_drives: bool,
        page_token: str | None,
    ) -> dict[str, Any]:
        """Prepare list files request kwargs."""
        request_kwargs: dict[str, Any] = {
            'q': query,
            'spaces': 'drive',
            'fields': f'nextPageToken, {fields}',
            'pageSize': page_size,
            'supportsAllDrives': supports_all_drives,
            'includeItemsFromAllDrives': supports_all_drives,
        }
        if page_token:
            request_kwargs['pageToken'] = page_token
        return request_kwargs

    async def _execute_list_request(self, request_kwargs: dict[str, Any]) -> dict[str, Any]:
        """Execute the list files API request."""
        return await self.execute_async(
            lambda: self._service.files().list(**request_kwargs).execute()
        )

    def _log_list_success(self, folder_id: str, file_count: int) -> None:
        """Log successful file listing."""
        LOGGER.info(
            f'Listed {file_count} files from folder {folder_id}',
            extra={'folder_id': folder_id, 'file_count': file_count},
        )

    # ========== COPY FILE ==========

    async def copy_file(
        self,
        file_id: str,
        dest_parent_id: str,
        new_name: str | None = None,
        supports_all_drives: bool = True,
    ) -> dict[str, Any]:
        """Copy a file to a new location."""
        self._validate_copy_params(file_id, dest_parent_id)
        self._log_copy_start(file_id, dest_parent_id, new_name)

        try:
            file_metadata = self._build_copy_metadata(dest_parent_id, new_name)
            request_kwargs = self._prepare_copy_request(file_id, file_metadata, supports_all_drives)
            result = await self._execute_copy_request(request_kwargs)
            self._log_copy_success(file_id, result)
            return result
        except HttpError as e:
            self._handle_api_error(e, 'copy file', file_id)
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, 'copy file', file_id)
            raise  # For mypy

    def _validate_copy_params(self, file_id: str, dest_parent_id: str) -> None:
        """Validate copy parameters."""
        if not file_id:
            raise ValueError('file_id cannot be empty')
        if not dest_parent_id:
            raise ValueError('dest_parent_id cannot be empty')

    def _log_copy_start(self, file_id: str, dest_parent_id: str, new_name: str | None) -> None:
        """Log the start of file copy."""
        LOGGER.debug(
            f'Copying file: file_id={file_id}, dest_parent={dest_parent_id}, new_name={new_name}'
        )

    def _build_copy_metadata(self, dest_parent_id: str, new_name: str | None) -> dict[str, Any]:
        """Build copy metadata dict."""
        metadata: dict[str, Any] = {'parents': [dest_parent_id]}
        if new_name:
            metadata['name'] = new_name
        return metadata

    def _prepare_copy_request(
        self, file_id: str, metadata: dict[str, Any], supports_all_drives: bool
    ) -> dict[str, Any]:
        """Prepare copy file request kwargs."""
        return {
            'fileId': file_id,
            'body': metadata,
            'fields': 'id, name, mimeType, size',
            'supportsAllDrives': supports_all_drives,
        }

    async def _execute_copy_request(self, request_kwargs: dict[str, Any]) -> dict[str, Any]:
        """Execute the copy file API request."""
        result = await self.execute_async(
            lambda: self._service.files().copy(**request_kwargs).execute()
        )
        return result  # type: ignore[no-any-return]

    def _log_copy_success(self, source_id: str, result: dict[str, Any]) -> None:
        """Log successful file copy."""
        LOGGER.info(
            f'File copied successfully: {source_id} -> {result.get("id")}',
            extra={'source_id': source_id, 'copied_id': result.get('id')},
        )

    # ========== DELETE FILE ==========

    async def delete_file(self, file_id: str, supports_all_drives: bool = True) -> bool:
        """Delete a file or folder. Returns False if not found."""
        self._validate_file_id(file_id, 'delete')
        self._log_delete_start(file_id)

        try:
            await self._execute_delete_request(file_id, supports_all_drives)
            self._log_delete_success(file_id)
            return True
        except HttpError as e:
            return self._handle_delete_error(e, file_id)
        except Exception as e:
            self._handle_generic_error(e, 'delete file', file_id)
            raise  # For mypy

    def _log_delete_start(self, file_id: str) -> None:
        """Log the start of file deletion."""
        LOGGER.debug(f'Deleting file: file_id={file_id}')

    async def _execute_delete_request(self, file_id: str, supports_all_drives: bool) -> None:
        """Execute the delete file API request."""
        await self.execute_async(
            lambda: self._service.files()
            .delete(fileId=file_id, supportsAllDrives=supports_all_drives)
            .execute()
        )

    def _log_delete_success(self, file_id: str) -> None:
        """Log successful file deletion."""
        LOGGER.info(f'File deleted successfully: {file_id}', extra={'file_id': file_id})

    def _handle_delete_error(self, error: HttpError, file_id: str) -> bool:
        """Handle HTTP errors during deletion. Returns False for 404."""
        if error.resp.status == 404:
            LOGGER.warning(f'File not found for deletion: {file_id}', extra={'file_id': file_id})
            return False
        LOGGER.error(
            f'Failed to delete file {file_id}: {error}',
            exc_info=True,
            extra={'error_code': error.resp.status, 'file_id': file_id},
        )
        raise

    # ========== EMPTY TRASH ==========

    async def empty_trash(self) -> bool:
        """Empty the trash, permanently deleting all trashed files."""
        self._log_empty_trash_start()

        try:
            await self._execute_empty_trash_request()
            self._log_empty_trash_success()
            return True
        except HttpError as e:
            self._handle_api_error(e, 'empty trash', 'trash')
            raise  # For mypy
        except Exception as e:
            self._handle_generic_error(e, 'empty trash', 'trash')
            raise  # For mypy

    def _log_empty_trash_start(self) -> None:
        """Log the start of trash emptying."""
        LOGGER.debug('Emptying trash')

    async def _execute_empty_trash_request(self) -> None:
        """Execute the empty trash API request."""
        await self.execute_async(lambda: self._service.files().emptyTrash().execute())

    def _log_empty_trash_success(self) -> None:
        """Log successful trash emptying."""
        LOGGER.info('Trash emptied successfully')

    # ========== ERROR HANDLERS ==========

    def _handle_api_error(self, error: HttpError, operation: str, item_id: str) -> None:
        """Handle HTTP errors from API calls."""
        LOGGER.error(
            f'Failed to {operation} for {item_id}: {error}',
            exc_info=True,
            extra={'error_code': error.resp.status, 'item_id': item_id},
        )
        raise

    def _handle_generic_error(self, error: Exception, operation: str, item_id: str) -> None:
        """Handle generic exceptions during operations."""
        LOGGER.error(
            f'Unexpected error during {operation} for {item_id}: {error}',
            exc_info=True,
            extra={'error_type': type(error).__name__, 'item_id': item_id},
        )
        raise
