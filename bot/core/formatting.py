"""
Formatting utilities for human-readable output.

This module provides functions for converting technical values (bytes, seconds)
into human-readable formats suitable for display in Telegram messages.
"""

import math
from typing import SupportsFloat, SupportsIndex, SupportsInt


def humanbytes(size: object) -> str:
    """
    Convert bytes to human-readable format (KB, MB, GB, etc.).

    Args:
        size: Size in bytes (accepts any type, returns '0 B' for invalid values)

    Returns:
        Formatted string with size and appropriate unit

    Examples:
        >>> humanbytes(1024)
        '1.00 KB'
        >>> humanbytes(1048576)
        '1.00 MB'
        >>> humanbytes(0)
        '0 B'
    """
    parsed_size = _parse_size(size)
    if parsed_size is None:
        return '0 B'

    if parsed_size <= 0:
        return '0 B'

    unit_index = _calculate_unit_index(parsed_size)
    size_value = _calculate_size_value(parsed_size, unit_index)

    units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB']
    return f'{size_value:.2f} {units[unit_index]}'


def _parse_size(size: object) -> float | None:
    """Parse size to float, return None if invalid."""
    if not isinstance(size, (str, int, float, SupportsFloat, SupportsIndex)):
        return None
    try:
        return float(size)
    except (ValueError, TypeError):
        return None


def _calculate_unit_index(size: float) -> int:
    """Calculate the appropriate unit index based on size."""
    if size <= 0:
        return 0
    max_unit_index = 6  # EB is the highest unit
    return min(int(math.log(size, 1024)), max_unit_index)


def _calculate_size_value(size: float, unit_index: int) -> float:
    """Calculate the size value in the appropriate unit."""
    return float(size / (1024**unit_index))


def time_formatter(seconds: object) -> str:
    """
    Convert seconds to human-readable time format (HH:MM:SS or Dd HH:MM:SS).

    Args:
        seconds: Number of seconds (accepts any type, returns '00:00' for invalid values)

    Returns:
        Formatted time string

    Examples:
        >>> time_formatter(90)
        '00:01:30'
        >>> time_formatter(3661)
        '01:01:01'
        >>> time_formatter(86400)
        '1d 00:00:00'
    """
    parsed_seconds = _parse_seconds(seconds)
    if parsed_seconds is None or parsed_seconds <= 0:
        return '00:00'

    time_components = _calculate_time_components(parsed_seconds)
    return _format_time_components(time_components)


def _parse_seconds(seconds: object) -> int | None:
    """Parse seconds to int, return None if invalid."""
    if not isinstance(seconds, (str, int, float, SupportsInt, SupportsIndex)):
        return None
    try:
        return int(seconds)
    except (ValueError, TypeError):
        return None


def _calculate_time_components(seconds: int) -> dict[str, int]:
    """Break down seconds into days, hours, minutes, seconds."""
    minutes, secs = divmod(seconds, 60)
    hours, mins = divmod(minutes, 60)
    days, hrs = divmod(hours, 24)

    return {'days': days, 'hours': hrs, 'minutes': mins, 'seconds': secs}


def _format_time_components(components: dict[str, int]) -> str:
    """Format time components into display string."""
    if components['days'] > 0:
        return (
            f'{components["days"]}d '
            f'{components["hours"]:02}:'
            f'{components["minutes"]:02}:'
            f'{components["seconds"]:02}'
        )
    return f'{components["hours"]:02}:{components["minutes"]:02}:{components["seconds"]:02}'
