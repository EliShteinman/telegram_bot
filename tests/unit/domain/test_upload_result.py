"""
Unit tests for UploadResult domain model.

These tests verify that UploadResult correctly models upload outcomes
and enforces business rules about success/failure consistency.
"""

import pytest
from pydantic import ValidationError

from bot.domain.models import UploadResult


class TestUploadResult:
    """Test suite for UploadResult domain model."""

    def test_create_successful_result(self):
        """Test creating a successful upload result."""
        result = UploadResult(
            success=True,
            file_id='1A2B3C4D5E',
            file_name='document.pdf',
            web_link='https://drive.google.com/file/d/1A2B3C4D5E/view',
            uploaded_size=1024000,
        )

        assert result.success is True
        assert result.is_success is True
        assert result.is_failure is False
        assert result.file_id == '1A2B3C4D5E'
        assert result.file_name == 'document.pdf'
        assert 'drive.google.com' in result.web_link  # type: ignore
        assert result.uploaded_size == 1024000
        assert result.error_message is None

    def test_create_failed_result(self):
        """Test creating a failed upload result."""
        result = UploadResult(success=False, error_message='Authentication required')

        assert result.success is False
        assert result.is_success is False
        assert result.is_failure is True
        assert result.file_id is None
        assert result.error_message == 'Authentication required'

    def test_success_requires_file_id(self):
        """Test that success=True requires file_id to be set."""
        with pytest.raises(ValidationError) as exc_info:
            UploadResult(success=True, file_name='test.pdf')

        assert 'file_id' in str(exc_info.value).lower()

    def test_failure_requires_error_message(self):
        """Test that success=False requires error_message to be set."""
        with pytest.raises(ValidationError) as exc_info:
            UploadResult(success=False, file_id='123')

        assert 'error_message' in str(exc_info.value).lower()

    def test_empty_file_id_rejected(self):
        """Test that empty file_id is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UploadResult(success=True, file_id='')

        assert 'file_id' in str(exc_info.value).lower()

    def test_whitespace_file_id_rejected(self):
        """Test that whitespace-only file_id is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UploadResult(success=True, file_id='   ')

        assert 'file_id' in str(exc_info.value).lower()

    def test_file_id_trimmed(self):
        """Test that file_id is trimmed of whitespace."""
        result = UploadResult(success=True, file_id='  ABC123  ')

        assert result.file_id == 'ABC123'

    def test_negative_uploaded_size_rejected(self):
        """Test that negative uploaded_size is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UploadResult(success=True, file_id='123', uploaded_size=-1)

        assert 'uploaded_size' in str(exc_info.value).lower()

    def test_zero_uploaded_size_allowed(self):
        """Test that zero uploaded size is allowed (empty file)."""
        result = UploadResult(success=True, file_id='123', uploaded_size=0)

        assert result.uploaded_size == 0

    def test_minimal_success_result(self):
        """Test creating minimal successful result (only required fields)."""
        result = UploadResult(success=True, file_id='ABC123')

        assert result.success is True
        assert result.file_id == 'ABC123'
        assert result.file_name is None
        assert result.web_link is None

    def test_minimal_failure_result(self):
        """Test creating minimal failure result (only required fields)."""
        result = UploadResult(success=False, error_message='Upload failed')

        assert result.success is False
        assert result.error_message == 'Upload failed'
        assert result.file_id is None

    def test_full_successful_result(self):
        """Test creating a result with all fields populated."""
        result = UploadResult(
            success=True,
            file_id='1A2B3C4D5E',
            file_name='presentation.pptx',
            web_link='https://drive.google.com/file/d/1A2B3C4D5E/view',
            uploaded_size=5242880,  # 5 MB
        )

        assert result.file_id == '1A2B3C4D5E'
        assert result.file_name == 'presentation.pptx'
        assert result.uploaded_size == 5242880

    def test_immutability(self):
        """Test that UploadResult is immutable."""
        result = UploadResult(success=True, file_id='123')

        with pytest.raises(ValidationError):
            result.file_id = '456'

    def test_serialization(self):
        """Test that UploadResult can be serialized."""
        result = UploadResult(
            success=True,
            file_id='123',
            file_name='test.pdf',
            web_link='https://example.com/file',
            uploaded_size=1000,
        )

        data = result.model_dump()

        assert data['success'] is True
        assert data['file_id'] == '123'
        assert data['file_name'] == 'test.pdf'
        assert data['uploaded_size'] == 1000

    def test_deserialization(self):
        """Test that UploadResult can be created from dict."""
        data = {
            'success': True,
            'file_id': '123',
            'file_name': 'test.pdf',
            'web_link': 'https://example.com/file',
            'uploaded_size': 1000,
        }

        result = UploadResult(**data)  # type: ignore[arg-type]

        assert result.success is True
        assert result.file_id == '123'

    def test_extra_fields_forbidden(self):
        """Test that extra fields are not allowed."""
        with pytest.raises(ValidationError):
            UploadResult(
                success=True,
                file_id='123',
                extra_field='not_allowed',  # type: ignore[call-arg]
            )

    def test_common_error_scenarios(self):
        """Test common error message patterns."""
        error_messages = [
            'Authentication required',
            'Insufficient storage space',
            'File too large',
            'Invalid file type',
            'Rate limit exceeded',
        ]

        for error_msg in error_messages:
            result = UploadResult(success=False, error_message=error_msg)
            assert result.error_message == error_msg
            assert result.is_failure is True
