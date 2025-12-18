"""
Unit tests for YoutubeOptionsBuilder.

These tests verify yt-dlp options construction for downloads
and format queries with 100% coverage.
"""

import os
from unittest.mock import Mock

import pytest

from bot.services.downloaders.youtube.options_builder import YoutubeOptionsBuilder


class TestYoutubeOptionsBuilder:
    """Test suite for YoutubeOptionsBuilder."""

    @pytest.fixture
    def builder(self):
        """Create builder instance."""
        return YoutubeOptionsBuilder(download_dir='/tmp', retries=3)

    def test_initialization(self, builder):
        """Test builder initialization."""
        assert builder._download_dir == '/tmp'
        assert builder._retries == 3

    def test_build_download_options(self, builder):
        """Test building complete download options."""
        progress_hook = Mock()

        opts = builder.build_download_options(
            uuid_filename='test.mp4',
            audio_only=False,
            format_id='best',
            progress_hook=progress_hook,
        )

        assert 'outtmpl' in opts
        assert 'format' in opts
        assert opts['retries'] == 3
        assert progress_hook in opts['progress_hooks']

    def test_build_format_query_options(self, builder):
        """Test building format query options."""
        opts = builder.build_format_query_options()

        assert opts['noplaylist'] is True
        assert opts['skip_download'] is True
        assert opts['quiet'] is True

    def test_get_base_options(self, builder):
        """Test base options construction."""
        progress_hook = Mock()

        opts = builder._get_base_options('test.mp4', progress_hook)

        assert 'outtmpl' in opts
        assert os.path.join('/tmp', 'test.%(ext)s') == opts['outtmpl']
        assert progress_hook in opts['progress_hooks']

    def test_get_format_options_video(self, builder):
        """Test format options for video."""
        opts = builder._get_format_options(audio_only=False, format_id='best')

        assert 'format' in opts
        assert opts['merge_output_format'] == 'mp4'

    def test_get_format_options_audio(self, builder):
        """Test format options for audio."""
        opts = builder._get_format_options(audio_only=True, format_id='best')

        assert 'postprocessors' in opts
        assert opts['postprocessors'][0]['key'] == 'FFmpegExtractAudio'

    def test_get_audio_options_best(self, builder):
        """Test audio options with best format."""
        opts = builder._get_audio_options('best')

        assert 'bestaudio' in opts['format']
        assert opts['postprocessors'][0]['preferredcodec'] == 'mp3'

    def test_get_audio_options_specific(self, builder):
        """Test audio options with specific format."""
        opts = builder._get_audio_options('140')

        assert opts['format'] == '140'

    def test_get_video_options_best(self, builder):
        """Test video options with best format."""
        opts = builder._get_video_options('best')

        assert 'bestvideo' in opts['format']
        assert opts['merge_output_format'] == 'mp4'

    def test_get_video_options_specific(self, builder):
        """Test video options with specific format."""
        opts = builder._get_video_options('18')

        assert opts['format'] == '18'
        assert opts['merge_output_format'] == 'mp4'
