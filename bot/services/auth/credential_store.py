"""
Credential Store - Manages persistence of OAuth credentials.

This service provides a clean abstraction over credential storage,
decoupling the business logic from the database implementation.
It maintains backward compatibility with the existing database schema.
"""

import logging

from google.oauth2.credentials import Credentials

from bot.core.exceptions import ValidationError
from bot.repositories.credential_repository import CredentialRepository

LOGGER = logging.getLogger(__name__)


class CredentialStore:
    """
    Service for persisting and retrieving OAuth credentials.

    This service abstracts credential storage, using the CredentialRepository
    for database access with proper dependency injection and separation of concerns.

    Thread Safety:
        This service delegates to CredentialRepository which uses threading locks.
        It is thread-safe for concurrent access.
    """

    def __init__(self, repository: CredentialRepository) -> None:
        """
        Initialize the credential store.

        Args:
            repository: CredentialRepository instance for database access
        """
        self._repository = repository
        LOGGER.debug('CredentialStore initialized with injected repository')

    # ========== SAVE CREDENTIALS ==========

    async def save(self, user_id: int, credentials: Credentials) -> bool:
        """Save credentials for a user."""
        self._validate_save_params(user_id, credentials)
        self._log_save_start(user_id)

        try:
            success = self._execute_save(user_id, credentials)
            self._log_save_result(user_id, success)
            return success
        except Exception as e:
            return self._handle_save_error(e, user_id)

    def _validate_save_params(self, user_id: int, credentials: Credentials) -> None:
        """Validate save operation parameters."""
        self._validate_user_id(user_id)
        if credentials is None:
            LOGGER.error(f'Attempted to save None credentials for user {user_id}')
            raise ValidationError('credentials cannot be None')

    def _validate_user_id(self, user_id: int) -> None:
        """Validate that user_id is positive."""
        if user_id <= 0:
            LOGGER.error(f'Invalid user_id: {user_id}')
            raise ValidationError(f'user_id must be positive, got: {user_id}')

    def _log_save_start(self, user_id: int) -> None:
        """Log the start of save operation."""
        LOGGER.debug(f'Saving credentials for user {user_id}')

    def _execute_save(self, user_id: int, credentials: Credentials) -> bool:
        """Execute the save operation via repository."""
        return self._repository.save(user_id, credentials)

    def _log_save_result(self, user_id: int, success: bool) -> None:
        """Log the result of save operation."""
        if success:
            LOGGER.info(
                f'Credentials saved successfully for user {user_id}',
                extra={'user_id': user_id},
            )
        else:
            LOGGER.warning(
                f'Failed to save credentials for user {user_id}',
                extra={'user_id': user_id},
            )

    def _handle_save_error(self, error: Exception, user_id: int) -> bool:
        """Handle errors during save operation."""
        LOGGER.error(
            f'Error saving credentials for user {user_id}: {error}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(error).__name__},
        )
        return False

    # ========== GET CREDENTIALS ==========

    async def get(self, user_id: int) -> Credentials | None:
        """Retrieve credentials for a user."""
        self._validate_user_id(user_id)
        self._log_get_start(user_id)

        try:
            credentials = self._execute_get(user_id)
            self._log_get_result(user_id, credentials)
            return credentials
        except Exception as e:
            return self._handle_get_error(e, user_id)

    def _log_get_start(self, user_id: int) -> None:
        """Log the start of get operation."""
        LOGGER.debug(f'Retrieving credentials for user {user_id}')

    def _execute_get(self, user_id: int) -> Credentials | None:
        """Execute the get operation via repository."""
        return self._repository.get(user_id)

    def _log_get_result(self, user_id: int, credentials: Credentials | None) -> None:
        """Log the result of get operation."""
        if credentials:
            LOGGER.debug(
                f'Credentials found for user {user_id}',
                extra={'user_id': user_id},
            )
        else:
            LOGGER.debug(
                f'No credentials found for user {user_id}',
                extra={'user_id': user_id},
            )

    def _handle_get_error(self, error: Exception, user_id: int) -> Credentials | None:
        """Handle errors during get operation."""
        LOGGER.warning(
            f'Error retrieving credentials for user {user_id}: {error}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(error).__name__},
        )
        return None

    # ========== DELETE CREDENTIALS ==========

    async def delete(self, user_id: int) -> bool:
        """Delete credentials for a user (revoke authorization)."""
        self._validate_user_id(user_id)
        self._log_delete_start(user_id)

        try:
            success = self._execute_delete(user_id)
            self._log_delete_result(user_id, success)
            return success
        except Exception as e:
            return self._handle_delete_error(e, user_id)

    def _log_delete_start(self, user_id: int) -> None:
        """Log the start of delete operation."""
        LOGGER.debug(f'Deleting credentials for user {user_id}')

    def _execute_delete(self, user_id: int) -> bool:
        """Execute the delete operation via repository."""
        return self._repository.delete(user_id)

    def _log_delete_result(self, user_id: int, success: bool) -> None:
        """Log the result of delete operation."""
        if success:
            LOGGER.info(
                f'Credentials deleted for user {user_id}',
                extra={'user_id': user_id},
            )
        else:
            LOGGER.debug(
                f'No credentials found to delete for user {user_id}',
                extra={'user_id': user_id},
            )

    def _handle_delete_error(self, error: Exception, user_id: int) -> bool:
        """Handle errors during delete operation."""
        LOGGER.error(
            f'Error deleting credentials for user {user_id}: {error}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(error).__name__},
        )
        return False

    # ========== EXISTS CHECK ==========

    async def exists(self, user_id: int) -> bool:
        """Check if credentials exist for a user."""
        self._validate_user_id(user_id)
        credentials = await self.get(user_id)
        return credentials is not None

    # ========== REFRESH AND SAVE ==========

    async def refresh_and_save(self, user_id: int, credentials: Credentials) -> bool:
        """Refresh credentials and save the updated version."""
        self._log_refresh_start(user_id)

        try:
            refreshed_credentials = self._execute_refresh(credentials)
            return await self.save(user_id, refreshed_credentials)
        except Exception as e:
            return self._handle_refresh_error(e, user_id)

    def _log_refresh_start(self, user_id: int) -> None:
        """Log the start of refresh and save operation."""
        LOGGER.info(f'Refreshing and saving credentials for user {user_id}')

    def _execute_refresh(self, credentials: Credentials) -> Credentials:
        """Execute the credential refresh operation."""
        from google.auth.transport.requests import Request

        request = Request()  # type: ignore[no-untyped-call]
        credentials.refresh(request)
        return credentials

    def _handle_refresh_error(self, error: Exception, user_id: int) -> bool:
        """Handle errors during refresh and save operation."""
        LOGGER.error(
            f'Failed to refresh and save credentials for user {user_id}: {error}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(error).__name__},
        )
        return False
