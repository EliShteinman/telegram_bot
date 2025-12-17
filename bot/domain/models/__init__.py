"""
Domain models - Core business entities.

All domain models inherit from BaseDomainModel to ensure consistent behavior:
- Immutability (frozen=True)
- Validation at instantiation
- JSON serialization support
- Type safety
"""

from bot.domain.models.base import BaseDomainModel
from bot.domain.models.download_result import DownloadResult
from bot.domain.models.drive_file import DriveFile
from bot.domain.models.upload_result import UploadResult

__all__ = [
    'BaseDomainModel',
    'DownloadResult',
    'DriveFile',
    'UploadResult',
]
