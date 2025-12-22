"""
Tests for bot/core/exceptions.py

Tests validate that custom exception hierarchy is correctly defined and that
exceptions inherit from appropriate base classes for proper error handling.
"""

import pytest

from bot.core.exceptions import (
    AuthenticationError,
    BotError,
    DatabaseConnectionError,
    DownloadError,
    DownloadTimeoutError,
    DriveAPIError,
    DriveCloneError,
    DriveDeleteError,
    DriveFolderNotFoundError,
    DrivePermissionError,
    DriveRateLimitError,
    DriveUploadError,
    InvalidFilePathError,
    InvalidGoogleDriveURLError,
    InvalidURLError,
    NetworkError,
    OAuthFlowMissingError,
    RefreshTokenMissingError,
    RepositoryError,
    SerializationError,
    StorageError,
    TokenExchangeError,
    UnsupportedURLError,
    ValidationError,
)


class TestBaseExceptionHierarchy:
    """Test that BotError is the root of the exception hierarchy."""

    def test_bot_error_inherits_from_exception(self) -> None:
        """Test that BotError is a subclass of Exception."""
        assert issubclass(BotError, Exception)

    def test_bot_error_can_be_instantiated(self) -> None:
        """Test that BotError can be created with a message."""
        error = BotError('Test error message')
        assert str(error) == 'Test error message'

    def test_bot_error_can_be_raised_and_caught(self) -> None:
        """Test that BotError can be raised and caught."""
        with pytest.raises(BotError, match='Test error'):
            raise BotError('Test error')


class TestAuthenticationExceptions:
    """Test authentication-related exception hierarchy."""

    def test_authentication_error_inherits_from_bot_error(self) -> None:
        """Test that AuthenticationError is a BotError."""
        assert issubclass(AuthenticationError, BotError)

    def test_oauth_flow_missing_error_inherits_from_authentication_error(self) -> None:
        """Test that OAuthFlowMissingError is an AuthenticationError."""
        assert issubclass(OAuthFlowMissingError, AuthenticationError)

    def test_refresh_token_missing_error_inherits_from_authentication_error(self) -> None:
        """Test that RefreshTokenMissingError is an AuthenticationError."""
        assert issubclass(RefreshTokenMissingError, AuthenticationError)

    def test_token_exchange_error_inherits_from_authentication_error(self) -> None:
        """Test that TokenExchangeError is an AuthenticationError."""
        assert issubclass(TokenExchangeError, AuthenticationError)

    def test_oauth_flow_missing_error_caught_by_auth_error(self) -> None:
        """Test that OAuthFlowMissingError can be caught as AuthenticationError."""
        with pytest.raises(AuthenticationError):
            raise OAuthFlowMissingError('No OAuth flow')

    def test_refresh_token_missing_error_caught_by_auth_error(self) -> None:
        """Test that RefreshTokenMissingError can be caught as AuthenticationError."""
        with pytest.raises(AuthenticationError):
            raise RefreshTokenMissingError('No refresh token')

    def test_token_exchange_error_caught_by_auth_error(self) -> None:
        """Test that TokenExchangeError can be caught as AuthenticationError."""
        with pytest.raises(AuthenticationError):
            raise TokenExchangeError('Token exchange failed')

    def test_authentication_errors_caught_by_bot_error(self) -> None:
        """Test that AuthenticationError can be caught as BotError."""
        with pytest.raises(BotError):
            raise AuthenticationError('Auth failed')


class TestStorageExceptions:
    """Test storage-related exception hierarchy."""

    def test_storage_error_inherits_from_bot_error(self) -> None:
        """Test that StorageError is a BotError."""
        assert issubclass(StorageError, BotError)

    def test_drive_upload_error_inherits_from_storage_error(self) -> None:
        """Test that DriveUploadError is a StorageError."""
        assert issubclass(DriveUploadError, StorageError)

    def test_drive_delete_error_inherits_from_storage_error(self) -> None:
        """Test that DriveDeleteError is a StorageError."""
        assert issubclass(DriveDeleteError, StorageError)

    def test_drive_clone_error_inherits_from_storage_error(self) -> None:
        """Test that DriveCloneError is a StorageError."""
        assert issubclass(DriveCloneError, StorageError)

    def test_drive_permission_error_inherits_from_storage_error(self) -> None:
        """Test that DrivePermissionError is a StorageError."""
        assert issubclass(DrivePermissionError, StorageError)

    def test_drive_folder_not_found_error_inherits_from_storage_error(self) -> None:
        """Test that DriveFolderNotFoundError is a StorageError."""
        assert issubclass(DriveFolderNotFoundError, StorageError)

    def test_drive_rate_limit_error_inherits_from_storage_error(self) -> None:
        """Test that DriveRateLimitError is a StorageError."""
        assert issubclass(DriveRateLimitError, StorageError)

    def test_drive_api_error_inherits_from_storage_error(self) -> None:
        """Test that DriveAPIError is a StorageError."""
        assert issubclass(DriveAPIError, StorageError)

    def test_drive_upload_error_caught_by_storage_error(self) -> None:
        """Test that DriveUploadError can be caught as StorageError."""
        with pytest.raises(StorageError):
            raise DriveUploadError('Upload failed')

    def test_drive_permission_error_caught_by_storage_error(self) -> None:
        """Test that DrivePermissionError can be caught as StorageError."""
        with pytest.raises(StorageError):
            raise DrivePermissionError('Permission denied')

    def test_drive_rate_limit_error_caught_by_storage_error(self) -> None:
        """Test that DriveRateLimitError can be caught as StorageError."""
        with pytest.raises(StorageError):
            raise DriveRateLimitError('Rate limit exceeded')


class TestDownloadExceptions:
    """Test download-related exception hierarchy."""

    def test_download_error_inherits_from_bot_error(self) -> None:
        """Test that DownloadError is a BotError."""
        assert issubclass(DownloadError, BotError)

    def test_unsupported_url_error_inherits_from_download_error(self) -> None:
        """Test that UnsupportedURLError is a DownloadError."""
        assert issubclass(UnsupportedURLError, DownloadError)

    def test_network_error_inherits_from_download_error(self) -> None:
        """Test that NetworkError is a DownloadError."""
        assert issubclass(NetworkError, DownloadError)

    def test_download_timeout_error_inherits_from_download_error(self) -> None:
        """Test that DownloadTimeoutError is a DownloadError."""
        assert issubclass(DownloadTimeoutError, DownloadError)

    def test_unsupported_url_error_caught_by_download_error(self) -> None:
        """Test that UnsupportedURLError can be caught as DownloadError."""
        with pytest.raises(DownloadError):
            raise UnsupportedURLError('Unsupported URL')

    def test_network_error_caught_by_download_error(self) -> None:
        """Test that NetworkError can be caught as DownloadError."""
        with pytest.raises(DownloadError):
            raise NetworkError('Network failure')

    def test_download_timeout_error_caught_by_download_error(self) -> None:
        """Test that DownloadTimeoutError can be caught as DownloadError."""
        with pytest.raises(DownloadError):
            raise DownloadTimeoutError('Timeout exceeded')


class TestValidationExceptions:
    """Test validation-related exception hierarchy."""

    def test_validation_error_inherits_from_bot_error(self) -> None:
        """Test that ValidationError is a BotError."""
        assert issubclass(ValidationError, BotError)

    def test_invalid_file_path_error_inherits_from_validation_error(self) -> None:
        """Test that InvalidFilePathError is a ValidationError."""
        assert issubclass(InvalidFilePathError, ValidationError)

    def test_invalid_url_error_inherits_from_validation_error(self) -> None:
        """Test that InvalidURLError is a ValidationError."""
        assert issubclass(InvalidURLError, ValidationError)

    def test_invalid_google_drive_url_error_inherits_from_validation_error(self) -> None:
        """Test that InvalidGoogleDriveURLError is a ValidationError."""
        assert issubclass(InvalidGoogleDriveURLError, ValidationError)

    def test_invalid_file_path_error_caught_by_validation_error(self) -> None:
        """Test that InvalidFilePathError can be caught as ValidationError."""
        with pytest.raises(ValidationError):
            raise InvalidFilePathError('Invalid path')

    def test_invalid_url_error_caught_by_validation_error(self) -> None:
        """Test that InvalidURLError can be caught as ValidationError."""
        with pytest.raises(ValidationError):
            raise InvalidURLError('Invalid URL')

    def test_invalid_google_drive_url_error_caught_by_validation_error(self) -> None:
        """Test that InvalidGoogleDriveURLError can be caught as ValidationError."""
        with pytest.raises(ValidationError):
            raise InvalidGoogleDriveURLError('Invalid Google Drive URL')


class TestRepositoryExceptions:
    """Test repository-related exception hierarchy."""

    def test_repository_error_inherits_from_bot_error(self) -> None:
        """Test that RepositoryError is a BotError."""
        assert issubclass(RepositoryError, BotError)

    def test_database_connection_error_inherits_from_repository_error(self) -> None:
        """Test that DatabaseConnectionError is a RepositoryError."""
        assert issubclass(DatabaseConnectionError, RepositoryError)

    def test_serialization_error_inherits_from_repository_error(self) -> None:
        """Test that SerializationError is a RepositoryError."""
        assert issubclass(SerializationError, RepositoryError)

    def test_database_connection_error_caught_by_repository_error(self) -> None:
        """Test that DatabaseConnectionError can be caught as RepositoryError."""
        with pytest.raises(RepositoryError):
            raise DatabaseConnectionError('Connection failed')

    def test_serialization_error_caught_by_repository_error(self) -> None:
        """Test that SerializationError can be caught as RepositoryError."""
        with pytest.raises(RepositoryError):
            raise SerializationError('Serialization failed')


class TestExceptionChaining:
    """Test that exception chaining works correctly."""

    def test_exception_can_be_raised_with_cause(self) -> None:
        """Test that exceptions support 'from' syntax for chaining."""
        original_error = ValueError('Original error')
        caught_exception = None

        try:
            try:
                raise original_error
            except ValueError as e:
                raise BotError('Wrapped error') from e
        except BotError as bot_error:
            caught_exception = bot_error

        assert caught_exception is not None
        assert isinstance(caught_exception, BotError)
        assert caught_exception.__cause__ is original_error

    def test_storage_error_preserves_original_exception(self) -> None:
        """Test that StorageError can wrap and preserve original exceptions."""
        original_error = ConnectionError('Network issue')
        caught_exception = None

        try:
            try:
                raise original_error
            except ConnectionError as e:
                raise DriveUploadError('Upload failed') from e
        except DriveUploadError as upload_error:
            caught_exception = upload_error

        assert caught_exception is not None
        assert isinstance(caught_exception, DriveUploadError)
        assert caught_exception.__cause__ is original_error


class TestExceptionMessages:
    """Test that exceptions can be instantiated with messages."""

    def test_all_exceptions_accept_message(self) -> None:
        """Test that all custom exceptions can be created with a message."""
        exceptions_to_test = [
            BotError,
            AuthenticationError,
            OAuthFlowMissingError,
            RefreshTokenMissingError,
            TokenExchangeError,
            StorageError,
            DriveUploadError,
            DriveDeleteError,
            DriveCloneError,
            DrivePermissionError,
            DriveFolderNotFoundError,
            DriveRateLimitError,
            DriveAPIError,
            DownloadError,
            UnsupportedURLError,
            NetworkError,
            DownloadTimeoutError,
            ValidationError,
            InvalidFilePathError,
            InvalidURLError,
            InvalidGoogleDriveURLError,
            RepositoryError,
            DatabaseConnectionError,
            SerializationError,
        ]

        for exception_class in exceptions_to_test:
            error = exception_class('Test message')
            assert str(error) == 'Test message'


class TestPolymorphicCatching:
    """Test that exceptions can be caught polymorphically."""

    def test_catch_all_bot_errors_with_base_class(self) -> None:
        """Test that any custom exception can be caught as BotError."""
        errors_to_test = [
            AuthenticationError('Auth error'),
            StorageError('Storage error'),
            DownloadError('Download error'),
            ValidationError('Validation error'),
            RepositoryError('Repository error'),
        ]

        for error in errors_to_test:
            with pytest.raises(BotError):
                raise error

    def test_specific_exceptions_not_caught_by_wrong_base(self) -> None:
        """Test that exceptions are not caught by unrelated base classes."""
        with pytest.raises(AuthenticationError):
            try:
                raise OAuthFlowMissingError('No OAuth flow')
            except StorageError:
                pytest.fail('Should not catch AuthenticationError as StorageError')
