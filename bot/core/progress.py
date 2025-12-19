"""
Progress calculation utilities.

This module provides shared utilities for calculating and formatting
download/upload progress metrics to avoid code duplication.
"""


def calculate_percentage(current: int, total: int) -> int:
    """
    Calculate progress percentage as an integer.

    Args:
        current: The current amount of work completed (for example, bytes transferred).
        total: The total amount of work to complete.

    Returns:
        The progress percentage, clamped to the range 0-100.

    Notes:
        * If ``total`` is less than or equal to 0, this function returns 0 to
          avoid division by zero.
        * The result is clamped to ensure it never exceeds 100, even if
          ``current`` is greater than ``total`` (which can occur in edge cases
          where estimates change during transfer).
    """
    if total <= 0:
        return 0
    return min(100, int(current * 100 / total))


def create_progress_bar(percentage: int) -> str:
    """
    Create a visual progress bar for a percentage value.

    Args:
        percentage: Progress value from 0 to 100 (inclusive).

    Returns:
        A 10-character string representing the progress bar, composed of
        filled blocks ('█') for completed segments and empty blocks ('░')
        for remaining segments. Each block represents 10% progress.

    Notes:
        * The percentage is clamped to the range 0-100 internally to ensure
          the progress bar is always exactly 10 characters.
        * If percentage is negative, it is treated as 0.
        * If percentage exceeds 100, it is treated as 100.
    """
    blocks = min(10, max(0, int(percentage / 10)))
    filled = '█' * blocks
    empty = '░' * (10 - blocks)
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

    Notes:
        * If elapsed time is zero or negative, returns (0.0, 0.0).
        * ETA is clamped to 0 if current exceeds total (transfer complete or
          estimate changed).
    """
    elapsed_time = now - start_time
    if elapsed_time <= 0:
        return (0.0, 0.0)

    speed = current / elapsed_time
    remaining = max(0, total - current)
    eta = remaining / speed if speed > 0 else 0
    return (speed, eta)
