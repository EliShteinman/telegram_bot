"""
Base domain model for all business entities.

This module provides the foundational model that all domain entities must inherit from.
It enforces immutability and provides common configuration for all domain models.
"""

from pydantic import BaseModel, ConfigDict


class BaseDomainModel(BaseModel):
    """
    Base class for all domain models in the system.

    Domain models are immutable business entities that represent core concepts.
    They enforce business rules through Pydantic validation and are safe to pass
    between layers without risking mutation.

    Key Characteristics:
    - Immutable (frozen=True): Cannot be modified after creation
    - Validated: All fields are validated at instantiation
    - Serializable: Can be converted to/from JSON
    - Type-safe: Full type hint support with mypy

    Example:
        ```python
        class User(BaseDomainModel):
            id: int
            name: str
            email: str

        user = User(id=1, name="Alice", email="alice@example.com")
        # user.name = "Bob"  # This will raise an error (frozen)
        ```
    """

    model_config = ConfigDict(
        # Immutability: Prevent accidental mutations
        frozen=True,
        # Strict validation: Reject invalid data early
        strict=True,
        # Allow arbitrary types for complex objects (e.g., pathlib.Path)
        arbitrary_types_allowed=True,
        # Use enum values instead of names in serialization
        use_enum_values=True,
        # Validate assignments (if frozen is disabled in subclass)
        validate_assignment=True,
        # Extra fields are forbidden (strict schema)
        extra='forbid',
    )
