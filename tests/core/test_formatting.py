"""
Unit tests for bot.core.formatting module.

Tests for utility functions that convert technical values (bytes, seconds)
into human-readable formats suitable for display.
"""

from bot.core.formatting import humanbytes, time_formatter


class TestHumanbytes:
    """Tests for humanbytes function."""

    def test_zero_bytes(self):
        """Zero bytes should return '0 B'."""
        assert humanbytes(0) == '0 B'

    def test_negative_bytes(self):
        """Negative values should return '0 B'."""
        assert humanbytes(-100) == '0 B'

    def test_bytes(self):
        """Values under 1024 should be formatted as bytes."""
        assert humanbytes(512) == '512.00 B'
        assert humanbytes(1023) == '1023.00 B'

    def test_kilobytes(self):
        """Values in KB range should be formatted correctly."""
        assert humanbytes(1024) == '1.00 KB'
        assert humanbytes(2048) == '2.00 KB'

    def test_megabytes(self):
        """Values in MB range should be formatted correctly."""
        assert humanbytes(1048576) == '1.00 MB'
        assert humanbytes(5242880) == '5.00 MB'

    def test_gigabytes(self):
        """Values in GB range should be formatted correctly."""
        assert humanbytes(1073741824) == '1.00 GB'
        assert humanbytes(10737418240) == '10.00 GB'

    def test_terabytes(self):
        """Values in TB range should be formatted correctly."""
        assert humanbytes(1099511627776) == '1.00 TB'

    def test_petabytes(self):
        """Values in PB range should be formatted correctly."""
        assert humanbytes(1125899906842624) == '1.00 PB'

    def test_exabytes(self):
        """Values in EB range should be formatted correctly."""
        assert humanbytes(1152921504606846976) == '1.00 EB'

    def test_invalid_input_none(self):
        """None input should return '0 B'."""
        assert humanbytes(None) == '0 B'

    def test_invalid_input_string(self):
        """String input should return '0 B'."""
        assert humanbytes('invalid') == '0 B'

    def test_float_input(self):
        """Float input should be converted correctly."""
        assert humanbytes(1536.5) == '1.50 KB'

    def test_string_number(self):
        """Numeric string should be converted."""
        assert humanbytes('2048') == '2.00 KB'


class TestTimeFormatter:
    """Tests for time_formatter function."""

    def test_zero_seconds(self):
        """Zero seconds should return '00:00'."""
        assert time_formatter(0) == '00:00'

    def test_negative_seconds(self):
        """Negative values should return '00:00'."""
        assert time_formatter(-100) == '00:00'

    def test_seconds_only(self):
        """Values under 60 should show as seconds."""
        assert time_formatter(30) == '00:00:30'
        assert time_formatter(59) == '00:00:59'

    def test_minutes_and_seconds(self):
        """Values in minutes range should be formatted correctly."""
        assert time_formatter(90) == '00:01:30'
        assert time_formatter(150) == '00:02:30'

    def test_hours_minutes_seconds(self):
        """Values in hours range should be formatted correctly."""
        assert time_formatter(3661) == '01:01:01'
        assert time_formatter(7200) == '02:00:00'

    def test_days_hours_minutes_seconds(self):
        """Values with days should include day prefix."""
        assert time_formatter(86400) == '1d 00:00:00'
        assert time_formatter(90061) == '1d 01:01:01'
        assert time_formatter(172800) == '2d 00:00:00'

    def test_invalid_input_none(self):
        """None input should return '00:00'."""
        assert time_formatter(None) == '00:00'

    def test_invalid_input_string(self):
        """String input should return '00:00'."""
        assert time_formatter('invalid') == '00:00'

    def test_float_input(self):
        """Float input should be truncated to int."""
        assert time_formatter(90.9) == '00:01:30'

    def test_large_value(self):
        """Very large values should be handled correctly."""
        result = time_formatter(604800)  # 7 days
        assert result == '7d 00:00:00'
