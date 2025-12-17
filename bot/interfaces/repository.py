"""
IRepository protocol - Generic contract for data access.

This protocol defines the interface for the Repository Pattern, which abstracts
data access and provides a collection-like interface for domain entities.
"""

from typing import Generic, Protocol, TypeVar

# Type variable for the entity type that the repository manages
T = TypeVar('T')


class IRepository(Protocol, Generic[T]):
    """
    Generic protocol for data repositories.

    This protocol defines the standard interface for all data repositories
    in the application. It provides CRUD operations (Create, Read, Update,
    Delete) for domain entities, abstracting away the underlying storage
    mechanism (SQL, NoSQL, file system, etc.).

    The Repository Pattern provides several benefits:
    - Separation of domain logic from data access logic
    - Centralized data access logic (DRY)
    - Easy to swap storage implementations
    - Simplified testing (mock repositories)

    Type Parameter:
        T: The type of domain entity this repository manages

    Example Implementation:
        ```python
        class UserRepository:
            async def get(self, id: int) -> User | None:
                # Fetch from database
                ...

            async def save(self, entity: User) -> bool:
                # Insert or update in database
                ...

            async def delete(self, id: int) -> bool:
                # Delete from database
                ...

            async def find_all(self) -> list[User]:
                # Fetch all users
                ...
        ```

    Usage:
        ```python
        user_repo: IRepository[User] = UserRepository()

        # Get user by ID
        user = await user_repo.get(123)

        # Save new user
        new_user = User(id=456, name="Alice")
        await user_repo.save(new_user)

        # Delete user
        await user_repo.delete(123)
        ```

    Note:
        This is a Protocol (structural subtyping). Repositories don't need to
        explicitly inherit; they just need matching method signatures.
    """

    async def get(self, id: int) -> T | None:
        """
        Retrieve an entity by its unique identifier.

        Args:
            id: The unique identifier of the entity

        Returns:
            The entity if found, None otherwise

        Raises:
            ValueError: If id is invalid (e.g., negative)

        Example:
            ```python
            user = await user_repository.get(123)
            if user:
                print(f"Found user: {user.name}")
            else:
                print("User not found")
            ```
        """
        ...

    async def save(self, entity: T) -> bool:
        """
        Persist an entity to the data store.

        This method handles both insert (new entity) and update (existing entity)
        operations. The repository determines whether to insert or update based
        on the entity's state.

        Args:
            entity: The domain entity to save

        Returns:
            True if the save operation succeeded, False otherwise

        Raises:
            ValueError: If entity is invalid or violates constraints

        Example:
            ```python
            user = User(id=123, name="Alice", email="alice@example.com")
            success = await user_repository.save(user)
            if success:
                print("User saved successfully")
            ```
        """
        ...

    async def delete(self, id: int) -> bool:
        """
        Remove an entity from the data store.

        Args:
            id: The unique identifier of the entity to delete

        Returns:
            True if the entity was deleted, False if it didn't exist

        Raises:
            ValueError: If id is invalid

        Example:
            ```python
            deleted = await user_repository.delete(123)
            if deleted:
                print("User deleted")
            else:
                print("User not found")
            ```
        """
        ...

    async def find_all(self) -> list[T]:
        """
        Retrieve all entities from the data store.

        Warning: Use with caution on large datasets. Consider adding
        pagination parameters in concrete implementations.

        Returns:
            List of all entities (empty list if none exist)

        Example:
            ```python
            all_users = await user_repository.find_all()
            print(f"Total users: {len(all_users)}")
            ```
        """
        ...
