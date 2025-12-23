"""
Unit tests for YoutubeMetadataExtractor.

These tests verify metadata extraction, title parsing,
and display name formatting with 100% coverage.
"""

import pytest

from bot.services.downloaders.youtube.metadata_extractor import YoutubeMetadataExtractor


class TestYoutubeMetadataExtractor:
    """Test suite for YoutubeMetadataExtractor."""

    @pytest.fixture
    def extractor(self):
        """Create extractor instance."""
        return YoutubeMetadataExtractor()

    def test_extract_display_name_video(self, extractor):
        """Test display name extraction for video."""
        metadata = {'title': 'Test Video'}

        display_name = extractor.extract_display_name(metadata, audio_only=False)

        assert display_name.endswith('.mp4')
        assert 'Test Video' in display_name

    def test_extract_display_name_audio(self, extractor):
        """Test display name extraction for audio."""
        metadata = {'title': 'Test Audio'}

        display_name = extractor.extract_display_name(metadata, audio_only=True)

        assert display_name.endswith('.mp3')
        assert 'Test Audio' in display_name

    def test_extract_raw_title_simple(self, extractor):
        """Test title extraction from simple metadata."""
        metadata = {'title': 'Simple Title'}

        title = extractor._extract_raw_title(metadata)

        assert title == 'Simple Title'

    def test_extract_raw_title_empty_metadata(self, extractor):
        """Test title extraction with empty metadata."""
        title = extractor._extract_raw_title({})

        assert title == 'video'

    def test_extract_raw_title_none_metadata(self, extractor):
        """Test title extraction with None metadata."""
        title = extractor._extract_raw_title(None)

        assert title == 'video'

    def test_extract_raw_title_playlist(self, extractor):
        """Test title extraction from playlist metadata."""
        metadata = {'entries': [{'title': 'First Video'}], 'title': 'Playlist'}

        title = extractor._extract_raw_title(metadata)

        assert title == 'First Video'

    def test_extract_raw_title_playlist_empty_entries(self, extractor):
        """Test title extraction from playlist with empty entries."""
        metadata = {'entries': [], 'title': 'Empty Playlist'}

        title = extractor._extract_raw_title(metadata)

        assert title == 'Empty Playlist'

    def test_extract_raw_title_no_title_key(self, extractor):
        """Test title extraction when title key missing."""
        metadata = {'duration': 120}

        title = extractor._extract_raw_title(metadata)

        assert title == 'video'

    def test_is_playlist_metadata_true(self, extractor):
        """Test playlist metadata detection."""
        metadata = {'entries': [{'title': 'Video'}]}

        assert extractor._is_playlist_metadata(metadata) is True

    def test_is_playlist_metadata_false(self, extractor):
        """Test non-playlist metadata detection."""
        metadata = {'title': 'Video'}

        assert extractor._is_playlist_metadata(metadata) is False

    def test_is_playlist_metadata_empty_entries(self, extractor):
        """Test playlist metadata with empty entries list."""
        from typing import Any

        metadata: dict[str, Any] = {'entries': []}

        assert extractor._is_playlist_metadata(metadata) is False

    def test_get_playlist_title(self, extractor):
        """Test playlist title extraction."""
        metadata = {'entries': [{'title': 'First Video'}]}

        title = extractor._get_playlist_title(metadata)

        assert title == 'First Video'

    def test_get_playlist_title_no_title(self, extractor):
        """Test playlist title extraction when entry has no title."""
        metadata = {'entries': [{'duration': 120}]}

        title = extractor._get_playlist_title(metadata)

        assert title == 'video'

    def test_get_playlist_title_none_entry(self, extractor):
        """Test playlist title extraction with None entry."""
        metadata = {'entries': [None]}

        title = extractor._get_playlist_title(metadata)

        assert title == 'video'

    def test_format_display_name_video(self, extractor):
        """Test display name formatting for video."""
        display_name = extractor._format_display_name('Test Video', audio_only=False)

        assert display_name.endswith('.mp4')
        assert 'Test Video' in display_name

    def test_format_display_name_audio(self, extractor):
        """Test display name formatting for audio."""
        display_name = extractor._format_display_name('Test Audio', audio_only=True)

        assert display_name.endswith('.mp3')
        assert 'Test Audio' in display_name

    def test_format_display_name_special_characters(self, extractor):
        """Test display name formatting with special characters."""
        display_name = extractor._format_display_name('Test/Video\\:Name*', audio_only=False)

        assert display_name.endswith('.mp4')
        assert '/' not in display_name
        assert '\\' not in display_name
        assert ':' not in display_name

    def test_get_file_extension_video(self, extractor):
        """Test file extension for video."""
        extension = extractor._get_file_extension(audio_only=False)

        assert extension == '.mp4'

    def test_get_file_extension_audio(self, extractor):
        """Test file extension for audio."""
        extension = extractor._get_file_extension(audio_only=True)

        assert extension == '.mp3'
