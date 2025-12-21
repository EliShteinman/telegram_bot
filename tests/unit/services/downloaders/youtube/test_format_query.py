"""
Unit tests for YoutubeFormatQuery.

These tests verify format retrieval, metadata enrichment,
and error handling with 100% coverage.
"""

from unittest.mock import Mock, patch

import pytest

from bot.services.downloaders.youtube.format_query import YoutubeFormatQuery
from bot.services.downloaders.youtube.options_builder import YoutubeOptionsBuilder


class TestYoutubeFormatQuery:
    """Test suite for YoutubeFormatQuery."""

    @pytest.fixture
    def options_builder(self):
        """Create options builder."""
        return YoutubeOptionsBuilder(download_dir='/tmp', retries=3)

    @pytest.fixture
    def query(self, options_builder):
        """Create format query instance."""
        return YoutubeFormatQuery(options_builder=options_builder)

    @pytest.fixture
    def mock_logger(self):
        """Create mock logger."""
        return Mock()

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.format_query.yt_dlp.YoutubeDL')
    async def test_get_formats_success(self, mock_ytdl_class, query):
        """Test successful format retrieval."""
        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = {
            'formats': [{'format_id': '18', 'ext': 'mp4'}],
            'title': 'Test Video',
            'duration': 120,
        }
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        formats = await query.get_formats('https://youtube.com/watch?v=test')

        assert len(formats) == 1
        assert formats[0]['title'] == 'Test Video'
        assert formats[0]['duration'] == 120

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.format_query.yt_dlp.YoutubeDL')
    async def test_get_formats_exception(self, mock_ytdl_class, query, mock_logger):
        """Test format retrieval handles exceptions."""
        query._logger = mock_logger
        mock_ytdl_class.side_effect = Exception('YT-DLP error')

        formats = await query.get_formats('https://youtube.com/watch?v=test')

        assert formats == []
        mock_logger.error.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.services.downloaders.youtube.format_query.yt_dlp.YoutubeDL')
    async def test_get_formats_none_info_dict(self, mock_ytdl_class, query):
        """Test format retrieval with None info dict."""
        mock_ytdl = Mock()
        mock_ytdl.extract_info.return_value = None
        mock_ytdl.__enter__ = Mock(return_value=mock_ytdl)
        mock_ytdl.__exit__ = Mock(return_value=False)
        mock_ytdl_class.return_value = mock_ytdl

        formats = await query.get_formats('https://youtube.com/watch?v=test')

        assert formats == []

    def test_process_format_info_with_data(self, query):
        """Test format info processing with valid data."""
        info_dict = {
            'formats': [{'format_id': '18'}],
            'title': 'Test',
            'duration': 120,
        }

        formats = query._process_format_info(info_dict)

        assert len(formats) == 1
        assert formats[0]['title'] == 'Test'

    def test_process_format_info_none(self, query):
        """Test format info processing with None."""
        formats = query._process_format_info(None)

        assert formats == []

    def test_process_format_info_empty_formats(self, query):
        """Test format info processing with empty formats list."""
        info_dict = {'formats': [], 'title': 'Test'}

        formats = query._process_format_info(info_dict)

        assert formats == []

    def test_enrich_formats_with_metadata(self, query):
        """Test format enrichment."""
        from typing import Any

        formats: list[dict[str, Any]] = [{'format_id': '18'}]
        info_dict = {'title': 'Test', 'duration': 120, 'thumbnail': 'https://...'}

        query._enrich_formats_with_metadata(formats, info_dict)

        assert formats[0]['title'] == 'Test'
        assert formats[0]['duration'] == 120
        assert formats[0]['thumbnail'] == 'https://...'

    def test_enrich_formats_missing_keys(self, query):
        """Test format enrichment with missing keys."""
        from typing import Any

        formats: list[dict[str, Any]] = [{'format_id': '18'}]
        info_dict: dict[str, Any] = {}

        query._enrich_formats_with_metadata(formats, info_dict)

        assert formats[0]['title'] == 'Unknown'
        assert formats[0]['duration'] == 0
        assert formats[0]['thumbnail'] is None
