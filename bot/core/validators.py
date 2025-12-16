"""
Validation utilities for input sanitization and verification.

This module provides functions for validating and sanitizing user inputs,
file names, and URLs to ensure data integrity and security.
"""

import re


def is_gdrive_link(url: str) -> bool:
    """
    Check if a URL is a valid Google Drive link.

    Args:
        url: The URL to check

    Returns:
        True if the URL is a Google Drive link, False otherwise

    Examples:
        >>> is_gdrive_link('https://drive.google.com/file/d/ABC123')
        True
        >>> is_gdrive_link('https://youtube.com/watch?v=123')
        False
    """
    if not _is_valid_url_input(url):
        return False

    patterns = _get_gdrive_patterns()
    return _matches_any_pattern(url, patterns)


def _is_valid_url_input(url: str) -> bool:
    """Validate that URL input is a non-empty string."""
    return isinstance(url, str) and bool(url)


def _get_gdrive_patterns() -> list[str]:
    """Get regex patterns for Google Drive URLs."""
    return [
        r'https?://drive\.google\.com/(?:file/d/|open\?id=)([^/&?#]+)',
        r'https?://drive\.google\.com/(?:drive/)?(?:u/\d+/)?(?:mobile/)?(?:folders/|file/d/|id=)([^/&?#]+)',
        r'https?://docs\.google\.com/(?:document|presentation|spreadsheets|forms|drawings)/d/([^/&?#]+)',
    ]


def _matches_any_pattern(url: str, patterns: list[str]) -> bool:
    """Check if URL matches any of the given patterns."""
    for pattern in patterns:
        if re.match(pattern, url):
            return True
    return False


def safe_filename(filename: str) -> str:
    """
    Sanitize a filename by removing forbidden characters.

    Replaces forbidden characters with underscores and ensures
    the filename is not empty or consists only of whitespace.

    Args:
        filename: The original filename

    Returns:
        Sanitized filename safe for filesystem use

    Examples:
        >>> safe_filename('my<file>.txt')
        'my_file_.txt'
        >>> safe_filename('')
        'unnamed_file'
    """
    sanitized = _remove_forbidden_chars(filename)
    return _ensure_valid_filename(sanitized)


def _remove_forbidden_chars(filename: str) -> str:
    """Remove or replace forbidden filesystem characters."""
    forbidden_pattern = r'[<>:"/\\|?*\x00-\x1f]'
    return re.sub(forbidden_pattern, '_', filename)


def _ensure_valid_filename(filename: str) -> str:
    """Ensure filename is not empty or whitespace-only."""
    is_empty = not filename
    is_whitespace_only = filename.isspace() if filename else False
    is_only_underscores = filename.replace('_', '').strip() == '' if filename else False

    if is_empty or is_whitespace_only or is_only_underscores:
        return 'unnamed_file'

    return filename
