"""
Bot initialization and configuration.

This module initializes the bot by loading settings from Pydantic configuration
and setting up logging. All configuration is now centralized in bot.core.config.
"""

from bot.core.config import settings
from bot.core.logger import LOGGER

# Export commonly used settings for backward compatibility
# Modules can import these directly from 'bot' package
BOT_TOKEN = settings.BOT_TOKEN
APP_ID = settings.APP_ID
API_HASH = settings.API_HASH
DATABASE_URL = settings.DATABASE_URL
SUDO_USERS: list[int] = settings.SUDO_USERS  # Keep as list for compatibility
SUPPORT_CHAT_LINK = settings.SUPPORT_CHAT_LINK
DOWNLOAD_DIRECTORY = settings.DOWNLOAD_DIRECTORY
G_DRIVE_CLIENT_ID = settings.G_DRIVE_CLIENT_ID
G_DRIVE_CLIENT_SECRET = settings.G_DRIVE_CLIENT_SECRET

# ENV flag
ENV = settings.ENV

__all__ = [
    'settings',
    'LOGGER',
    'BOT_TOKEN',
    'APP_ID',
    'API_HASH',
    'DATABASE_URL',
    'SUDO_USERS',
    'SUPPORT_CHAT_LINK',
    'DOWNLOAD_DIRECTORY',
    'G_DRIVE_CLIENT_ID',
    'G_DRIVE_CLIENT_SECRET',
    'ENV',
]
