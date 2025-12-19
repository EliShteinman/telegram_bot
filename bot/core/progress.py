"""
Progress calculation utilities.

This module provides shared utilities for calculating and formatting
download/upload progress metrics to avoid code duplication.
"""


def calculate_percentage(current: int, total: int) -> int:
    """Calculate progress percentage."""
    if total <= 0:
        return 0
    return int(current * 100 / total)


def create_progress_bar(percentage: int) -> str:
    """Create visual progress bar."""
    filled = '█' * int(percentage / 10)
    empty = '░' * (10 - int(percentage / 10))
    return filled + empty


def calculate_speed_and_eta(
    current: int, total: int, start_time: float, now: float
) -> tuple[float, float]:
    """
    Calculate upload/download speed and estimated time of arrival.
    
    Args:
        current: Current bytes transferred
        total: Total bytes to transfer
        start_time: Time when transfer started
        now: Current time
        
    Returns:
        Tuple of (speed in bytes/sec, eta in seconds)
    """
    elapsed_time = now - start_time
    if elapsed_time <= 0:
        return (0.0, 0.0)
    
    speed = current / elapsed_time
    eta = (total - current) / speed if speed > 0 else 0
    return (speed, eta)
