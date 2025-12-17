"""
Repository for managing user Google Drive credentials.

This repository encapsulates all database operations related to storing
and retrieving OAuth credentials for users.
"""

import json
import logging
import pickle
import threading
from typing import Optional

from google.oauth2.credentials import Credentials
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, scoped_session

from bot.helpers.sql_helper import gDriveCreds

LOGGER = logging.getLogger(__name__)


class CredentialRepository:
    """
    Repository for managing OAuth credentials persistence.

    This class provides CRUD operations for user credentials,
    with proper error handling, logging, and session management.
    Uses threading lock for atomic operations.

    Dependencies are injected via __init__ to enable testability.
    """

    def __init__(
        self,
        session: scoped_session | Session,
        logger: logging.Logger = LOGGER,
    ) -> None:
        """
        Initialize repository with dependencies.

        Args:
            session: SQLAlchemy session for database operations
            logger: Logger instance for observability
        """
        self._session = session
        self._logger = logger
        self._lock = threading.RLock()

    def save(self, user_id: int, credentials: Credentials) -> bool:
        """
        Save credentials for a user.

        Args:
            user_id: User's chat ID
            credentials: Google OAuth2 credentials object

        Returns:
            True if successful, False otherwise
        """
        try:
            validated_id = self._validate_user_id(user_id)
            serialized = self._serialize_credentials(credentials)
            return self._execute_save(validated_id, serialized)
        except Exception as e:
            self._handle_save_error(e, user_id)
            return False
        finally:
            self._close_session()

    def get(self, user_id: int) -> Optional[Credentials]:
        """
        Retrieve credentials for a user.

        Args:
            user_id: User's chat ID

        Returns:
            Credentials object if found, None otherwise
        """
        try:
            validated_id = self._validate_user_id(user_id)
            return self._fetch_and_deserialize(validated_id)
        except Exception as e:
            self._handle_get_error(e, user_id)
            return None
        finally:
            self._close_session()

    def delete(self, user_id: int) -> bool:
        """
        Delete credentials for a user.

        Args:
            user_id: User's chat ID

        Returns:
            True if successful, False otherwise
        """
        try:
            validated_id = self._validate_user_id(user_id)
            return self._execute_delete(validated_id)
        except Exception as e:
            self._handle_delete_error(e, user_id)
            return False
        finally:
            self._close_session()

    def exists(self, user_id: int) -> bool:
        """Check if credentials exist for a user."""
        return self.get(user_id) is not None

    # ========== PRIVATE HELPER METHODS ==========

    def _validate_user_id(self, user_id: int) -> int:
        """Validate and convert user ID."""
        return int(user_id)

    def _serialize_credentials(self, creds: Credentials) -> bytes:
        """Serialize credentials to bytes."""
        creds_dict = {
            'token': creds.token,
            'refresh_token': creds.refresh_token,
            'token_uri': creds.token_uri,
            'client_id': creds.client_id,
            'client_secret': creds.client_secret,
            'scopes': creds.scopes,
        }
        return json.dumps(creds_dict).encode('utf-8')

    def _execute_save(self, user_id: int, serialized: bytes) -> bool:
        """Execute save operation with lock."""
        with self._lock:
            entry = self._get_or_create_entry(user_id)
            entry.credential_string = serialized
            self._session.add(entry)
            self._session.commit()
            self._logger.info(f'Credentials saved for user {user_id}')
            return True

    def _get_or_create_entry(self, user_id: int) -> gDriveCreds:
        """Get existing entry or create new one."""
        entry = self._session.query(gDriveCreds).get(user_id)
        if not entry:
            self._logger.debug(f'Creating new entry for user {user_id}')
            entry = gDriveCreds(user_id)
        else:
            self._logger.debug(f'Updating existing entry for user {user_id}')
        return entry

    def _fetch_and_deserialize(self, user_id: int) -> Optional[Credentials]:
        """Fetch and deserialize credentials."""
        with self._lock:
            entry = self._session.query(gDriveCreds).get(user_id)
            if not entry or not entry.credential_string:
                return None
            return self._deserialize_credentials(entry.credential_string)

    def _deserialize_credentials(self, data: bytes) -> Optional[Credentials]:
        """Deserialize credentials from bytes."""
        try:
            creds_dict = json.loads(data.decode('utf-8'))
            return Credentials(**creds_dict)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._try_pickle_deserialize(data)

    def _try_pickle_deserialize(self, data: bytes) -> Optional[Credentials]:
        """Fallback: try pickle deserialization for legacy data."""
        try:
            self._logger.warning('Attempting pickle deserialization (legacy)')
            return pickle.loads(data)
        except Exception:
            self._logger.error('Failed to deserialize credentials')
            return None

    def _execute_delete(self, user_id: int) -> bool:
        """Execute delete operation with lock."""
        with self._lock:
            entry = self._session.query(gDriveCreds).get(user_id)
            if entry:
                self._session.delete(entry)
                self._session.commit()
                self._logger.info(f'Credentials deleted for user {user_id}')
                return True
            return False

    def _close_session(self) -> None:
        """Close database session."""
        try:
            self._session.close()
        except Exception as e:
            self._logger.error(f'Error closing session: {e}')

    def _handle_save_error(self, error: Exception, user_id: int) -> None:
        """Handle save operation error."""
        self._logger.error(
            f'Failed to save credentials for user {user_id}: {error}',
            exc_info=True,
        )
        self._session.rollback()

    def _handle_get_error(self, error: Exception, user_id: int) -> None:
        """Handle get operation error."""
        self._logger.error(
            f'Failed to retrieve credentials for user {user_id}: {error}',
            exc_info=True,
        )

    def _handle_delete_error(self, error: Exception, user_id: int) -> None:
        """Handle delete operation error."""
        self._logger.error(
            f'Failed to delete credentials for user {user_id}: {error}',
            exc_info=True,
        )
        self._session.rollback()
