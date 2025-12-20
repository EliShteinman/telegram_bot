"""
Download Controller - Orchestrates download and upload workflows.

This controller handles the business logic for:
- Google Drive file cloning
- File uploads to Google Drive
- Progress tracking and user feedback

Following CLAUDE.md standards: All methods ≤10 lines, strict OOP, dependency injection.
"""

import asyncio
import logging
import os
from collections.abc import Callable
from time import time
from typing import Any

from bot.core.context import get_user_lang
from bot.core.formatting import humanbytes, time_formatter
from bot.core.messages import Messages
from bot.core.progress import calculate_percentage, calculate_speed_and_eta, create_progress_bar
from bot.core.validators import extract_id_from_gdrive_url, is_gdrive_link
from bot.domain.models import UploadResult
from bot.repositories.parent_folder_repository import ParentFolderRepository
from bot.services.auth import create_credential_store
from bot.services.storage.clone_service import CloneService
from bot.services.storage.upload_service import UploadService

LOGGER = logging.getLogger(__name__)


class DownloadController:
    """
    Controller for download and upload operations.

    Handles business logic for Google Drive operations, keeping
    presentation layer (plugins) thin and testable.

    Dependencies injected via __init__ for testability.
    """

    def __init__(
        self,
        parent_repo: ParentFolderRepository,
        logger: logging.Logger = LOGGER,
    ) -> None:
        """Initialize controller with dependencies."""
        self._parent_repo = parent_repo
        self._logger = logger

    # ========== CLONE OPERATIONS ==========

    async def handle_clone(self, user_id: int, link: str) -> str:
        """Handle Google Drive file/folder cloning."""
        if not self._validate_gdrive_link(link):
            return Messages.invalid_gdrive_url()

        return await self._execute_clone(user_id, link)

    def _validate_gdrive_link(self, link: str) -> bool:
        """Validate Google Drive link."""
        return is_gdrive_link(link)

    async def _execute_clone(self, user_id: int, link: str) -> str:
        """Execute clone operation."""
        try:
            clone_service = await self._create_clone_service(user_id)
            if not clone_service:
                return Messages.went_wrong()

            return await self._clone_and_format_result(clone_service, user_id, link)
        except Exception as e:
            return self._handle_clone_error(e)

    async def _create_clone_service(self, user_id: int) -> CloneService | None:
        """Create CloneService for user."""
        credential_store = create_credential_store()
        return await CloneService.create_for_user(user_id, credential_store)

    async def _clone_and_format_result(
        self, clone_service: CloneService, user_id: int, link: str
    ) -> str:
        """Clone file and format success message."""
        file_id = extract_id_from_gdrive_url(link)
        parent_id = self._get_parent_folder(user_id)
        result = await clone_service.clone_file(file_id=file_id, dest_parent_id=parent_id)
        return self._format_clone_success(result.name, result.id)

    def _get_parent_folder(self, user_id: int) -> str:
        """Get user's parent folder ID."""
        return self._parent_repo.get(user_id) or 'root'

    def _format_clone_success(self, name: str, file_id: str) -> str:
        """Format clone success message."""
        return Messages.clone_success(name, file_id)

    def _handle_clone_error(self, error: Exception) -> str:
        """Handle clone operation errors."""
        self._logger.error(f'Clone error: {error}', exc_info=True)
        return Messages.clone_error(str(error))

    # ========== UPLOAD OPERATIONS ==========

    async def handle_upload(
        self,
        user_id: int,
        file_path: str,
        display_name: str,
        mime_type: str | None,
        message,
    ) -> str:
        """Handle file upload to Google Drive."""
        try:
            upload_service = await self._create_upload_service(user_id)
            if not upload_service:
                return Messages.went_wrong()

            return await self._execute_upload(
                upload_service, file_path, display_name, mime_type, message, user_id
            )
        except Exception as e:
            return self._handle_upload_error(e)

    async def _create_upload_service(self, user_id: int) -> UploadService | None:
        """Create UploadService for user."""
        credential_store = create_credential_store()
        parent_folder_id = self._get_parent_folder(user_id)
        return await UploadService.create_for_user(user_id, credential_store, parent_folder_id)

    async def _execute_upload(
        self,
        upload_service: UploadService,
        file_path: str,
        display_name: str,
        mime_type: str | None,
        message,
        user_id: int,
    ) -> str:
        """Execute upload and format result."""
        progress_callback = self._create_progress_callback(
            message, display_name, file_path, user_id
        )
        result = await self._upload_file_with_callback(
            upload_service, file_path, display_name, mime_type, user_id, progress_callback
        )
        return self._format_upload_result(result)

    async def _upload_file_with_callback(
        self,
        upload_service: UploadService,
        file_path: str,
        display_name: str,
        mime_type: str | None,
        user_id: int,
        progress_callback,
    ) -> UploadResult:
        """Upload file with progress callback."""
        parent_folder_id = self._get_parent_folder(user_id)
        return await upload_service.upload_file(
            local_path=file_path,
            display_name=display_name,
            parent_id=parent_folder_id,
            mime_type=mime_type,
            progress_callback=progress_callback,
        )

    def _create_progress_callback(
        self, message: Any, display_name: str, file_path: str, user_id: int
    ) -> Callable[[int, int], None]:
        """Create progress callback for upload."""
        tracker = ProgressTracker(message, display_name, file_path, user_id, self._logger)
        return tracker.create_callback()

    def _format_upload_result(self, result: UploadResult) -> str:
        """Format upload result message."""
        if result.success:
            return self._format_upload_success(result)
        return self._format_upload_failure(result)

    def _format_upload_success(self, result: UploadResult) -> str:
        """Format successful upload message."""
        file_name = result.file_name or 'Unknown'
        file_id = result.file_id or 'Unknown'
        web_link = self._get_web_link(result)
        size_info = self._get_size_info(result)
        return Messages.upload_success(file_name, file_id, size_info, web_link)

    def _get_web_link(self, result: UploadResult) -> str:
        """Get web link for uploaded file."""
        if result.web_link:
            return result.web_link
        file_id = result.file_id or 'Unknown'
        return f'https://drive.google.com/file/d/{file_id}/view'

    def _get_size_info(self, result: UploadResult) -> str:
        """Get size information string."""
        if result.uploaded_size:
            return Messages.upload_size_info(humanbytes(result.uploaded_size))
        return ''

    def _format_upload_failure(self, result: UploadResult) -> str:
        """Format upload failure message."""
        error_msg = result.error_message or 'Unknown error'
        return Messages.upload_error(error_msg)

    def _handle_upload_error(self, error: Exception) -> str:
        """Handle upload operation errors."""
        self._logger.error(f'Upload error: {error}', exc_info=True)
        return Messages.upload_error(str(error))


class ProgressTracker:
    """Tracks upload progress and updates Telegram message."""

    def __init__(
        self, message: Any, display_name: str, file_path: str, user_id: int, logger: logging.Logger
    ) -> None:
        """Initialize progress tracker."""
        self._message = message
        self._display_name = display_name
        self._file_path = file_path
        self._user_id = user_id
        self._logger = logger
        self._last_update_time = time()
        self._start_time = time()
        self._file_size = os.path.getsize(file_path)
        self._pending_tasks: set[asyncio.Task] = set()
        # Capture event loop for thread-safe async dispatch
        try:
            self._event_loop = asyncio.get_running_loop()
        except RuntimeError:
            # Fallback: if no loop is running, try to get the event loop
            self._event_loop = asyncio.get_event_loop()
            self._logger.warning(
                'ProgressTracker initialized without running event loop. UI updates may fail.'
            )

    def create_callback(self) -> Callable[[int, int], None]:
        """Create progress callback function."""

        def progress_callback(current: int, total: int) -> None:
            """
            Synchronous wrapper that schedules async update.

            Thread-safe: Can be called from any thread (including thread pool executors).
            Uses run_coroutine_threadsafe to dispatch to the main event loop.
            """
            try:
                # Schedule async update in event loop from any thread
                _ = asyncio.run_coroutine_threadsafe(
                    self._update_progress(current, total), self._event_loop
                )
                # Note: We don't wait for the future to complete (fire-and-forget)
                # This prevents blocking the upload thread
            except Exception as e:
                self._logger.warning(
                    f'Failed to schedule progress update from thread: {e}', exc_info=True
                )

        return progress_callback

    async def _update_progress(self, current: int, total: int) -> None:
        """Update progress if enough time has passed."""
        if not self._should_update(current, total):
            return

        self._last_update_time = time()
        await self._send_progress_message(current, total)

    def _should_update(self, current: int, total: int) -> bool:
        """Check if enough time passed since last update."""
        now = time()
        should_update = now - self._last_update_time >= 3

        if not should_update:
            percentage = calculate_percentage(current, total)
            self._logger.debug(f'Skipping update (Throttled): {percentage}%')

        return should_update

    async def _send_progress_message(self, current: int, total: int) -> None:
        """Send progress update message."""
        if total <= 0:
            return

        percentage = calculate_percentage(current, total)
        self._logger.debug(f'UI Update Triggered: {percentage}% (current={current}, total={total})')

        message_text = self._build_progress_message_with_percentage(current, total, percentage)
        await self._try_edit_message(message_text)

    def _build_progress_message_with_percentage(
        self, current: int, total: int, percentage: int
    ) -> str:
        """Build progress message text using pre-calculated percentage."""
        progress_bar = create_progress_bar(percentage)
        speed, eta = calculate_speed_and_eta(current, total, self._start_time, time())
        lang = get_user_lang(self._user_id)
        return Messages.upload_progress(
            filename=self._display_name,
            current_size=humanbytes(current),
            total_size=humanbytes(total),
            speed=humanbytes(speed),
            eta=time_formatter(int(eta)),
            percent=str(percentage),
            progress_bar=progress_bar,
            lang=lang,
        )

    async def _try_edit_message(self, message_text: str) -> None:
        """Try to edit message, log on failure."""
        try:
            await self._message.edit(message_text)
            self._logger.debug('UI message edit successful')
        except Exception as e:
            self._logger.error(f'Error updating progress message: {e}', exc_info=True)
