"""
Tests for bot.core.formatting and bot.core.validators modules.
"""

from bot.core.formatting import humanbytes, time_formatter
from bot.core.validators import is_gdrive_link, safe_filename


class TestHumanbytes:
    """Tests for humanbytes function"""

    def test_zero_bytes(self):
        assert humanbytes(0) == '0 B'

    def test_negative_bytes(self):
        assert humanbytes(-100) == '0 B'

    def test_bytes(self):
        assert humanbytes(500) == '500.00 B'

    def test_kilobytes(self):
        assert humanbytes(1024) == '1.00 KB'
        assert humanbytes(2048) == '2.00 KB'
        assert humanbytes(1536) == '1.50 KB'

    def test_megabytes(self):
        assert humanbytes(1024 * 1024) == '1.00 MB'
        assert humanbytes(1024 * 1024 * 5) == '5.00 MB'

    def test_gigabytes(self):
        assert humanbytes(1024 * 1024 * 1024) == '1.00 GB'
        assert humanbytes(1024 * 1024 * 1024 * 2.5) == '2.50 GB'

    def test_terabytes(self):
        assert humanbytes(1024 * 1024 * 1024 * 1024) == '1.00 TB'

    def test_petabytes(self):
        assert humanbytes(1024**5) == '1.00 PB'

    def test_exabytes(self):
        assert humanbytes(1024**6) == '1.00 EB'

    def test_invalid_input_none(self):
        assert humanbytes(None) == '0 B'

    def test_invalid_input_string(self):
        assert humanbytes('invalid') == '0 B'

    def test_float_input(self):
        assert humanbytes(1536.5) == '1.50 KB'

    def test_string_number(self):
        # Should convert string to float
        result = humanbytes('1024')
        assert result == '1.00 KB'


class TestTimeFormatter:
    """Tests for time_formatter function"""

    def test_zero_seconds(self):
        assert time_formatter(0) == '00:00'

    def test_negative_seconds(self):
        assert time_formatter(-100) == '00:00'

    def test_seconds_only(self):
        assert time_formatter(30) == '00:00:30'
        assert time_formatter(59) == '00:00:59'

    def test_minutes_and_seconds(self):
        assert time_formatter(60) == '00:01:00'
        assert time_formatter(90) == '00:01:30'
        assert time_formatter(125) == '00:02:05'

    def test_hours_minutes_seconds(self):
        assert time_formatter(3600) == '01:00:00'
        assert time_formatter(3661) == '01:01:01'
        assert time_formatter(7384) == '02:03:04'

    def test_days_hours_minutes_seconds(self):
        assert time_formatter(86400) == '1d 00:00:00'
        assert time_formatter(90061) == '1d 01:01:01'
        assert time_formatter(172800) == '2d 00:00:00'

    def test_invalid_input_none(self):
        assert time_formatter(None) == '00:00'

    def test_invalid_input_string(self):
        assert time_formatter('invalid') == '00:00'

    def test_float_input(self):
        # Should convert to int
        assert time_formatter(90.7) == '00:01:30'

    def test_large_value(self):
        # 10 days
        assert time_formatter(864000) == '10d 00:00:00'


class TestIsGDriveLink:
    """Tests for is_gdrive_link function"""

    def test_valid_file_link(self):
        assert is_gdrive_link('https://drive.google.com/file/d/1ABC123/view')
        assert is_gdrive_link('http://drive.google.com/file/d/1ABC123')

    def test_valid_open_link(self):
        assert is_gdrive_link('https://drive.google.com/open?id=1ABC123')

    def test_valid_folder_link(self):
        assert is_gdrive_link('https://drive.google.com/drive/folders/1ABC123')
        assert is_gdrive_link('https://drive.google.com/drive/u/0/folders/1ABC123')

    def test_valid_docs_link(self):
        assert is_gdrive_link('https://docs.google.com/document/d/1ABC123/edit')
        assert is_gdrive_link('https://docs.google.com/spreadsheets/d/1ABC123')
        assert is_gdrive_link('https://docs.google.com/presentation/d/1ABC123')

    def test_valid_mobile_link(self):
        assert is_gdrive_link('https://drive.google.com/drive/mobile/folders/1ABC123')

    def test_invalid_link_youtube(self):
        assert not is_gdrive_link('https://www.youtube.com/watch?v=ABC123')

    def test_invalid_link_random_domain(self):
        assert not is_gdrive_link('https://example.com/file/1ABC123')

    def test_invalid_input_none(self):
        assert not is_gdrive_link(None)

    def test_invalid_input_empty_string(self):
        assert not is_gdrive_link('')

    def test_invalid_input_number(self):
        assert not is_gdrive_link(123)

    def test_invalid_input_list(self):
        assert not is_gdrive_link(['https://drive.google.com'])


class TestSafeFilename:
    """Tests for safe_filename function"""

    def test_clean_filename(self):
        assert safe_filename('normal_file.txt') == 'normal_file.txt'
        assert safe_filename('file-name.pdf') == 'file-name.pdf'

    def test_filename_with_spaces(self):
        assert safe_filename('my file.txt') == 'my file.txt'

    def test_filename_with_forbidden_chars(self):
        assert safe_filename('file<name>.txt') == 'file_name_.txt'
        assert safe_filename('file:name.txt') == 'file_name.txt'
        assert safe_filename('file/name.txt') == 'file_name.txt'
        assert safe_filename('file\\name.txt') == 'file_name.txt'
        assert safe_filename('file|name.txt') == 'file_name.txt'
        assert safe_filename('file?name.txt') == 'file_name.txt'
        assert safe_filename('file*name.txt') == 'file_name.txt'
        assert safe_filename('file"name.txt') == 'file_name.txt'

    def test_filename_with_multiple_forbidden_chars(self):
        assert safe_filename('<file>:name|test?.txt') == '_file__name_test_.txt'

    def test_empty_filename(self):
        assert safe_filename('') == 'unnamed_file'

    def test_whitespace_only_filename(self):
        assert safe_filename('   ') == 'unnamed_file'
        assert safe_filename('\t\n') == 'unnamed_file'

    def test_filename_with_unicode(self):
        # Unicode characters should be preserved
        assert safe_filename('קובץ-בעברית.txt') == 'קובץ-בעברית.txt'
        assert safe_filename('файл.txt') == 'файл.txt'

    def test_filename_with_control_chars(self):
        # Control characters should be removed
        assert safe_filename('file\x00name.txt') == 'file_name.txt'
        assert safe_filename('file\x1fname.txt') == 'file_name.txt'

    def test_long_filename(self):
        # Long filenames should be preserved (OS limits will handle truncation)
        long_name = 'a' * 300 + '.txt'
        assert safe_filename(long_name) == long_name
