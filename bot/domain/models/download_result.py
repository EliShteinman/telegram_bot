"""
DownloadResult domain model - Represents the outcome of a file download operation.

This model encapsulates all information about a download attempt, whether successful or failed.
"""

from pathlib import Path

from pydantic import Field, field_validator, model_validator

from bot.domain.models.base import BaseDomainModel


class DownloadResult(BaseDomainModel):
    """
    Domain model representing the result of a file download operation.

    This immutable result object contains all information needed to determine
    if a download succeeded and where the file was saved. It enforces business
    rules through validation (e.g., success=True requires a file_path).

    Attributes:
        success: Whether the download completed successfully
        file_path: Path to the downloaded file (required if success=True)
        error_message: Human-readable error description (required if success=False)
        file_size: Size of the downloaded file in bytes (optional)
        mime_type: MIME type of the downloaded file (optional)
        download_source: Source URL or identifier where the file was downloaded from (optional)
        display_name: Original display name for the file (optional, for upload/presentation)

    Business Rules:
        - If success=True, file_path must be provided
        - If success=False, error_message must be provided
        - file_size must be non-negative

    Example:
        ```python
        # Successful download
        result = DownloadResult(
            success=True,
            file_path=Path("/tmp/file.pdf"),
            file_size=1024000,
            mime_type="application/pdf"
        )

        # Failed download
        result = DownloadResult(
            success=False,
            error_message="Connection timeout"
        )
        ```
    """

    success: bool = Field(
        ...,
        description='Whether the download completed successfully',
    )

    file_path: Path | None = Field(
        default=None,
        description='Path to the downloaded file (required if success=True)',
        examples=[Path('/tmp/downloads/file.pdf')],
    )

    error_message: str | None = Field(
        default=None,
        description='Human-readable error description (required if success=False)',
        examples=['Connection timeout', 'File not found', 'Invalid URL'],
    )

    file_size: int | None = Field(
        default=None,
        description='Size of the downloaded file in bytes',
        ge=0,
        examples=[1024000, 0],
    )

    mime_type: str | None = Field(
        default=None,
        description='MIME type of the downloaded file',
        examples=['application/pdf', 'image/jpeg', 'video/mp4'],
    )

    download_source: str | None = Field(
        default=None,
        description='Source URL or identifier where the file was downloaded from',
        examples=['https://example.com/file.pdf', 'youtube:dQw4w9WgXcQ'],
    )

    display_name: str | None = Field(
        default=None,
        description='Original display name for the file (for upload/presentation)',
        examples=['My Video.mp4', 'Document.pdf', 'קציצות עוף.mp4'],
    )

    @model_validator(mode='after')
    def validate_success_consistency(self) -> 'DownloadResult':
        """
        Enforce business rule: success state must be consistent with fields.

        If success=True, file_path must be provided.
        If success=False, error_message must be provided.
        """
        if self.success and self.file_path is None:
            raise ValueError('file_path is required when success=True')

        if not self.success and not self.error_message:
            raise ValueError('error_message is required when success=False')

        return self

    @field_validator('file_path')
    @classmethod
    def validate_file_path_exists(cls, v: Path | None) -> Path | None:
        """
        Validate that the file_path points to an existing file.

        Note: This validation can be disabled for testing by setting the path to None.
        """
        if v is not None and not v.exists():
            raise ValueError(f'File does not exist: {v}')
        return v

    @property
    def is_success(self) -> bool:
        """Alias for success field (more readable in some contexts)."""
        return self.success

    @property
    def is_failure(self) -> bool:
        """Check if the download failed."""
        return not self.success
