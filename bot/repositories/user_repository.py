"""
User Repository - Database operations for User model.

This repository manages user preferences and settings in the database,
following the Repository pattern for clean separation of concerns.
"""

from typing import cast

from sqlalchemy.orm import Session, scoped_session

from bot.core.logger import LOGGER
from bot.helpers.sql_helper import User


class UserRepository:
    """
    Repository for User model operations.

    This repository handles all database operations related to user preferences
    and settings, including language selection and user profile management.

    Architecture:
        - Repository Pattern (data access abstraction)
        - Dependency Injection (Session injected via __init__)
        - Uncle Bob Compliance (small, focused methods)
        - Single Responsibility (only handles User data access)

    Example:
        ```python
        from bot.helpers.sql_helper import SESSION
        from bot.repositories.user_repository import UserRepository

        user_repo = UserRepository(SESSION)
        user = user_repo.get_or_create(user_id=123)
        user_repo.set_language(user_id=123, lang_code='en')
        ```

    Thread Safety:
        This repository is NOT thread-safe. Each request should use its own
        session or ensure proper session management.

    Observability:
        - DEBUG: Query execution, user creation
        - INFO: Language updates, user operations
        - WARNING: Missing users, invalid operations
        - ERROR: Database failures with full details
    """

    def __init__(self, session: Session | scoped_session) -> None:
        """
        Initialize the user repository.

        Args:
            session: SQLAlchemy session for database operations

        Raises:
            ValueError: If session is None

        Example:
            ```python
            from bot.helpers.sql_helper import SESSION
            repo = UserRepository(SESSION)
            ```

        Observability:
            - DEBUG: Repository initialization
        """
        if session is None:
            LOGGER.error('Attempted to initialize UserRepository with None session')
            raise ValueError('session cannot be None')

        self._session = session
        LOGGER.debug('UserRepository initialized')

    # ========== READ OPERATIONS ==========

    def get_or_create(self, user_id: int, default_lang: str = 'he') -> User:
        """
        Get user by ID, creating if not exists.

        This method implements the "get or create" pattern, ensuring that
        a User object always exists after the call.

        Args:
            user_id: Telegram user ID (chat_id)
            default_lang: Language code to use if creating new user

        Returns:
            User object (either existing or newly created)

        Example:
            ```python
            user = repo.get_or_create(user_id=123)
            print(f"User language: {user.language}")
            ```

        Observability:
            - DEBUG: User lookup, creation
            - INFO: New user created
            - WARNING: None
            - ERROR: Database failures
        """
        user = self._get_user(user_id)

        if user is None:
            return self._create_user(user_id, default_lang)

        return user

    def get(self, user_id: int) -> User | None:
        """
        Get user by ID, returning None if not exists.

        Use this method when you need to check if a user exists
        without creating a new record.

        Args:
            user_id: Telegram user ID (chat_id)

        Returns:
            User object if found, None otherwise

        Example:
            ```python
            user = repo.get(user_id=123)
            if user:
                print(f"Language: {user.language}")
            else:
                print("User not found")
            ```

        Observability:
            - DEBUG: User lookup
        """
        return self._get_user(user_id)

    def _get_user(self, user_id: int) -> User | None:
        """Query user from database."""
        LOGGER.debug(f'Querying user: {user_id}')
        return cast(User | None, self._session.query(User).filter(User.chat_id == user_id).first())  # type: ignore[redundant-cast]

    # ========== CREATE OPERATIONS ==========

    def _create_user(self, user_id: int, language: str) -> User:
        """Create new user with default settings."""
        LOGGER.info(f'Creating new user: {user_id} with language: {language}')

        user = User(chat_id=user_id, language=language)
        self._session.add(user)
        self._commit_transaction()

        LOGGER.info(f'User created successfully: {user_id}')
        return user

    # ========== UPDATE OPERATIONS ==========

    def set_language(self, user_id: int, lang_code: str) -> bool:
        """
        Update user's language preference.

        Args:
            user_id: Telegram user ID
            lang_code: Language code (e.g., 'he', 'en')

        Returns:
            True if update succeeded, False if user not found

        Example:
            ```python
            success = repo.set_language(user_id=123, lang_code='en')
            if success:
                print("Language updated")
            else:
                print("User not found")
            ```

        Observability:
            - INFO: Language update success
            - WARNING: User not found
            - ERROR: Database failures
        """
        user = self._get_user(user_id)

        if user is None:
            LOGGER.warning(f'Cannot update language: user {user_id} not found')
            return False

        return self._update_user_language(user, lang_code)

    def _update_user_language(self, user: User, lang_code: str) -> bool:
        """Update user's language and commit."""
        old_lang = user.language
        user.language = lang_code

        self._commit_transaction()

        LOGGER.info(
            f'Language updated for user {user.chat_id}: {old_lang} -> {lang_code}',
            extra={'user_id': user.chat_id, 'old_lang': old_lang, 'new_lang': lang_code},
        )
        return True

    # ========== DATABASE OPERATIONS ==========

    def _commit_transaction(self) -> None:
        """Commit current transaction."""
        try:
            self._session.commit()
        except Exception as e:
            LOGGER.error(f'Transaction commit failed: {e}', exc_info=True)
            self._session.rollback()
            raise
