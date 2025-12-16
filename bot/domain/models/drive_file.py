"""
DriveFile domain model - Represents a Google Drive file or folder.

This model encapsulates all metadata about a file stored in Google Drive,
ensuring type safety and validation across the application.
"""
from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from bot.domain.models.base import BaseDomainModel


class DriveFile(BaseDomainModel):
    """
    Domain model representing a Google Drive file or folder.

    This immutable model contains all metadata needed to work with Google Drive files.
    It enforces business rules (e.g., valid file IDs, non-empty names) through validation.

    Attributes:
        id: Unique Google Drive file/folder ID
        name: Display name of the file/folder
        mime_type: MIME type (e.g., 'application/pdf', 'application/vnd.google-apps.folder')
        size: File size in bytes (None for folders and Google Workspace files)
        created_time: Timestamp when the file was created (optional)
        modified_time: Timestamp when the file was last modified (optional)
        web_view_link: URL to view the file in Google Drive web interface (optional)
        web_content_link: URL to download the file content (optional)
        is_folder: Computed property indicating if this is a folder

    Example:
        ```python
        file = DriveFile(
            id="1A2B3C4D5E",
            name="document.pdf",
            mime_type="application/pdf",
            size=1024000
        )
        assert file.is_folder is False
        ```
    """

    id: str = Field(
        ...,
        description='Unique Google Drive file/folder ID',
        min_length=1,
        examples=['1A2B3C4D5E', 'root'],
    )

    name: str = Field(
        ...,
        description='Display name of the file/folder',
        min_length=1,
        examples=['document.pdf', 'My Folder'],
    )

    mime_type: str = Field(
        ...,
        description='MIME type of the file',
        min_length=1,
        examples=[
            'application/pdf',
            'application/vnd.google-apps.folder',
            'image/jpeg',
        ],
    )

    size: int | None = Field(
        default=None,
        description='File size in bytes (None for folders and Google Workspace files)',
        ge=0,
        examples=[1024000, None],
    )

    created_time: datetime | None = Field(
        default=None,
        description='Timestamp when the file was created',
    )

    modified_time: datetime | None = Field(
        default=None,
        description='Timestamp when the file was last modified',
    )

    web_view_link: str | None = Field(
        default=None,
        description='URL to view the file in Google Drive',
        examples=['https://drive.google.com/file/d/1A2B3C4D5E/view'],
    )

    web_content_link: str | None = Field(
        default=None,
        description='URL to download the file content',
        examples=['https://drive.google.com/uc?id=1A2B3C4D5E&export=download'],
    )

    @property
    def is_folder(self) -> bool:
        """
        Check if this DriveFile represents a folder.

        Returns:
            True if mime_type indicates a Google Drive folder, False otherwise
        """
        return self.mime_type == 'application/vnd.google-apps.folder'

    @property
    def file_type(self) -> Literal['folder', 'document', 'media', 'other']:
        """
        Categorize the file based on its MIME type.

        Returns:
            Category of the file: 'folder', 'document', 'media', or 'other'
        """
        if self.is_folder:
            return 'folder'
        elif self.mime_type.startswith('image/') or self.mime_type.startswith(
            'video/'
        ) or self.mime_type.startswith('audio/'):
            return 'media'
        elif (
            'document' in self.mime_type
            or 'pdf' in self.mime_type
            or 'text' in self.mime_type
        ):
            return 'document'
        else:
            return 'other'

    @field_validator('id', 'name', 'mime_type')
    @classmethod
    def validate_non_empty_string(cls, v: str) -> str:
        """Ensure critical string fields are not empty or whitespace-only."""
        if not v or not v.strip():
            raise ValueError('Field cannot be empty or whitespace-only')
        return v.strip()
