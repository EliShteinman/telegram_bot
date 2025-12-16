"""
Unit tests for bot.core.validators module.

Tests for validation and sanitization functions for inputs, filenames, and URLs.
"""

from bot.core.validators import is_gdrive_link, safe_filename


class TestIsGDriveLink:
    """Tests for is_gdrive_link function."""

    def test_valid_file_link(self):
        """Standard drive.google.com file links should be valid."""
        assert is_gdrive_link('https://drive.google.com/file/d/ABC123xyz') is True
        assert is_gdrive_link('http://drive.google.com/file/d/ABC123xyz') is True

    def test_valid_open_link(self):
        """drive.google.com open links should be valid."""
        assert is_gdrive_link('https://drive.google.com/open?id=ABC123xyz') is True

    def test_valid_folder_link(self):
        """drive.google.com folder links should be valid."""
        url = 'https://drive.google.com/drive/folders/ABC123xyz'
        assert is_gdrive_link(url) is True

    def test_valid_docs_link(self):
        """docs.google.com links should be valid."""
        assert is_gdrive_link('https://docs.google.com/document/d/ABC123xyz') is True
        assert is_gdrive_link('https://docs.google.com/spreadsheets/d/ABC123xyz') is True
        assert is_gdrive_link('https://docs.google.com/presentation/d/ABC123xyz') is True

    def test_valid_mobile_link(self):
        """Mobile drive links should be valid."""
        url = 'https://drive.google.com/drive/mobile/folders/ABC123xyz'
        assert is_gdrive_link(url) is True

    def test_invalid_link_youtube(self):
        """YouTube links should not be considered Google Drive links."""
        assert is_gdrive_link('https://youtube.com/watch?v=ABC123') is False

    def test_invalid_link_random_domain(self):
        """Random domains should not be valid."""
        assert is_gdrive_link('https://example.com/file/ABC123') is False
        assert is_gdrive_link('https://dropbox.com/s/ABC123') is False

    def test_invalid_input_none(self):
        """None input should return False."""
        assert is_gdrive_link(None) is False

    def test_invalid_input_empty_string(self):
        """Empty string should return False."""
        assert is_gdrive_link('') is False

    def test_invalid_input_number(self):
        """Numeric input should return False."""
        assert is_gdrive_link(12345) is False

    def test_invalid_input_list(self):
        """List input should return False."""
        assert is_gdrive_link(['https://drive.google.com']) is False


class TestSafeFilename:
    """Tests for safe_filename function."""

    def test_clean_filename(self):
        """Clean filenames should pass through unchanged."""
        assert safe_filename('document.txt') == 'document.txt'
        assert safe_filename('myfile.pdf') == 'myfile.pdf'

    def test_filename_with_spaces(self):
        """Filenames with spaces should be preserved."""
        assert safe_filename('my document.txt') == 'my document.txt'

    def test_filename_with_forbidden_chars(self):
        """Forbidden characters should be replaced with underscores."""
        assert safe_filename('file<name.txt') == 'file_name.txt'
        assert safe_filename('file>name.txt') == 'file_name.txt'
        assert safe_filename('file:name.txt') == 'file_name.txt'
        assert safe_filename('file"name.txt') == 'file_name.txt'

    def test_filename_with_multiple_forbidden_chars(self):
        """Multiple forbidden characters should all be replaced."""
        assert safe_filename('file<>:"/\\|?*.txt') == 'file_________.txt'

    def test_empty_filename(self):
        """Empty filename should return 'unnamed_file'."""
        assert safe_filename('') == 'unnamed_file'

    def test_whitespace_only_filename(self):
        """Whitespace-only filename should return 'unnamed_file'."""
        assert safe_filename('   ') == 'unnamed_file'
        assert safe_filename('\t\n') == 'unnamed_file'

    def test_filename_with_unicode(self):
        """Unicode characters should be preserved."""
        assert safe_filename('файл.txt') == 'файл.txt'
        assert safe_filename('文件.txt') == '文件.txt'

    def test_filename_with_control_chars(self):
        """Control characters should be removed."""
        result = safe_filename('file\x00name.txt')
        assert '\x00' not in result
        assert result == 'file_x00name.txt' or result == 'file_name.txt'

    def test_long_filename(self):
        """Long filenames should be preserved."""
        long_name = 'a' * 200 + '.txt'
        assert safe_filename(long_name) == long_name

    def test_only_underscores(self):
        """Filename with only underscores should return 'unnamed_file'."""
        assert safe_filename('___') == 'unnamed_file'
        assert safe_filename('_  _') == 'unnamed_file'
