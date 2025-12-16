"""
Credential Store - Manages persistence of OAuth credentials.

This service provides a clean abstraction over credential storage,
decoupling the business logic from the database implementation.
It maintains backward compatibility with the existing database schema.
"""
import logging
from typing import Optional

from google.oauth2.credentials import Credentials

from bot.helpers.sql_helper import gDriveDB

LOGGER = logging.getLogger(__name__)


class CredentialStore:
    """
    Service for persisting and retrieving OAuth credentials.

    This service abstracts credential storage, currently using the existing
    gDriveDB helper for backward compatibility. In Phase 3 (Repository Pattern),
    this will be refactored to use a proper repository.

    The service handles:
    - Saving credentials to persistent storage
    - Retrieving credentials by user ID
    - Deleting credentials (revocation)
    - Checking if credentials exist

    Example Usage:
        ```python
        store = CredentialStore()

        # Save credentials
        success = await store.save(user_id=123, credentials=creds)

        # Retrieve credentials
        creds = await store.get(user_id=123)

        # Check if user has credentials
        if await store.exists(user_id=123):
            print("User is authenticated")

        # Delete credentials
        await store.delete(user_id=123)
        ```

    Thread Safety:
        This service delegates to gDriveDB which uses threading locks.
        It is thread-safe for concurrent access.
    """

    def __init__(self) -> None:
        """Initialize the credential store."""
        LOGGER.debug('CredentialStore initialized')

    async def save(self, user_id: int, credentials: Credentials) -> bool:
        """
        Save credentials for a user.

        Args:
            user_id: Telegram user ID
            credentials: Google OAuth2 credentials to save

        Returns:
            True if save was successful, False otherwise

        Raises:
            ValueError: If user_id is invalid or credentials are None

        Example:
            ```python
            success = await store.save(user_id=123, credentials=creds)
            if success:
                print("Credentials saved successfully")
            ```

        Observability:
            - DEBUG: Save operation initiated
            - INFO: Credentials saved successfully
            - ERROR: Save failures (with details)
        """
        if user_id <= 0:
            LOGGER.error(f'Invalid user_id: {user_id}')
            raise ValueError(f'user_id must be positive, got: {user_id}')

        if credentials is None:
            LOGGER.error(f'Attempted to save None credentials for user {user_id}')
            raise ValueError('credentials cannot be None')

        LOGGER.debug(f'Saving credentials for user {user_id}')

        try:
            # Use existing gDriveDB for backward compatibility
            success = gDriveDB.save_credentials(user_id, credentials)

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

            return success

        except Exception as e:
            LOGGER.error(
                f'Error saving credentials for user {user_id}: {e}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(e).__name__},
            )
            return False

    async def get(self, user_id: int) -> Optional[Credentials]:
        """
        Retrieve credentials for a user.

        Args:
            user_id: Telegram user ID

        Returns:
            Credentials if found, None if user has not authenticated

        Raises:
            ValueError: If user_id is invalid

        Example:
            ```python
            creds = await store.get(user_id=123)
            if creds:
                print(f"User has credentials: {creds.token[:10]}...")
            else:
                print("User not authenticated")
            ```

        Observability:
            - DEBUG: Get operation initiated, result
            - WARNING: Retrieval failures
        """
        if user_id <= 0:
            LOGGER.error(f'Invalid user_id: {user_id}')
            raise ValueError(f'user_id must be positive, got: {user_id}')

        LOGGER.debug(f'Retrieving credentials for user {user_id}')

        try:
            # Use existing gDriveDB for backward compatibility
            credentials = gDriveDB.search(user_id)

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

            return credentials

        except Exception as e:
            LOGGER.warning(
                f'Error retrieving credentials for user {user_id}: {e}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(e).__name__},
            )
            return None

    async def delete(self, user_id: int) -> bool:
        """
        Delete credentials for a user (revoke authorization).

        Args:
            user_id: Telegram user ID

        Returns:
            True if credentials were deleted, False if none existed

        Raises:
            ValueError: If user_id is invalid

        Example:
            ```python
            deleted = await store.delete(user_id=123)
            if deleted:
                print("Credentials revoked")
            else:
                print("User had no credentials to revoke")
            ```

        Observability:
            - DEBUG: Delete operation initiated
            - INFO: Credentials deleted successfully
            - WARNING: No credentials found to delete
            - ERROR: Delete failures
        """
        if user_id <= 0:
            LOGGER.error(f'Invalid user_id: {user_id}')
            raise ValueError(f'user_id must be positive, got: {user_id}')

        LOGGER.debug(f'Deleting credentials for user {user_id}')

        try:
            # Use existing gDriveDB for backward compatibility
            success = gDriveDB.clear_credentials(user_id)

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

            return success

        except Exception as e:
            LOGGER.error(
                f'Error deleting credentials for user {user_id}: {e}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(e).__name__},
            )
            return False

    async def exists(self, user_id: int) -> bool:
        """
        Check if credentials exist for a user.

        This is more efficient than retrieving the full credentials
        when you only need to check if the user is authenticated.

        Args:
            user_id: Telegram user ID

        Returns:
            True if credentials exist, False otherwise

        Raises:
            ValueError: If user_id is invalid

        Example:
            ```python
            if await store.exists(user_id=123):
                print("User is authenticated")
            else:
                print("User needs to authenticate")
            ```
        """
        if user_id <= 0:
            raise ValueError(f'user_id must be positive, got: {user_id}')

        credentials = await self.get(user_id)
        return credentials is not None

    async def refresh_and_save(self, user_id: int, credentials: Credentials) -> bool:
        """
        Refresh credentials and save the updated version.

        This is a convenience method that combines refresh and save operations.
        It's useful when you detect that credentials are expired.

        Args:
            user_id: Telegram user ID
            credentials: Credentials to refresh

        Returns:
            True if refresh and save succeeded, False otherwise

        Example:
            ```python
            if creds.expired:
                success = await store.refresh_and_save(user_id=123, credentials=creds)
            ```

        Observability:
            - INFO: Refresh and save operation
            - ERROR: Failures during refresh or save
        """
        LOGGER.info(f'Refreshing and saving credentials for user {user_id}')

        try:
            # Import here to avoid circular dependency
            from google.auth.transport.requests import Request

            request = Request()  # type: ignore[no-untyped-call]
            credentials.refresh(request)
            return await self.save(user_id, credentials)

        except Exception as e:
            LOGGER.error(
                f'Failed to refresh and save credentials for user {user_id}: {e}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(e).__name__},
            )
            return False
