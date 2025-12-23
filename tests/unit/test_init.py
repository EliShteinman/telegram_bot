"""
Tests for bot/__init__.py

Tests validate that the bot package correctly exports all settings and configuration
values, ensuring backward compatibility and proper initialization.

IMPORTANT: TestBotPackageBackwardCompatibility contains intentional import statements
that appear to violate "mixed import style" linting rules. These imports are NOT
refactorable to getattr() calls - they explicitly test that Python import statements
work correctly for backward compatibility. The local imports within test methods are
necessary to validate that users can import symbols directly from the bot package.

DO NOT change 'from bot import X' to getattr(bot, 'X') in these tests.
"""

from pathlib import Path

import bot
from bot.core.config import settings


class TestBotPackageExports:
    """Test that bot package exports all required symbols."""

    def test_settings_exported(self) -> None:
        """Test that settings object is exported."""
        assert hasattr(bot, 'settings')
        assert bot.settings is settings

    def test_logger_exported(self) -> None:
        """Test that LOGGER is exported."""
        assert hasattr(bot, 'LOGGER')
        from bot.core.logger import LOGGER

        assert bot.LOGGER is LOGGER

    def test_bot_token_exported(self) -> None:
        """Test that BOT_TOKEN is exported."""
        assert hasattr(bot, 'BOT_TOKEN')
        assert bot.BOT_TOKEN == settings.BOT_TOKEN

    def test_app_id_exported(self) -> None:
        """Test that APP_ID is exported."""
        assert hasattr(bot, 'APP_ID')
        assert bot.APP_ID == settings.APP_ID

    def test_api_hash_exported(self) -> None:
        """Test that API_HASH is exported."""
        assert hasattr(bot, 'API_HASH')
        assert bot.API_HASH == settings.API_HASH

    def test_database_url_exported(self) -> None:
        """Test that DATABASE_URL is exported."""
        assert hasattr(bot, 'DATABASE_URL')
        assert bot.DATABASE_URL == settings.DATABASE_URL

    def test_sudo_users_exported(self) -> None:
        """Test that SUDO_USERS is exported."""
        assert hasattr(bot, 'SUDO_USERS')
        assert bot.SUDO_USERS == settings.SUDO_USERS

    def test_support_chat_link_exported(self) -> None:
        """Test that SUPPORT_CHAT_LINK is exported."""
        assert hasattr(bot, 'SUPPORT_CHAT_LINK')
        assert bot.SUPPORT_CHAT_LINK == settings.SUPPORT_CHAT_LINK

    def test_download_directory_exported(self) -> None:
        """Test that DOWNLOAD_DIRECTORY is exported."""
        assert hasattr(bot, 'DOWNLOAD_DIRECTORY')
        assert bot.DOWNLOAD_DIRECTORY == settings.DOWNLOAD_DIRECTORY

    def test_g_drive_client_id_exported(self) -> None:
        """Test that G_DRIVE_CLIENT_ID is exported."""
        assert hasattr(bot, 'G_DRIVE_CLIENT_ID')
        assert bot.G_DRIVE_CLIENT_ID == settings.G_DRIVE_CLIENT_ID

    def test_g_drive_client_secret_exported(self) -> None:
        """Test that G_DRIVE_CLIENT_SECRET is exported."""
        assert hasattr(bot, 'G_DRIVE_CLIENT_SECRET')
        assert bot.G_DRIVE_CLIENT_SECRET == settings.G_DRIVE_CLIENT_SECRET

    def test_env_exported(self) -> None:
        """Test that ENV flag is exported."""
        assert hasattr(bot, 'ENV')
        assert bot.ENV == settings.ENV


class TestBotPackageExportTypes:
    """Test that exported values have correct types."""

    def test_bot_token_is_string(self) -> None:
        """Test that BOT_TOKEN is a string."""
        assert isinstance(bot.BOT_TOKEN, str)

    def test_app_id_is_int(self) -> None:
        """Test that APP_ID is an integer."""
        assert isinstance(bot.APP_ID, int)

    def test_api_hash_is_string(self) -> None:
        """Test that API_HASH is a string."""
        assert isinstance(bot.API_HASH, str)

    def test_database_url_is_string(self) -> None:
        """Test that DATABASE_URL is a string."""
        assert isinstance(bot.DATABASE_URL, str)

    def test_sudo_users_is_list(self) -> None:
        """Test that SUDO_USERS is a list."""
        assert isinstance(bot.SUDO_USERS, list)

    def test_sudo_users_contains_ints(self) -> None:
        """Test that SUDO_USERS list contains integers."""
        for user_id in bot.SUDO_USERS:
            assert isinstance(user_id, int)

    def test_support_chat_link_is_string(self) -> None:
        """Test that SUPPORT_CHAT_LINK is a string."""
        assert isinstance(bot.SUPPORT_CHAT_LINK, str)

    def test_download_directory_is_path(self) -> None:
        """Test that DOWNLOAD_DIRECTORY is a Path object."""
        assert isinstance(bot.DOWNLOAD_DIRECTORY, Path)

    def test_g_drive_client_id_is_string(self) -> None:
        """Test that G_DRIVE_CLIENT_ID is a string."""
        assert isinstance(bot.G_DRIVE_CLIENT_ID, str)

    def test_g_drive_client_secret_is_string(self) -> None:
        """Test that G_DRIVE_CLIENT_SECRET is a string."""
        assert isinstance(bot.G_DRIVE_CLIENT_SECRET, str)

    def test_env_is_bool(self) -> None:
        """Test that ENV is a boolean."""
        assert isinstance(bot.ENV, bool)


class TestBotPackageExportValues:
    """Test that exported values match settings values."""

    def test_bot_token_matches_settings(self) -> None:
        """Test that exported BOT_TOKEN matches settings."""
        assert bot.BOT_TOKEN == settings.BOT_TOKEN

    def test_app_id_matches_settings(self) -> None:
        """Test that exported APP_ID matches settings."""
        assert bot.APP_ID == settings.APP_ID

    def test_api_hash_matches_settings(self) -> None:
        """Test that exported API_HASH matches settings."""
        assert bot.API_HASH == settings.API_HASH

    def test_database_url_matches_settings(self) -> None:
        """Test that exported DATABASE_URL matches settings."""
        assert bot.DATABASE_URL == settings.DATABASE_URL

    def test_sudo_users_matches_settings(self) -> None:
        """Test that exported SUDO_USERS matches settings."""
        assert bot.SUDO_USERS == settings.SUDO_USERS

    def test_support_chat_link_matches_settings(self) -> None:
        """Test that exported SUPPORT_CHAT_LINK matches settings."""
        assert bot.SUPPORT_CHAT_LINK == settings.SUPPORT_CHAT_LINK

    def test_download_directory_matches_settings(self) -> None:
        """Test that exported DOWNLOAD_DIRECTORY matches settings."""
        assert bot.DOWNLOAD_DIRECTORY == settings.DOWNLOAD_DIRECTORY

    def test_g_drive_client_id_matches_settings(self) -> None:
        """Test that exported G_DRIVE_CLIENT_ID matches settings."""
        assert bot.G_DRIVE_CLIENT_ID == settings.G_DRIVE_CLIENT_ID

    def test_g_drive_client_secret_matches_settings(self) -> None:
        """Test that exported G_DRIVE_CLIENT_SECRET matches settings."""
        assert bot.G_DRIVE_CLIENT_SECRET == settings.G_DRIVE_CLIENT_SECRET

    def test_env_matches_settings(self) -> None:
        """Test that exported ENV matches settings."""
        assert bot.ENV == settings.ENV


class TestBotPackageAllExport:
    """Test that __all__ is correctly defined."""

    def test_all_is_defined(self) -> None:
        """Test that __all__ is defined in bot package."""
        assert hasattr(bot, '__all__')

    def test_all_is_list(self) -> None:
        """Test that __all__ is a list."""
        assert isinstance(bot.__all__, list)

    def test_all_contains_expected_exports(self) -> None:
        """Test that __all__ contains all expected exports."""
        expected_exports = [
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

        for export in expected_exports:
            assert export in bot.__all__

    def test_all_exports_are_strings(self) -> None:
        """Test that all items in __all__ are strings."""
        for export in bot.__all__:
            assert isinstance(export, str)

    def test_all_exported_names_are_accessible(self) -> None:
        """Test that all names in __all__ are actually accessible."""
        for name in bot.__all__:
            assert hasattr(bot, name)


class TestBotPackageBackwardCompatibility:
    """Test backward compatibility of bot package exports."""

    def test_can_import_bot_token_directly(self) -> None:
        """Test that BOT_TOKEN can be imported directly from bot."""
        # Keep this import - tests backward compatibility of public API.
        # Do not refactor to getattr(). This validates the import statement works.
        from bot import BOT_TOKEN  # noqa: F401

        assert BOT_TOKEN is not None
        assert BOT_TOKEN is bot.BOT_TOKEN

    def test_can_import_logger_directly(self) -> None:
        """Test that LOGGER can be imported directly from bot."""
        # Keep this import - tests backward compatibility of public API.
        # Do not refactor to getattr(). This validates the import statement works.
        from bot import LOGGER  # noqa: F401

        assert LOGGER is not None
        assert LOGGER is bot.LOGGER

    def test_can_import_settings_directly(self) -> None:
        """Test that settings can be imported directly from bot."""
        # Keep this import - tests backward compatibility of public API.
        # Do not refactor to getattr(). This validates the import statement works.
        from bot import settings as imported_settings  # noqa: F401

        assert imported_settings is not None
        assert imported_settings is bot.settings

    def test_can_import_app_id_directly(self) -> None:
        """Test that APP_ID can be imported directly from bot."""
        # Keep this import - tests backward compatibility of public API.
        # Do not refactor to getattr(). This validates the import statement works.
        from bot import APP_ID  # noqa: F401

        assert APP_ID is not None
        assert APP_ID is bot.APP_ID

    def test_can_import_all_values_together(self) -> None:
        """Test that all values can be imported together."""
        # Keep these imports - tests backward compatibility of public API.
        # Do not refactor to getattr(). This validates that multiple imports work together.
        from bot import (  # noqa: F401, I001
            API_HASH,
            APP_ID,
            BOT_TOKEN,
            DATABASE_URL,
            DOWNLOAD_DIRECTORY,
            ENV,
            G_DRIVE_CLIENT_ID,
            G_DRIVE_CLIENT_SECRET,
            LOGGER,
            SUDO_USERS,
            SUPPORT_CHAT_LINK,
            settings as imported_settings,
        )

        assert BOT_TOKEN is bot.BOT_TOKEN
        assert APP_ID is bot.APP_ID
        assert API_HASH is bot.API_HASH
        assert DATABASE_URL is bot.DATABASE_URL
        assert SUDO_USERS is bot.SUDO_USERS
        assert SUPPORT_CHAT_LINK is bot.SUPPORT_CHAT_LINK
        assert DOWNLOAD_DIRECTORY is bot.DOWNLOAD_DIRECTORY
        assert G_DRIVE_CLIENT_ID is bot.G_DRIVE_CLIENT_ID
        assert G_DRIVE_CLIENT_SECRET is bot.G_DRIVE_CLIENT_SECRET
        assert ENV is bot.ENV
        assert LOGGER is bot.LOGGER
        assert imported_settings is bot.settings


class TestBotPackageNoLogic:
    """Test that bot/__init__.py contains no business logic."""

    def test_no_functions_defined(self) -> None:
        """Test that no functions are defined in bot package root."""
        import inspect

        members = inspect.getmembers(bot)
        functions = [
            name for name, obj in members if inspect.isfunction(obj) and not name.startswith('_')
        ]

        assert len(functions) == 0

    def test_no_classes_defined(self) -> None:
        """Test that no classes are defined in bot package root."""
        import inspect

        members = inspect.getmembers(bot)
        classes = [
            name
            for name, obj in members
            if inspect.isclass(obj) and obj.__module__ == 'bot' and not name.startswith('_')
        ]

        assert len(classes) == 0


class TestBotPackageConsistency:
    """Test that bot package exports are consistent with settings."""

    def test_exports_are_immutable_references(self) -> None:
        """Test that exported values reference the same objects as settings."""
        assert bot.BOT_TOKEN is settings.BOT_TOKEN
        assert bot.APP_ID is settings.APP_ID
        assert bot.API_HASH is settings.API_HASH
        assert bot.DATABASE_URL is settings.DATABASE_URL
        # SUDO_USERS is a computed field that returns a new list on each access
        assert bot.SUDO_USERS == settings.SUDO_USERS
        assert bot.SUPPORT_CHAT_LINK is settings.SUPPORT_CHAT_LINK
        assert bot.DOWNLOAD_DIRECTORY is settings.DOWNLOAD_DIRECTORY
        assert bot.G_DRIVE_CLIENT_ID is settings.G_DRIVE_CLIENT_ID
        assert bot.G_DRIVE_CLIENT_SECRET is settings.G_DRIVE_CLIENT_SECRET
        assert bot.ENV is settings.ENV
