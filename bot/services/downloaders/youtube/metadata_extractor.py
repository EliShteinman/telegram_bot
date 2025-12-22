"""
YouTube Metadata Extractor - Extracts and formats video metadata.

This class handles extraction of video titles from yt-dlp metadata
and formats them into safe, user-friendly display names.
"""

from typing import Any

from bot.core.validators import safe_filename


class YoutubeMetadataExtractor:
    """
    Extracts and formats YouTube video metadata.

    Responsibility: Parse yt-dlp metadata dictionaries and produce
    sanitized display names with appropriate file extensions.

    Architecture:
        - Single Responsibility (metadata extraction only)
        - Stateless (no instance state)
        - Uncle Bob Compliance (all methods ≤10 lines)
    """

    def extract_display_name(self, metadata: dict[str, Any], audio_only: bool) -> str:
        """Extract display name from metadata with appropriate file extension."""
        raw_title = self._extract_raw_title(metadata)
        return self._format_display_name(raw_title, audio_only)

    def _extract_raw_title(self, metadata: dict[str, Any]) -> str:
        """Extract raw title from metadata."""
        if not metadata:
            return 'video'
        if self._is_playlist_metadata(metadata):
            return self._get_playlist_title(metadata)
        return str(metadata.get('title', 'video'))

    def _is_playlist_metadata(self, metadata: dict[str, Any]) -> bool:
        """Check if metadata represents a playlist."""
        return 'entries' in metadata and bool(metadata['entries'])

    def _get_playlist_title(self, metadata: dict[str, Any]) -> str:
        """Extract title from playlist metadata."""
        first_entry = metadata['entries'][0]
        title: str = str(first_entry.get('title', 'video')) if first_entry else 'video'
        return title

    def _format_display_name(self, raw_title: str, audio_only: bool) -> str:
        """Format raw title into display name with extension."""
        sanitized = safe_filename(raw_title)
        extension = self._get_file_extension(audio_only)
        return f'{sanitized}{extension}'

    def _get_file_extension(self, audio_only: bool) -> str:
        """Get file extension based on download type."""
        return '.mp3' if audio_only else '.mp4'
