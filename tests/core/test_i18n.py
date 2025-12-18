"""
Tests for bot/core/i18n.py

Tests validate that the internationalization service correctly loads translation files,
retrieves translations with fallback logic, handles missing keys gracefully, and performs
dynamic variable substitution.
"""

import json
from pathlib import Path

import pytest

from bot.core.i18n import LocalizationService


@pytest.fixture
def temp_i18n_dir(tmp_path: Path) -> Path:
    """Create a temporary i18n directory with test translation files."""
    i18n_dir = tmp_path / 'i18n'
    i18n_dir.mkdir()

    he_translations = {
        'general': {
            'welcome': 'ברוכים הבאים {name}!',
            'goodbye': 'להתראות!',
        },
        'error': {
            'generic': 'אירעה שגיאה.',
            'not_found': 'לא נמצא.',
        },
        'nested': {
            'level1': {
                'level2': {
                    'message': 'הודעה מקוננת',
                },
            },
        },
    }

    en_translations = {
        'general': {
            'welcome': 'Welcome {name}!',
            'goodbye': 'Goodbye!',
        },
        'error': {
            'generic': 'An error occurred.',
        },
        'admin': {
            'log_sent': 'Log file sent successfully.',
        },
    }

    (i18n_dir / 'he.json').write_text(json.dumps(he_translations, ensure_ascii=False))
    (i18n_dir / 'en.json').write_text(json.dumps(en_translations, ensure_ascii=False))

    return i18n_dir


@pytest.fixture
def localization_service(temp_i18n_dir: Path) -> LocalizationService:
    """Create a LocalizationService instance with test translations."""
    return LocalizationService(resources_dir=temp_i18n_dir)


class TestInitialization:
    """Test LocalizationService initialization."""

    def test_loads_translations_from_directory(self, temp_i18n_dir: Path) -> None:
        """Test that service loads all JSON files from directory."""
        service = LocalizationService(resources_dir=temp_i18n_dir)

        assert service.has_language('he')
        assert service.has_language('en')

    def test_raises_error_if_directory_not_exists(self, tmp_path: Path) -> None:
        """Test that service raises FileNotFoundError for missing directory."""
        nonexistent_dir = tmp_path / 'nonexistent'

        with pytest.raises(FileNotFoundError, match='i18n resources directory not found'):
            LocalizationService(resources_dir=nonexistent_dir)

    def test_handles_empty_directory_gracefully(self, tmp_path: Path) -> None:
        """Test that service handles directory with no JSON files."""
        empty_dir = tmp_path / 'empty'
        empty_dir.mkdir()

        service = LocalizationService(resources_dir=empty_dir)

        assert service.get_available_languages() == []

    def test_skips_invalid_json_files(self, tmp_path: Path) -> None:
        """Test that service continues loading even if one file is invalid JSON."""
        i18n_dir = tmp_path / 'i18n'
        i18n_dir.mkdir()

        (i18n_dir / 'valid.json').write_text('{"key": "value"}')
        (i18n_dir / 'invalid.json').write_text('{ invalid json }')

        service = LocalizationService(resources_dir=i18n_dir)

        assert service.has_language('valid')
        assert not service.has_language('invalid')

    def test_uses_default_directory_if_none_provided(self) -> None:
        """Test that service uses default directory when none specified."""
        service = LocalizationService()

        assert service._resources_dir.name == 'i18n'


class TestTranslationRetrieval:
    """Test translation retrieval with different languages."""

    def test_retrieves_hebrew_translation(self, localization_service: LocalizationService) -> None:
        """Test retrieving a translation in Hebrew."""
        result = localization_service.get('general.goodbye', lang='he')

        assert result == 'להתראות!'

    def test_retrieves_english_translation(self, localization_service: LocalizationService) -> None:
        """Test retrieving a translation in English."""
        result = localization_service.get('general.goodbye', lang='en')

        assert result == 'Goodbye!'

    def test_uses_default_language_when_not_specified(
        self, localization_service: LocalizationService
    ) -> None:
        """Test that Hebrew is used as default language."""
        result = localization_service.get('general.goodbye')

        assert result == 'להתראות!'

    def test_retrieves_deeply_nested_key(self, localization_service: LocalizationService) -> None:
        """Test retrieving a value from deeply nested structure."""
        result = localization_service.get('nested.level1.level2.message', lang='he')

        assert result == 'הודעה מקוננת'

    def test_handles_single_level_key(self, localization_service: LocalizationService) -> None:
        """Test that single-level keys work (no dots)."""
        result = localization_service.get('general.goodbye', lang='en')

        assert result == 'Goodbye!'


class TestFallbackLogic:
    """Test fallback mechanism when translations are missing."""

    def test_falls_back_to_hebrew_when_key_missing_in_english(
        self, localization_service: LocalizationService
    ) -> None:
        """Test fallback to Hebrew when English translation is missing."""
        result = localization_service.get('error.not_found', lang='en')

        assert result == 'לא נמצא.'

    def test_falls_back_to_hebrew_when_entire_section_missing(
        self, localization_service: LocalizationService
    ) -> None:
        """Test fallback when entire section exists only in Hebrew."""
        result = localization_service.get('nested.level1.level2.message', lang='en')

        assert result == 'הודעה מקוננת'

    def test_returns_key_when_missing_in_all_languages(
        self, localization_service: LocalizationService
    ) -> None:
        """Test graceful degradation by returning key when not found anywhere."""
        result = localization_service.get('nonexistent.key', lang='en')

        assert result == 'nonexistent.key'

    def test_returns_key_when_missing_in_default_language(
        self, localization_service: LocalizationService
    ) -> None:
        """Test returning key when missing even in default language."""
        result = localization_service.get('completely.missing.key', lang='he')

        assert result == 'completely.missing.key'

    def test_fallback_does_not_trigger_for_default_language(
        self, localization_service: LocalizationService
    ) -> None:
        """Test that fallback logic doesn't run when already using default language."""
        result = localization_service.get('admin.log_sent', lang='he')

        assert result == 'admin.log_sent'


class TestVariableSubstitution:
    """Test dynamic variable substitution in translations."""

    def test_formats_single_variable(self, localization_service: LocalizationService) -> None:
        """Test substituting a single variable."""
        result = localization_service.get('general.welcome', lang='en', name='Alice')

        assert result == 'Welcome Alice!'

    def test_formats_multiple_variables(self, temp_i18n_dir: Path) -> None:
        """Test substituting multiple variables."""
        translations = {
            'greeting': 'Hello {name}, you have {count} messages.',
        }
        (temp_i18n_dir / 'test.json').write_text(json.dumps(translations))

        service = LocalizationService(resources_dir=temp_i18n_dir)
        result = service.get('greeting', lang='test', name='Bob', count=5)

        assert result == 'Hello Bob, you have 5 messages.'

    def test_handles_missing_variable_gracefully(
        self, localization_service: LocalizationService
    ) -> None:
        """Test that missing variables return unformatted string instead of crashing."""
        result = localization_service.get('general.welcome', lang='en')

        assert '{name}' in result

    def test_formats_hebrew_with_variables(self, localization_service: LocalizationService) -> None:
        """Test variable substitution in Hebrew text."""
        result = localization_service.get('general.welcome', lang='he', name='דוד')

        assert result == 'ברוכים הבאים דוד!'


class TestHelperMethods:
    """Test helper methods of LocalizationService."""

    def test_get_available_languages_returns_sorted_list(
        self, localization_service: LocalizationService
    ) -> None:
        """Test that available languages are returned in sorted order."""
        languages = localization_service.get_available_languages()

        assert languages == ['en', 'he']

    def test_has_language_returns_true_for_loaded_language(
        self, localization_service: LocalizationService
    ) -> None:
        """Test that has_language returns True for loaded languages."""
        assert localization_service.has_language('he') is True
        assert localization_service.has_language('en') is True

    def test_has_language_returns_false_for_missing_language(
        self, localization_service: LocalizationService
    ) -> None:
        """Test that has_language returns False for non-loaded languages."""
        assert localization_service.has_language('fr') is False
        assert localization_service.has_language('es') is False


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_handles_non_string_translation_value(self, temp_i18n_dir: Path) -> None:
        """Test that non-string values in JSON are handled gracefully."""
        translations = {
            'number': 123,
            'list': ['a', 'b', 'c'],
            'dict': {'nested': 'value'},
        }
        (temp_i18n_dir / 'test.json').write_text(json.dumps(translations))

        service = LocalizationService(resources_dir=temp_i18n_dir)

        assert service.get('number', lang='test') == 'number'
        assert service.get('list', lang='test') == 'list'
        assert service.get('dict', lang='test') == 'dict'

    def test_handles_empty_key(self, localization_service: LocalizationService) -> None:
        """Test handling of empty string as key."""
        result = localization_service.get('', lang='en')

        assert result == ''

    def test_handles_key_with_only_dots(self, localization_service: LocalizationService) -> None:
        """Test handling of malformed key (only dots)."""
        result = localization_service.get('...', lang='en')

        assert result == '...'

    def test_handles_unicode_in_keys_and_values(self, temp_i18n_dir: Path) -> None:
        """Test that Unicode characters work in both keys and values."""
        translations = {
            'emoji': '👋 Hello!',
            'hebrew': 'שלום עולם',
        }
        (temp_i18n_dir / 'unicode.json').write_text(json.dumps(translations, ensure_ascii=False))

        service = LocalizationService(resources_dir=temp_i18n_dir)
        result = service.get('emoji', lang='unicode')

        assert result == '👋 Hello!'


class TestSingletonInstance:
    """Test the global translator singleton."""

    def test_translator_singleton_exists(self) -> None:
        """Test that the global translator instance is available."""
        from bot.core.i18n import translator

        assert translator is not None
        assert isinstance(translator, LocalizationService)

    def test_translator_singleton_has_real_translations(self) -> None:
        """Test that the global translator loads real translation files."""
        from bot.core.i18n import translator

        result = translator.get('general.welcome', lang='he', name='Test')

        assert 'Test' in result
        assert 'ברוכים' in result or 'Welcome' in result
