"""
Configuration management using Pydantic Settings.

This module provides type-safe, validated configuration loading from environment variables.
All settings are validated at startup, preventing runtime configuration errors.
"""

import os
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    All configuration must be provided via environment variables or .env file.
    Settings are validated at instantiation - invalid config will raise ValidationError.
    """

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore',
    )

    # Telegram Bot Configuration
    BOT_TOKEN: str = Field(
        ...,
        description='Telegram Bot API token from @BotFather',
        min_length=1,
    )
    APP_ID: int = Field(
        ...,
        description='Telegram API ID from my.telegram.org',
        gt=0,
    )
    API_HASH: str = Field(
        ...,
        description='Telegram API Hash from my.telegram.org',
        min_length=1,
    )

    # Database Configuration
    DATABASE_URL: str = Field(
        ...,
        description='PostgreSQL connection string',
        min_length=1,
    )

    # Google Drive Configuration
    G_DRIVE_CLIENT_ID: str = Field(
        ...,
        description='Google OAuth Client ID',
        min_length=1,
    )
    G_DRIVE_CLIENT_SECRET: str = Field(
        ...,
        description='Google OAuth Client Secret',
        min_length=1,
    )

    # Authorization
    SUDO_USERS: str = Field(
        default='',
        description='Space-separated list of authorized Telegram user IDs',
    )

    # Application Settings
    LOG_LEVEL: str = Field(
        default='INFO',
        description='Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)',
    )
    LOG_FILE: Path = Field(
        default=Path('logs/bot.log'),
        description='Path to log file for persistent logging',
    )
    LOG_ROTATION: str = Field(
        default='10 MB',
        description='Maximum size of log file before rotation (e.g., "10 MB")',
    )
    DOWNLOAD_DIRECTORY: Path = Field(
        default=Path('./downloads/'),
        description='Directory for temporary file downloads',
    )
    SUPPORT_CHAT_LINK: str = Field(
        default='',
        description='Link to support chat shown in help messages',
    )

    # Environment flag
    ENV: bool = Field(
        default=False,
        description='Set to True when running in production/Docker',
    )

    @field_validator('LOG_LEVEL')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate that LOG_LEVEL is a valid logging level."""
        valid_levels = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(
                f'LOG_LEVEL must be one of {valid_levels}, got: {v}'
            )
        return v_upper

    @field_validator('LOG_FILE')
    @classmethod
    def validate_log_file(cls, v: str) -> Path:
        """Validate and convert LOG_FILE to Path.

        Note: Directory is not created during validation. It will be created
        when logging is initialized.
        """
        path = Path(v)
        return path

    @field_validator('DOWNLOAD_DIRECTORY')
    @classmethod
    def validate_download_directory(cls, v: str) -> Path:
        """Validate and convert DOWNLOAD_DIRECTORY to Path.

        Note: Directory is not created during validation. It will be created
        when first needed by the application.
        """
        path = Path(v)
        return path

    @field_validator('SUDO_USERS')
    @classmethod
    def validate_sudo_users(cls, v: str) -> list[int]:
        """Parse and validate SUDO_USERS as list of integers."""
        if not v or not v.strip():
            return []

        try:
            user_ids = [int(x.strip()) for x in v.split() if x.strip()]
            # Remove duplicates while preserving order
            seen = set()
            unique_ids = []
            for uid in user_ids:
                if uid not in seen:
                    seen.add(uid)
                    unique_ids.append(uid)
            return unique_ids
        except ValueError as e:
            raise ValueError(
                f'SUDO_USERS must be space-separated integers, got: {v}'
            ) from e


# Singleton instance - import this throughout the application
settings = Settings()  # type: ignore[call-arg]

# Configure third-party libraries that require environment variables
# This is done here to centralize all environment-related configuration
# Allow http://localhost/ for OAuth redirect (required for development/testing)
# The google-auth-oauthlib library blocks insecure HTTP by default
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
