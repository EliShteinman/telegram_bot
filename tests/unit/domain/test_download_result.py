"""
Unit tests for DownloadResult domain model.

These tests verify that DownloadResult correctly models download outcomes
and enforces business rules about success/failure consistency.
"""
from pathlib import Path

import pytest
from pydantic import ValidationError

from bot.domain.models import DownloadResult


class TestDownloadResult:
    """Test suite for DownloadResult domain model."""

    def test_create_successful_result(self, tmp_path):
        """Test creating a successful download result."""
        # Create a temporary file
        test_file = tmp_path / 'test.pdf'
        test_file.write_text('test content')

        result = DownloadResult(
            success=True,
            file_path=test_file,
            file_size=1024,
            mime_type='application/pdf',
            download_source='https://example.com/file.pdf',
        )

        assert result.success is True
        assert result.is_success is True
        assert result.is_failure is False
        assert result.file_path == test_file
        assert result.file_size == 1024
        assert result.mime_type == 'application/pdf'
        assert result.error_message is None

    def test_create_failed_result(self):
        """Test creating a failed download result."""
        result = DownloadResult(
            success=False,
            error_message='Connection timeout',
            download_source='https://example.com/file.pdf',
        )

        assert result.success is False
        assert result.is_success is False
        assert result.is_failure is True
        assert result.file_path is None
        assert result.error_message == 'Connection timeout'

    def test_success_requires_file_path(self):
        """Test that success=True requires file_path to be set."""
        with pytest.raises(ValidationError) as exc_info:
            DownloadResult(success=True, file_size=1000)

        assert 'file_path' in str(exc_info.value).lower()

    def test_failure_requires_error_message(self):
        """Test that success=False requires error_message to be set."""
        with pytest.raises(ValidationError) as exc_info:
            DownloadResult(success=False)

        assert 'error_message' in str(exc_info.value).lower()

    def test_file_path_must_exist(self, tmp_path):
        """Test that file_path validation checks file existence."""
        non_existent = tmp_path / 'does_not_exist.txt'

        with pytest.raises(ValidationError) as exc_info:
            DownloadResult(success=True, file_path=non_existent)

        assert 'exist' in str(exc_info.value).lower()

    def test_negative_file_size_rejected(self, tmp_path):
        """Test that negative file size is rejected."""
        test_file = tmp_path / 'test.txt'
        test_file.write_text('content')

        with pytest.raises(ValidationError) as exc_info:
            DownloadResult(success=True, file_path=test_file, file_size=-1)

        assert 'file_size' in str(exc_info.value).lower()

    def test_zero_file_size_allowed(self, tmp_path):
        """Test that zero file size is allowed (empty file)."""
        test_file = tmp_path / 'empty.txt'
        test_file.write_text('')

        result = DownloadResult(success=True, file_path=test_file, file_size=0)

        assert result.file_size == 0

    def test_minimal_success_result(self, tmp_path):
        """Test creating minimal successful result (only required fields)."""
        test_file = tmp_path / 'test.txt'
        test_file.write_text('content')

        result = DownloadResult(success=True, file_path=test_file)

        assert result.success is True
        assert result.file_path == test_file
        assert result.file_size is None
        assert result.mime_type is None

    def test_minimal_failure_result(self):
        """Test creating minimal failure result (only required fields)."""
        result = DownloadResult(success=False, error_message='Error occurred')

        assert result.success is False
        assert result.error_message == 'Error occurred'
        assert result.file_path is None

    def test_immutability(self, tmp_path):
        """Test that DownloadResult is immutable."""
        test_file = tmp_path / 'test.txt'
        test_file.write_text('content')

        result = DownloadResult(success=True, file_path=test_file)

        with pytest.raises(ValidationError):
            result.success = False  # type: ignore

    def test_serialization(self, tmp_path):
        """Test that DownloadResult can be serialized."""
        test_file = tmp_path / 'test.txt'
        test_file.write_text('content')

        result = DownloadResult(
            success=True, file_path=test_file, file_size=100, mime_type='text/plain'
        )

        data = result.model_dump()

        assert data['success'] is True
        assert data['file_path'] == test_file
        assert data['file_size'] == 100

    def test_extra_fields_forbidden(self, tmp_path):
        """Test that extra fields are not allowed."""
        test_file = tmp_path / 'test.txt'
        test_file.write_text('content')

        with pytest.raises(ValidationError):
            DownloadResult(
                success=True,
                file_path=test_file,
                extra_field='not_allowed',  # type: ignore
            )

    def test_common_error_scenarios(self):
        """Test common error message patterns."""
        error_messages = [
            'Connection timeout',
            'File not found',
            'Invalid URL',
            'Permission denied',
            'Network unreachable',
        ]

        for error_msg in error_messages:
            result = DownloadResult(success=False, error_message=error_msg)
            assert result.error_message == error_msg
            assert result.is_failure is True
