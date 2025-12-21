"""
Validation utilities for input sanitization and verification.

This module provides functions for validating and sanitizing user inputs,
file names, and URLs to ensure data integrity and security.
"""

import re
from typing import TypeGuard
from urllib import parse as urlparse


def is_gdrive_link(url: object) -> bool:
    """
    Check if a URL is a valid Google Drive link.

    Args:
        url: The URL to check (accepts any type, returns False for non-strings)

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


def _is_valid_url_input(url: object) -> TypeGuard[str]:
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
    return any(re.match(pattern, url) for pattern in patterns)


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


def extract_id_from_gdrive_url(url: str) -> str:
    """
    Extract file or folder ID from a Google Drive URL.

    Args:
        url: Google Drive URL to parse

    Returns:
        The extracted file/folder ID

    Raises:
        ValueError: If URL is empty or None
        IndexError: If no valid Google Drive ID found in URL

    Examples:
        >>> extract_id_from_gdrive_url('https://drive.google.com/file/d/ABC123/view')
        'ABC123'
        >>> extract_id_from_gdrive_url('https://drive.google.com/folders/XYZ789')
        'XYZ789'
    """
    _validate_url_not_empty(url)

    if _is_file_or_folder_url(url):
        return _extract_from_path_url(url)

    return _extract_from_query_param(url)


def _validate_url_not_empty(url: str) -> None:
    """Validate that URL is not empty."""
    if not url:
        raise ValueError('URL cannot be empty')


def _is_file_or_folder_url(url: str) -> bool:
    """Check if URL contains file or folder path segments."""
    return 'folders' in url or 'file' in url


def _extract_from_path_url(url: str) -> str:
    """Extract ID from path-based Google Drive URL."""
    pattern = r'https://drive\.google\.com/(drive)?/?u?/?\d?/?(mobile)?/?(file)?(folders)?/?d?/([-\w]+)[?+]?/?(w+)?'
    match = re.search(pattern, url)

    if match is None:
        raise IndexError('No Google Drive ID found in URL')

    return match.group(5)


def _extract_from_query_param(url: str) -> str:
    """Extract ID from query parameter in Google Drive URL."""
    try:
        parsed = urlparse.urlparse(url)
        query_params = urlparse.parse_qs(parsed.query)
        return query_params['id'][0]
    except (KeyError, IndexError) as err:
        raise IndexError('No Google Drive ID found in URL') from err
