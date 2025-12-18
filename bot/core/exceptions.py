"""
Custom exception hierarchy for the Telegram bot.

This module defines domain-specific exceptions that inherit from a base BotError.
All exceptions should be raised with descriptive messages and preserve the exception
chain using 'from' syntax when wrapping underlying exceptions.

Architecture:
    - BotError: Base exception for all bot-related errors
    - Domain-specific exceptions: AuthenticationError, StorageError, DownloadError
    - Specific error types: More granular exceptions for precise error handling

CLAUDE.md Section 11 Compliance:
    - Fail Fast, Fail Loud: Raise specific exceptions, don't return False/None
    - Custom Hierarchy: Domain-specific exceptions for better error handling
    - Exception Chaining: Always use 'from e' to preserve context
"""


class BotError(Exception):
    """Base exception for all bot-related errors."""

    pass


# ========== AUTHENTICATION ERRORS ==========


class AuthenticationError(BotError):
    """Base class for authentication-related errors."""

    pass


class OAuthFlowMissingError(AuthenticationError):
    """Raised when no active OAuth flow exists for a user."""

    pass


class RefreshTokenMissingError(AuthenticationError):
    """Raised when credentials lack a refresh token."""

    pass


class TokenExchangeError(AuthenticationError):
    """Raised when OAuth token exchange fails."""

    pass


# ========== STORAGE ERRORS (Google Drive) ==========


class StorageError(BotError):
    """Base class for Google Drive storage-related errors."""

    pass


class DriveUploadError(StorageError):
    """Raised when file upload to Google Drive fails."""

    pass


class DriveDeleteError(StorageError):
    """Raised when file deletion from Google Drive fails."""

    pass


class DriveCloneError(StorageError):
    """Raised when cloning/copying Google Drive files fails."""

    pass


class DrivePermissionError(StorageError):
    """Raised when insufficient permissions for Drive operation."""

    pass


class DriveFolderNotFoundError(StorageError):
    """Raised when parent folder not found in Google Drive."""

    pass


class DriveRateLimitError(StorageError):
    """Raised when Google Drive API rate limit exceeded."""

    pass


class DriveAPIError(StorageError):
    """Raised when Google Drive API returns an error."""

    pass


# ========== DOWNLOAD ERRORS ==========


class DownloadError(BotError):
    """Base class for download-related errors."""

    pass


class UnsupportedURLError(DownloadError):
    """Raised when no downloader supports the provided URL."""

    pass


class NetworkError(DownloadError):
    """Raised when network request fails during download."""

    pass


class DownloadTimeoutError(DownloadError):
    """Raised when download exceeds timeout limit."""

    pass


# ========== VALIDATION ERRORS ==========


class ValidationError(BotError):
    """Base class for validation-related errors."""

    pass


class InvalidFilePathError(ValidationError):
    """Raised when file path is invalid or doesn't exist."""

    pass


class InvalidURLError(ValidationError):
    """Raised when URL format is invalid."""

    pass


class InvalidGoogleDriveURLError(ValidationError):
    """Raised when Google Drive URL is malformed."""

    pass


# ========== REPOSITORY ERRORS ==========


class RepositoryError(BotError):
    """Base class for database repository errors."""

    pass


class DatabaseConnectionError(RepositoryError):
    """Raised when database connection fails."""

    pass


class SerializationError(RepositoryError):
    """Raised when credential serialization/deserialization fails."""

    pass
