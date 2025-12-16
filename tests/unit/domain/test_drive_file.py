"""
Unit tests for DriveFile domain model.

These tests verify that DriveFile correctly models Google Drive file metadata
and enforces all business rules.
"""
from datetime import datetime

import pytest
from pydantic import ValidationError

from bot.domain.models import DriveFile


class TestDriveFile:
    """Test suite for DriveFile domain model."""

    def test_create_valid_file(self):
        """Test creating a valid file with minimal fields."""
        file = DriveFile(
            id='1A2B3C4D5E', name='document.pdf', mime_type='application/pdf'
        )

        assert file.id == '1A2B3C4D5E'
        assert file.name == 'document.pdf'
        assert file.mime_type == 'application/pdf'
        assert file.size is None
        assert file.is_folder is False

    def test_create_file_with_all_fields(self):
        """Test creating a file with all optional fields populated."""
        created = datetime(2024, 1, 1, 12, 0, 0)
        modified = datetime(2024, 1, 2, 12, 0, 0)

        file = DriveFile(
            id='1A2B3C4D5E',
            name='document.pdf',
            mime_type='application/pdf',
            size=1024000,
            created_time=created,
            modified_time=modified,
            web_view_link='https://drive.google.com/file/d/1A2B3C4D5E/view',
            web_content_link='https://drive.google.com/uc?id=1A2B3C4D5E&export=download',
        )

        assert file.id == '1A2B3C4D5E'
        assert file.size == 1024000
        assert file.created_time == created
        assert file.modified_time == modified
        assert 'drive.google.com' in file.web_view_link  # type: ignore
        assert file.is_folder is False

    def test_create_folder(self):
        """Test creating a folder (special mime_type)."""
        folder = DriveFile(
            id='FOLDER123',
            name='My Folder',
            mime_type='application/vnd.google-apps.folder',
        )

        assert folder.is_folder is True
        assert folder.size is None  # Folders don't have size

    def test_file_type_categorization(self):
        """Test that file_type property correctly categorizes files."""
        # Folder
        folder = DriveFile(
            id='1', name='Folder', mime_type='application/vnd.google-apps.folder'
        )
        assert folder.file_type == 'folder'

        # Document
        doc = DriveFile(id='2', name='doc.pdf', mime_type='application/pdf')
        assert doc.file_type == 'document'

        # Media - Image
        image = DriveFile(id='3', name='photo.jpg', mime_type='image/jpeg')
        assert image.file_type == 'media'

        # Media - Video
        video = DriveFile(id='4', name='video.mp4', mime_type='video/mp4')
        assert video.file_type == 'media'

        # Other
        binary = DriveFile(id='5', name='app.exe', mime_type='application/octet-stream')
        assert binary.file_type == 'other'

    def test_empty_id_validation(self):
        """Test that empty ID is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            DriveFile(id='', name='test', mime_type='text/plain')

        assert 'id' in str(exc_info.value).lower()

    def test_empty_name_validation(self):
        """Test that empty name is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            DriveFile(id='123', name='', mime_type='text/plain')

        assert 'name' in str(exc_info.value).lower()

    def test_empty_mime_type_validation(self):
        """Test that empty mime_type is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            DriveFile(id='123', name='test', mime_type='')

        assert 'mime_type' in str(exc_info.value).lower()

    def test_whitespace_only_fields_rejected(self):
        """Test that whitespace-only values are rejected for critical fields."""
        with pytest.raises(ValidationError):
            DriveFile(id='   ', name='test', mime_type='text/plain')

        with pytest.raises(ValidationError):
            DriveFile(id='123', name='   ', mime_type='text/plain')

        with pytest.raises(ValidationError):
            DriveFile(id='123', name='test', mime_type='   ')

    def test_negative_size_validation(self):
        """Test that negative file size is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            DriveFile(id='123', name='test', mime_type='text/plain', size=-1)

        assert 'size' in str(exc_info.value).lower()

    def test_immutability(self):
        """Test that DriveFile is immutable."""
        file = DriveFile(id='123', name='test.txt', mime_type='text/plain')

        with pytest.raises(ValidationError):
            file.name = 'new_name.txt'  # type: ignore

    def test_serialization(self):
        """Test that DriveFile can be serialized to dict."""
        file = DriveFile(
            id='123', name='test.pdf', mime_type='application/pdf', size=1000
        )

        data = file.model_dump()

        assert data['id'] == '123'
        assert data['name'] == 'test.pdf'
        assert data['mime_type'] == 'application/pdf'
        assert data['size'] == 1000

    def test_deserialization(self):
        """Test that DriveFile can be created from dict."""
        data = {
            'id': '123',
            'name': 'test.pdf',
            'mime_type': 'application/pdf',
            'size': 1000,
        }

        file = DriveFile(**data)

        assert file.id == '123'
        assert file.name == 'test.pdf'
        assert file.size == 1000

    def test_extra_fields_forbidden(self):
        """Test that extra fields are not allowed."""
        with pytest.raises(ValidationError):
            DriveFile(
                id='123',
                name='test',
                mime_type='text/plain',
                extra_field='not_allowed',  # type: ignore
            )
