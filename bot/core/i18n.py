"""
Internationalization (i18n) service for multi-language support.

This module provides a centralized localization service that loads translation resources
and provides thread-safe access to localized strings throughout the application.

Architecture:
- Loads all JSON translation files at startup and caches them in memory
- Provides fallback mechanism (requested lang -> default lang -> key itself)
- Supports dynamic variable substitution using str.format()
- Singleton pattern for global access (infrastructure exemption per CLAUDE.md Rule 8)
"""

import json
import logging
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)


class LocalizationService:
    """
    Service for managing multi-language translations.

    This service loads translation files from the resources directory and provides
    a unified interface for retrieving localized strings with fallback support.

    Features:
    - Nested key access using dot notation (e.g., "error.generic")
    - Fallback to default language if translation missing
    - Graceful degradation (returns key if translation not found)
    - Dynamic variable substitution
    - Thread-safe read-only access after initialization
    """

    def __init__(self, resources_dir: Path | None = None) -> None:
        """
        Initialize the localization service.

        Args:
            resources_dir: Path to the i18n resources directory.
                          If None, uses default location: bot/resources/i18n/
        """
        if resources_dir is None:
            bot_root = Path(__file__).parent.parent
            resources_dir = bot_root / 'resources' / 'i18n'

        self._resources_dir = resources_dir
        self._default_language = 'he'
        self._translations: dict[str, dict[str, Any]] = {}

        self._load_translations()

    def _load_translations(self) -> None:
        """
        Load all JSON translation files from the resources directory.

        Loads each .json file and stores it in memory indexed by language code.
        Logs warnings for invalid files but continues loading others.

        Raises:
            FileNotFoundError: If resources directory doesn't exist
        """
        if not self._resources_dir.exists():
            raise FileNotFoundError(
                f'i18n resources directory not found: {self._resources_dir}'
            )

        json_files = list(self._resources_dir.glob('*.json'))

        if not json_files:
            LOGGER.warning(f'No translation files found in {self._resources_dir}')
            return

        for file_path in json_files:
            language_code = file_path.stem

            try:
                with file_path.open('r', encoding='utf-8') as f:
                    translations = json.load(f)

                self._translations[language_code] = translations
                LOGGER.debug(f'Loaded {language_code} translations from {file_path.name}')

            except json.JSONDecodeError as e:
                LOGGER.error(
                    f'Invalid JSON in {file_path.name}: {e}', exc_info=True
                )
            except Exception as e:
                LOGGER.error(
                    f'Failed to load {file_path.name}: {e}', exc_info=True
                )

        loaded_languages = ', '.join(self._translations.keys())
        LOGGER.info(f'Localization service initialized with languages: {loaded_languages}')

    def _get_nested_value(
        self, translations: dict[str, Any], key: str
    ) -> str | None:
        """
        Retrieve a value from nested dictionary using dot notation.

        Args:
            translations: The translation dictionary to search
            key: Dot-separated key path (e.g., "error.generic")

        Returns:
            The translation string if found, None otherwise
        """
        keys = key.split('.')
        current: Any = translations

        for k in keys:
            if not isinstance(current, dict):
                return None

            current = current.get(k)

            if current is None:
                return None

        return current if isinstance(current, str) else None

    def get(self, key: str, lang: str = 'he', **kwargs: Any) -> str:
        """
        Retrieve a localized string with fallback support.

        Fallback chain:
        1. Try requested language
        2. Try default language (Hebrew)
        3. Return the key itself (graceful degradation)

        Args:
            key: Translation key in dot notation (e.g., "general.welcome")
            lang: Language code (default: "he")
            **kwargs: Variables for string formatting (e.g., name="Alice")

        Returns:
            Localized and formatted string

        Examples:
            >>> translator.get("general.welcome", lang="en", name="Alice")
            "Welcome Alice!"

            >>> translator.get("error.generic", lang="he")
            "אירעה שגיאה. אנא נסה שוב מאוחר יותר."

            >>> translator.get("nonexistent.key", lang="en")
            "nonexistent.key"
        """
        translation = None

        if lang in self._translations:
            translation = self._get_nested_value(self._translations[lang], key)

        if (
            translation is None
            and lang != self._default_language
            and self._default_language in self._translations
        ):
            translation = self._get_nested_value(
                self._translations[self._default_language], key
            )

        if translation is None:
            LOGGER.warning(
                f'Translation not found: key={key}, lang={lang}. '
                f'Falling back to key.'
            )
            return key

        try:
            return translation.format(**kwargs)
        except KeyError as e:
            LOGGER.warning(
                f'Missing variable in translation: key={key}, lang={lang}, '
                f'missing={e}. Returning unformatted string.'
            )
            return translation
        except Exception as e:
            LOGGER.error(
                f'Error formatting translation: key={key}, lang={lang}, error={e}',
                exc_info=True,
            )
            return translation

    def get_available_languages(self) -> list[str]:
        """
        Get list of available language codes.

        Returns:
            Sorted list of language codes (e.g., ["en", "he"])
        """
        return sorted(self._translations.keys())

    def has_language(self, lang: str) -> bool:
        """
        Check if a language is available.

        Args:
            lang: Language code to check

        Returns:
            True if language is loaded, False otherwise
        """
        return lang in self._translations


translator = LocalizationService()

__all__ = ['LocalizationService', 'translator']
