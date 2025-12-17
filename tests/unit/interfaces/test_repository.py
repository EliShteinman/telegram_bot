"""
Unit tests for IRepository protocol.

These tests verify that the protocol is correctly defined and that
implementations can be type-checked against it.
"""

import pytest
from pydantic import BaseModel

from bot.interfaces import IRepository


class User(BaseModel):
    """Sample entity for testing repository."""

    id: int
    name: str
    email: str


class MockUserRepository:
    """Mock implementation of IRepository[User] for testing."""

    def __init__(self):
        self._storage: dict[int, User] = {}

    async def get(self, id: int) -> User | None:
        """Mock get implementation."""
        return self._storage.get(id)

    async def save(self, entity: User) -> bool:
        """Mock save implementation."""
        self._storage[entity.id] = entity
        return True

    async def delete(self, id: int) -> bool:
        """Mock delete implementation."""
        if id in self._storage:
            del self._storage[id]
            return True
        return False

    async def find_all(self) -> list[User]:
        """Mock find_all implementation."""
        return list(self._storage.values())


class TestIRepository:
    """Test suite for IRepository protocol."""

    @pytest.mark.asyncio
    async def test_mock_implements_protocol(self):
        """Test that MockUserRepository implements IRepository protocol."""
        repo: IRepository[User] = MockUserRepository()

        # The fact that this type annotation works proves the protocol is satisfied
        assert repo is not None

    @pytest.mark.asyncio
    async def test_get_signature(self):
        """Test that get has correct signature."""
        repo: IRepository[User] = MockUserRepository()

        # Add a user first
        user = User(id=1, name='Alice', email='alice@example.com')
        await repo.save(user)

        # Test get
        result = await repo.get(1)

        assert result is not None
        assert isinstance(result, User)
        assert result.id == 1

    @pytest.mark.asyncio
    async def test_get_nonexistent_returns_none(self):
        """Test that get returns None for nonexistent entities."""
        repo: IRepository[User] = MockUserRepository()

        result = await repo.get(999)

        assert result is None

    @pytest.mark.asyncio
    async def test_save_signature(self):
        """Test that save has correct signature."""
        repo: IRepository[User] = MockUserRepository()

        user = User(id=1, name='Bob', email='bob@example.com')
        result = await repo.save(user)

        assert isinstance(result, bool)
        assert result is True

    @pytest.mark.asyncio
    async def test_save_and_retrieve(self):
        """Test that saved entities can be retrieved."""
        repo: IRepository[User] = MockUserRepository()

        user = User(id=1, name='Charlie', email='charlie@example.com')
        await repo.save(user)

        retrieved = await repo.get(1)

        assert retrieved is not None
        assert retrieved.name == 'Charlie'
        assert retrieved.email == 'charlie@example.com'

    @pytest.mark.asyncio
    async def test_delete_signature(self):
        """Test that delete has correct signature."""
        repo: IRepository[User] = MockUserRepository()

        # Add a user first
        user = User(id=1, name='David', email='david@example.com')
        await repo.save(user)

        # Delete it
        result = await repo.delete(1)

        assert isinstance(result, bool)
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_existing_entity(self):
        """Test that delete removes existing entities."""
        repo: IRepository[User] = MockUserRepository()

        user = User(id=1, name='Eve', email='eve@example.com')
        await repo.save(user)

        # Delete
        deleted = await repo.delete(1)
        assert deleted is True

        # Verify it's gone
        result = await repo.get(1)
        assert result is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_false(self):
        """Test that delete returns False for nonexistent entities."""
        repo: IRepository[User] = MockUserRepository()

        result = await repo.delete(999)

        assert result is False

    @pytest.mark.asyncio
    async def test_find_all_signature(self):
        """Test that find_all has correct signature."""
        repo: IRepository[User] = MockUserRepository()

        result = await repo.find_all()

        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_find_all_empty_repository(self):
        """Test that find_all returns empty list for empty repository."""
        repo: IRepository[User] = MockUserRepository()

        result = await repo.find_all()

        assert result == []

    @pytest.mark.asyncio
    async def test_find_all_multiple_entities(self):
        """Test that find_all returns all entities."""
        repo: IRepository[User] = MockUserRepository()

        # Add multiple users
        users = [
            User(id=1, name='Alice', email='alice@example.com'),
            User(id=2, name='Bob', email='bob@example.com'),
            User(id=3, name='Charlie', email='charlie@example.com'),
        ]

        for user in users:
            await repo.save(user)

        # Retrieve all
        result = await repo.find_all()

        assert len(result) == 3
        assert all(isinstance(u, User) for u in result)

    @pytest.mark.asyncio
    async def test_save_updates_existing_entity(self):
        """Test that save can update existing entities."""
        repo: IRepository[User] = MockUserRepository()

        # Create and save user
        user = User(id=1, name='Original', email='original@example.com')
        await repo.save(user)

        # Update and save again
        updated_user = User(id=1, name='Updated', email='updated@example.com')
        await repo.save(updated_user)

        # Retrieve and verify update
        result = await repo.get(1)
        assert result is not None
        assert result.name == 'Updated'
        assert result.email == 'updated@example.com'

    def test_protocol_structure(self):
        """Test that the protocol has the expected methods."""
        # Check that MockUserRepository satisfies the protocol structurally
        mock = MockUserRepository()
        assert hasattr(mock, 'get')
        assert hasattr(mock, 'save')
        assert hasattr(mock, 'delete')
        assert hasattr(mock, 'find_all')

    def test_generic_type_parameter(self):
        """Test that repository is generic over entity type."""
        # Create repository for User
        user_repo: IRepository[User] = MockUserRepository()

        # Type system should enforce User type
        assert user_repo is not None
