"""
UploadResult domain model - Represents the outcome of a file upload operation.

This model encapsulates all information about an upload attempt to cloud storage.
"""

from pydantic import Field, field_validator, model_validator

from bot.domain.models.base import BaseDomainModel


class UploadResult(BaseDomainModel):
    """
    Domain model representing the result of a file upload operation.

    This immutable result object contains all information needed to determine
    if an upload succeeded and how to access the uploaded file. It enforces
    business rules through validation (e.g., success=True requires a file_id).

    Attributes:
        success: Whether the upload completed successfully
        file_id: Unique identifier of the uploaded file (required if success=True)
        file_name: Display name of the uploaded file (optional)
        web_link: URL to view/download the uploaded file (optional)
        error_message: Human-readable error description (required if success=False)
        uploaded_size: Size of the uploaded file in bytes (optional)

    Business Rules:
        - If success=True, file_id must be provided
        - If success=False, error_message must be provided
        - uploaded_size must be non-negative

    Example:
        ```python
        # Successful upload
        result = UploadResult(
            success=True,
            file_id="1A2B3C4D5E",
            file_name="document.pdf",
            web_link="https://drive.google.com/file/d/1A2B3C4D5E/view",
            uploaded_size=1024000
        )

        # Failed upload
        result = UploadResult(
            success=False,
            error_message="Authentication required"
        )
        ```
    """

    success: bool = Field(
        ...,
        description='Whether the upload completed successfully',
    )

    file_id: str | None = Field(
        default=None,
        description='Unique identifier of the uploaded file (required if success=True)',
        examples=['1A2B3C4D5E', 'abc123xyz789'],
    )

    file_name: str | None = Field(
        default=None,
        description='Display name of the uploaded file',
        examples=['document.pdf', 'photo.jpg'],
    )

    web_link: str | None = Field(
        default=None,
        description='URL to view/download the uploaded file',
        examples=[
            'https://drive.google.com/file/d/1A2B3C4D5E/view',
            'https://dropbox.com/s/abc123/file.pdf',
        ],
    )

    error_message: str | None = Field(
        default=None,
        description='Human-readable error description (required if success=False)',
        examples=[
            'Authentication required',
            'Insufficient storage space',
            'File too large',
        ],
    )

    uploaded_size: int | None = Field(
        default=None,
        description='Size of the uploaded file in bytes',
        ge=0,
        examples=[1024000, 0],
    )

    @model_validator(mode='after')
    def validate_success_consistency(self) -> 'UploadResult':
        """
        Enforce business rule: success state must be consistent with fields.

        If success=True, file_id must be provided.
        If success=False, error_message must be provided.
        """
        if self.success and not self.file_id:
            raise ValueError('file_id is required when success=True')

        if not self.success and not self.error_message:
            raise ValueError('error_message is required when success=False')

        return self

    @field_validator('file_id')
    @classmethod
    def validate_file_id_non_empty(cls, v: str | None) -> str | None:
        """Ensure file_id is not empty or whitespace-only if provided."""
        if v is not None and not v.strip():
            raise ValueError('file_id cannot be empty or whitespace-only')
        return v.strip() if v else None

    @property
    def is_success(self) -> bool:
        """Alias for success field (more readable in some contexts)."""
        return self.success

    @property
    def is_failure(self) -> bool:
        """Check if the upload failed."""
        return not self.success
