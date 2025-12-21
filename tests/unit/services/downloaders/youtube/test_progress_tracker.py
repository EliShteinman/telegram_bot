"""
Unit tests for YoutubeProgressTracker.

These tests verify progress tracking initialization, hook creation,
callback invocation, and cleanup with 100% coverage.
"""

import asyncio
from unittest.mock import Mock

import pytest

from bot.services.downloaders.youtube.progress_tracker import YoutubeProgressTracker


class TestYoutubeProgressTracker:
    """Test suite for YoutubeProgressTracker."""

    @pytest.fixture
    def tracker(self):
        """Create tracker instance."""
        return YoutubeProgressTracker()

    @pytest.fixture
    def mock_logger(self):
        """Create mock logger."""
        return Mock()

    def test_initialization(self, tracker):
        """Test tracker initialization."""
        assert tracker._progress_tracker == {}
        assert not tracker._stop_event.is_set()

    def test_initialize(self, tracker):
        """Test progress state initialization."""
        tracker.initialize()

        assert tracker._progress_tracker['percent'] == 0
        assert tracker._progress_tracker['needs_update'] is False
        assert 'last_update' in tracker._progress_tracker
        assert not tracker._stop_event.is_set()

    def test_cleanup(self, tracker):
        """Test progress cleanup."""
        tracker.initialize()
        tracker.cleanup()

        assert tracker._stop_event.is_set()

    def test_create_progress_hook(self, tracker):
        """Test progress hook creation."""
        callback = Mock()
        hook = tracker.create_progress_hook(callback)

        assert callable(hook)

    def test_progress_hook_downloading_status(self, tracker):
        """Test progress hook with downloading status."""
        calls = []

        def callback(current, total):
            calls.append((current, total))

        hook = tracker.create_progress_hook(callback)
        progress_dict = {
            'status': 'downloading',
            'downloaded_bytes': 1000,
            'total_bytes': 5000,
        }

        hook(progress_dict)

        assert len(calls) == 1
        assert calls[0] == (1000, 5000)

    def test_progress_hook_non_downloading_status(self, tracker):
        """Test progress hook ignores non-downloading status."""
        calls = []

        def callback(current, total):
            calls.append((current, total))

        hook = tracker.create_progress_hook(callback)
        progress_dict = {'status': 'finished'}

        hook(progress_dict)

        assert len(calls) == 0

    def test_extract_progress_values(self, tracker):
        """Test progress value extraction."""
        progress_dict = {'downloaded_bytes': 1000, 'total_bytes': 5000}

        current, total = tracker._extract_progress_values(progress_dict)

        assert current == 1000
        assert total == 5000

    def test_extract_progress_values_with_estimate(self, tracker):
        """Test progress value extraction with estimate."""
        progress_dict = {'downloaded_bytes': 1000, 'total_bytes_estimate': 5000}

        current, total = tracker._extract_progress_values(progress_dict)

        assert current == 1000
        assert total == 5000

    def test_extract_progress_values_missing(self, tracker):
        """Test progress value extraction with missing values."""
        from typing import Any

        progress_dict: dict[str, Any] = {}

        current, total = tracker._extract_progress_values(progress_dict)

        assert current == 0
        assert total == 0

    def test_invoke_callback_safely_success(self, tracker):
        """Test successful callback invocation."""
        calls = []

        def callback(current, total):
            calls.append((current, total))

        tracker._invoke_callback_safely(callback, 50, 100)

        assert calls == [(50, 100)]

    def test_invoke_callback_safely_exception(self, tracker, mock_logger):
        """Test callback exception handling."""
        tracker._logger = mock_logger

        def bad_callback(current, total):
            raise Exception('Callback failed')

        tracker._invoke_callback_safely(bad_callback, 50, 100)

        mock_logger.warning.assert_called_once()
        assert 'Progress callback error' in mock_logger.warning.call_args[0][0]

    def test_progress_hook_with_none_callback(self, tracker):
        """Test progress hook with None callback."""
        hook = tracker.create_progress_hook(None)
        progress_dict = {
            'status': 'downloading',
            'downloaded_bytes': 1000,
            'total_bytes': 5000,
        }

        # Should not raise an exception
        hook(progress_dict)

    def test_progress_hook_zero_total(self, tracker):
        """Test progress hook with zero total."""
        calls = []

        def callback(current, total):
            calls.append((current, total))

        hook = tracker.create_progress_hook(callback)
        progress_dict = {
            'status': 'downloading',
            'downloaded_bytes': 1000,
            'total_bytes': 0,
        }

        hook(progress_dict)

        assert len(calls) == 0

    @pytest.mark.asyncio
    async def test_progress_hook_with_async_callback(self):
        """Test progress hook with async callback using run_coroutine_threadsafe."""
        calls = []
        event_loop = asyncio.get_running_loop()
        tracker = YoutubeProgressTracker(event_loop=event_loop)

        async def async_callback(current, total):
            calls.append((current, total))

        hook = tracker.create_progress_hook(async_callback)
        progress_dict = {
            'status': 'downloading',
            'downloaded_bytes': 1000,
            'total_bytes': 5000,
        }

        # Call the hook (synchronous) - this schedules the async callback
        hook(progress_dict)

        # Wait until the async callback has been executed or timeout
        async def wait_for_call():
            for _ in range(100):
                if len(calls) >= 1:
                    return
                await asyncio.sleep(0.01)
            raise TimeoutError('Async callback was not called in time')

        await asyncio.wait_for(wait_for_call(), timeout=1.0)

        assert len(calls) == 1
        assert calls[0] == (1000, 5000)

    def test_progress_hook_async_callback_no_event_loop(self, mock_logger):
        """Test async callback handling when no event loop is provided."""
        # Create tracker without event loop
        tracker = YoutubeProgressTracker(event_loop=None)
        tracker._logger = mock_logger
        calls = []

        async def async_callback(current, total):
            calls.append((current, total))

        hook = tracker.create_progress_hook(async_callback)
        progress_dict = {
            'status': 'downloading',
            'downloaded_bytes': 1000,
            'total_bytes': 5000,
        }

        # Call hook without event loop
        hook(progress_dict)

        # Verify debug log was called
        mock_logger.debug.assert_called_once()
        assert 'No event loop provided' in mock_logger.debug.call_args[0][0]
        assert len(calls) == 0
