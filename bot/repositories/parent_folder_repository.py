"""
Repository for managing user parent folder preferences in Google Drive.

This repository encapsulates all database operations related to storing
and retrieving the parent folder ID preference for each user.
"""

import logging
from typing import Optional

from sqlalchemy import BigInteger, Column, String
from sqlalchemy.exc import NoResultFound, SQLAlchemyError
from sqlalchemy.orm import Session, scoped_session

from bot.helpers.sql_helper import BASE

LOGGER = logging.getLogger(__name__)


class ParentID(BASE):
    """
    SQLAlchemy model for storing user parent folder preferences.

    Each user can configure a default Google Drive folder where
    uploaded files should be stored.
    """

    __tablename__ = 'ParentID'
    chat_id = Column(BigInteger, primary_key=True)
    parent_id = Column(String, nullable=False)

    def __init__(self, chat_id: int, parent_id: str) -> None:
        """Initialize ParentID model."""
        self.chat_id = chat_id
        self.parent_id = parent_id


class ParentFolderRepository:
    """
    Repository for managing parent folder ID preferences.

    This class provides CRUD operations for user parent folder settings,
    with proper error handling, logging, and session management.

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

    def get(self, user_id: int) -> str:
        """
        Get parent folder ID for a user.

        Args:
            user_id: User's chat ID

        Returns:
            Parent folder ID, or 'root' if not set

        Examples:
            >>> repo.get(12345)
            '1A2B3C4D5E6F'
            >>> repo.get(99999)  # User not found
            'root'
        """
        try:
            validated_id = self._validate_user_id(user_id)
            return self._fetch_parent_id(validated_id)
        except (ValueError, SQLAlchemyError) as e:
            self._handle_get_error(e, user_id)
            return 'root'
        finally:
            self._close_session()

    def save(self, user_id: int, parent_id: str) -> bool:
        """
        Save parent folder ID for a user.

        Args:
            user_id: User's chat ID
            parent_id: Google Drive folder ID

        Returns:
            True if successful, False otherwise

        Examples:
            >>> repo.save(12345, '1A2B3C4D5E6F')
            True
        """
        try:
            validated_id = self._validate_user_id(user_id)
            sanitized_parent = self._sanitize_parent_id(parent_id)

            existing = self._find_existing(validated_id)
            self._upsert_parent_id(existing, validated_id, sanitized_parent)

            self._session.commit()
            return True
        except (ValueError, SQLAlchemyError) as e:
            self._handle_save_error(e, user_id)
            return False
        finally:
            self._close_session()

    def delete(self, user_id: int) -> bool:
        """
        Delete parent folder ID preference for a user.

        Args:
            user_id: User's chat ID

        Returns:
            True if deleted, False if not found or error

        Examples:
            >>> repo.delete(12345)
            True
        """
        try:
            validated_id = self._validate_user_id(user_id)
            return self._remove_parent_id(validated_id)
        except (ValueError, SQLAlchemyError) as e:
            self._handle_delete_error(e, user_id)
            return False
        finally:
            self._close_session()

    # ========== Validation ==========

    def _validate_user_id(self, user_id: int) -> int:
        """Validate and convert user ID to integer."""
        return int(user_id)

    def _sanitize_parent_id(self, parent_id: str) -> str:
        """Sanitize parent folder ID, defaulting to 'root' if invalid."""
        if not parent_id or not isinstance(parent_id, str):
            return 'root'
        return parent_id

    # ========== Database Operations ==========

    def _fetch_parent_id(self, user_id: int) -> str:
        """Fetch parent ID from database."""
        result = self._session.query(ParentID).filter(
            ParentID.chat_id == user_id
        ).one()
        return result.parent_id

    def _find_existing(self, user_id: int) -> Optional[ParentID]:
        """Find existing parent ID record."""
        return self._session.query(ParentID).get(user_id)

    def _upsert_parent_id(
        self, existing: Optional[ParentID], user_id: int, parent_id: str
    ) -> None:
        """Update existing record or create new one."""
        if existing:
            existing.parent_id = parent_id
        else:
            new_record = ParentID(user_id, parent_id)
            self._session.add(new_record)

    def _remove_parent_id(self, user_id: int) -> bool:
        """Remove parent ID record from database."""
        record = self._session.query(ParentID).get(user_id)
        if record:
            self._session.delete(record)
            self._session.commit()
            return True
        return False

    # ========== Session Management ==========

    def _close_session(self) -> None:
        """Close database session."""
        self._session.close()

    # ========== Error Handling ==========

    def _handle_get_error(self, error: Exception, user_id: int) -> None:
        """Handle errors during get operation."""
        if isinstance(error, NoResultFound):
            self._logger.debug(f'No parent folder found for user {user_id}')
        else:
            self._logger.error(
                f'Error fetching parent folder for user {user_id}: {error}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(error).__name__},
            )

    def _handle_save_error(self, error: Exception, user_id: int) -> None:
        """Handle errors during save operation."""
        self._logger.error(
            f'Error saving parent folder for user {user_id}: {error}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(error).__name__},
        )
        self._session.rollback()

    def _handle_delete_error(self, error: Exception, user_id: int) -> None:
        """Handle errors during delete operation."""
        self._logger.error(
            f'Error deleting parent folder for user {user_id}: {error}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(error).__name__},
        )
        self._session.rollback()
