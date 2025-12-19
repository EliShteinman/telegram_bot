"""
Unit tests for bot.core.progress module.

Tests for progress calculation utilities used in upload/download operations.
"""

from bot.core.progress import (
    calculate_percentage,
    calculate_speed_and_eta,
    create_progress_bar,
)


class TestCalculatePercentage:
    """Tests for calculate_percentage function."""

    def test_zero_total(self):
        """When total is 0, should return 0 to avoid division by zero."""
        assert calculate_percentage(50, 0) == 0

    def test_negative_total(self):
        """When total is negative, should return 0."""
        assert calculate_percentage(50, -100) == 0

    def test_zero_current(self):
        """When current is 0, should return 0%."""
        assert calculate_percentage(0, 100) == 0

    def test_fifty_percent(self):
        """When current is half of total, should return 50%."""
        assert calculate_percentage(50, 100) == 50

    def test_one_hundred_percent(self):
        """When current equals total, should return 100%."""
        assert calculate_percentage(100, 100) == 100

    def test_current_exceeds_total(self):
        """When current exceeds total, should clamp to 100%."""
        assert calculate_percentage(150, 100) == 100
        assert calculate_percentage(200, 100) == 100

    def test_large_values(self):
        """Should handle large byte values correctly."""
        # 5GB current, 10GB total = 50%
        assert calculate_percentage(5 * 1024 * 1024 * 1024, 10 * 1024 * 1024 * 1024) == 50

    def test_small_percentage(self):
        """Should round down small percentages."""
        assert calculate_percentage(1, 100) == 1
        assert calculate_percentage(5, 1000) == 0  # 0.5% rounds to 0

    def test_rounding(self):
        """Should round percentages to integers."""
        assert calculate_percentage(33, 100) == 33
        assert calculate_percentage(66, 100) == 66
        assert calculate_percentage(99, 100) == 99


class TestCreateProgressBar:
    """Tests for create_progress_bar function."""

    def test_zero_percent(self):
        """0% should show empty progress bar."""
        result = create_progress_bar(0)
        assert result == '░░░░░░░░░░'
        assert len(result) == 10

    def test_ten_percent(self):
        """10% should show one filled block."""
        result = create_progress_bar(10)
        assert result == '█░░░░░░░░░'
        assert len(result) == 10

    def test_fifty_percent(self):
        """50% should show half-filled progress bar."""
        result = create_progress_bar(50)
        assert result == '█████░░░░░'
        assert len(result) == 10

    def test_one_hundred_percent(self):
        """100% should show fully filled progress bar."""
        result = create_progress_bar(100)
        assert result == '██████████'
        assert len(result) == 10

    def test_negative_percentage(self):
        """Negative percentage should be treated as 0%."""
        result = create_progress_bar(-10)
        assert result == '░░░░░░░░░░'
        assert len(result) == 10

    def test_exceeds_one_hundred(self):
        """Percentage > 100 should be clamped to show full bar."""
        result = create_progress_bar(150)
        assert result == '██████████'
        assert len(result) == 10

    def test_rounding_behavior(self):
        """Progress bar should round down partial blocks."""
        # 5% = 0 blocks (rounds down)
        assert create_progress_bar(5) == '░░░░░░░░░░'
        # 15% = 1 block
        assert create_progress_bar(15) == '█░░░░░░░░░'
        # 25% = 2 blocks
        assert create_progress_bar(25) == '██░░░░░░░░'

    def test_boundary_values(self):
        """Test boundary values at 10% increments."""
        assert create_progress_bar(0) == '░░░░░░░░░░'
        assert create_progress_bar(20) == '██░░░░░░░░'
        assert create_progress_bar(30) == '███░░░░░░░'
        assert create_progress_bar(40) == '████░░░░░░'
        assert create_progress_bar(60) == '██████░░░░'
        assert create_progress_bar(70) == '███████░░░'
        assert create_progress_bar(80) == '████████░░'
        assert create_progress_bar(90) == '█████████░'


class TestCalculateSpeedAndEta:
    """Tests for calculate_speed_and_eta function."""

    def test_zero_elapsed_time(self):
        """When no time has elapsed, should return (0.0, 0.0)."""
        speed, eta = calculate_speed_and_eta(100, 1000, 10.0, 10.0)
        assert speed == 0.0
        assert eta == 0.0

    def test_negative_elapsed_time(self):
        """When elapsed time is negative, should return (0.0, 0.0)."""
        speed, eta = calculate_speed_and_eta(100, 1000, 20.0, 10.0)
        assert speed == 0.0
        assert eta == 0.0

    def test_normal_transfer(self):
        """Normal transfer should calculate speed and ETA correctly."""
        # 100 bytes transferred in 10 seconds = 10 bytes/sec
        # 900 bytes remaining / 10 bytes/sec = 90 seconds ETA
        speed, eta = calculate_speed_and_eta(100, 1000, 0.0, 10.0)
        assert speed == 10.0
        assert eta == 90.0

    def test_half_complete(self):
        """Transfer at 50% completion."""
        # 500 bytes in 5 seconds = 100 bytes/sec
        # 500 bytes remaining / 100 bytes/sec = 5 seconds ETA
        speed, eta = calculate_speed_and_eta(500, 1000, 0.0, 5.0)
        assert speed == 100.0
        assert eta == 5.0

    def test_nearly_complete(self):
        """Transfer near completion should show small ETA."""
        # 990 bytes in 10 seconds = 99 bytes/sec
        # 10 bytes remaining / 99 bytes/sec ≈ 0.1 seconds
        speed, eta = calculate_speed_and_eta(990, 1000, 0.0, 10.0)
        assert speed == 99.0
        assert abs(eta - 0.101) < 0.01  # Allow small floating point error

    def test_complete_transfer(self):
        """When transfer is complete, ETA should be 0."""
        # 1000 bytes in 10 seconds = 100 bytes/sec
        # 0 bytes remaining = 0 seconds ETA
        speed, eta = calculate_speed_and_eta(1000, 1000, 0.0, 10.0)
        assert speed == 100.0
        assert eta == 0.0

    def test_slow_transfer(self):
        """Slow transfer with large ETA."""
        # 10 bytes in 100 seconds = 0.1 bytes/sec
        # 990 bytes remaining / 0.1 bytes/sec = 9900 seconds ETA
        speed, eta = calculate_speed_and_eta(10, 1000, 0.0, 100.0)
        assert speed == 0.1
        assert eta == 9900.0

    def test_fast_transfer(self):
        """Fast transfer with small ETA."""
        # 1MB in 1 second = 1MB/sec
        # 1MB remaining / 1MB/sec = 1 second ETA
        one_mb = 1024 * 1024
        speed, eta = calculate_speed_and_eta(one_mb, 2 * one_mb, 0.0, 1.0)
        assert speed == one_mb
        assert eta == 1.0

    def test_current_exceeds_total(self):
        """When current exceeds total, ETA should be 0."""
        # Should handle gracefully (negative remaining = 0 ETA)
        speed, eta = calculate_speed_and_eta(1500, 1000, 0.0, 10.0)
        assert speed == 150.0
        assert eta == 0.0  # (1000 - 1500) / 150 = -3.33, but clamped

    def test_with_non_zero_start_time(self):
        """Should work with any start time reference."""
        # 200 bytes from time 100 to 110 (10 seconds) = 20 bytes/sec
        # 800 bytes remaining / 20 bytes/sec = 40 seconds ETA
        speed, eta = calculate_speed_and_eta(200, 1000, 100.0, 110.0)
        assert speed == 20.0
        assert eta == 40.0
