"""
Unit tests for BaseDomainModel.

These tests verify that the base domain model enforces immutability,
validation, and other core business rules.
"""
import pytest
from pydantic import Field, ValidationError

from bot.domain.models.base import BaseDomainModel


class SampleModel(BaseDomainModel):
    """Sample model for testing BaseDomainModel behavior."""

    id: int = Field(..., gt=0)
    name: str = Field(..., min_length=1)
    value: float | None = None


class TestBaseDomainModel:
    """Test suite for BaseDomainModel."""

    def test_valid_model_creation(self):
        """Test that valid models can be created successfully."""
        model = SampleModel(id=1, name='Test')

        assert model.id == 1
        assert model.name == 'Test'
        assert model.value is None

    def test_model_with_optional_field(self):
        """Test that optional fields work correctly."""
        model = SampleModel(id=1, name='Test', value=3.14)

        assert model.value == 3.14

    def test_model_immutability(self):
        """Test that domain models are immutable (frozen)."""
        model = SampleModel(id=1, name='Test')

        with pytest.raises(ValidationError) as exc_info:
            model.id = 2  # type: ignore

        assert 'frozen' in str(exc_info.value).lower()

    def test_validation_on_creation(self):
        """Test that validation rules are enforced at creation."""
        # Invalid id (must be > 0)
        with pytest.raises(ValidationError) as exc_info:
            SampleModel(id=0, name='Test')

        assert 'id' in str(exc_info.value).lower()

        # Invalid name (must be non-empty)
        with pytest.raises(ValidationError) as exc_info:
            SampleModel(id=1, name='')

        assert 'name' in str(exc_info.value).lower()

    def test_extra_fields_forbidden(self):
        """Test that extra fields are not allowed (strict schema)."""
        with pytest.raises(ValidationError) as exc_info:
            SampleModel(id=1, name='Test', unknown_field='value')  # type: ignore

        assert 'extra' in str(exc_info.value).lower() or 'unexpected' in str(
            exc_info.value
        ).lower()

    def test_model_serialization(self):
        """Test that models can be serialized to dict/JSON."""
        model = SampleModel(id=1, name='Test', value=3.14)

        data = model.model_dump()

        assert data == {'id': 1, 'name': 'Test', 'value': 3.14}

    def test_model_deserialization(self):
        """Test that models can be created from dict."""
        data = {'id': 1, 'name': 'Test', 'value': 3.14}

        model = SampleModel(**data)

        assert model.id == 1
        assert model.name == 'Test'
        assert model.value == 3.14

    def test_model_json_serialization(self):
        """Test that models can be serialized to JSON string."""
        model = SampleModel(id=1, name='Test', value=3.14)

        json_str = model.model_dump_json()

        assert '"id":1' in json_str or '"id": 1' in json_str
        assert '"name":"Test"' in json_str or '"name": "Test"' in json_str

    def test_model_equality(self):
        """Test that models with same values are equal."""
        model1 = SampleModel(id=1, name='Test')
        model2 = SampleModel(id=1, name='Test')

        assert model1 == model2

    def test_model_inequality(self):
        """Test that models with different values are not equal."""
        model1 = SampleModel(id=1, name='Test1')
        model2 = SampleModel(id=1, name='Test2')

        assert model1 != model2
