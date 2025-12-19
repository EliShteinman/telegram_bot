"""
YouTube Progress Tracker - Manages download progress tracking.

This class handles progress hook creation, progress updates,
and safe callback invocation for yt-dlp downloads.
"""

import asyncio
import inspect
import logging
import threading
import time
from collections.abc import Callable
from typing import Any

LOGGER = logging.getLogger(__name__)


class YoutubeProgressTracker:
    """
    Manages progress tracking for YouTube downloads.

    Responsibility: Create yt-dlp progress hooks, track progress state,
    and safely invoke user callbacks.

    Architecture:
        - Single Responsibility (progress tracking only)
        - Stateful (maintains progress state per instance)
        - Uncle Bob Compliance (all methods ≤10 lines)
    """

    def __init__(self, logger: logging.Logger = LOGGER) -> None:
        """Initialize progress tracker."""
        self._logger = logger
        self._progress_tracker: dict[str, Any] = {}
        self._stop_event = threading.Event()
        self._pending_tasks: set[asyncio.Task] = set()

    def initialize(self) -> None:
        """Initialize progress tracking state."""
        self._progress_tracker = {
            'last_update': time.time(),
            'percent': 0,
            'needs_update': False,
        }
        self._stop_event.clear()

    def cleanup(self) -> None:
        """Cleanup progress tracking resources."""
        self._stop_event.set()
        self._pending_tasks.clear()

    def create_progress_hook(
        self,
        callback: Callable[[int, int], None] | None,
    ) -> Callable:
        """
        Create yt-dlp-compatible progress hook.
        
        Note: The hook must be synchronous as required by yt-dlp.
        If the callback is async, it will be scheduled as a task without blocking.
        """
        def hook(progress_dict: dict) -> None:
            if progress_dict['status'] == 'downloading':
                current, total = self._extract_progress_values(progress_dict)
                if callback and total > 0:
                    # Check if callback is async
                    if inspect.iscoroutinefunction(callback):
                        # Schedule async callback without blocking
                        self._schedule_async_callback(callback, current, total)
                    else:
                        # Synchronous callback, call directly
                        self._invoke_callback_safely(callback, current, total)

        return hook

    def _schedule_async_callback(self, callback: Callable, current: int, total: int) -> None:
        """Schedule async callback without blocking."""
        try:
            loop = asyncio.get_running_loop()
            task = loop.create_task(callback(current, total))
            # Track task to prevent garbage collection
            self._pending_tasks.add(task)
            task.add_done_callback(self._pending_tasks.discard)
        except RuntimeError:
            # No running event loop, try get_event_loop as fallback
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    task = loop.create_task(callback(current, total))
                    self._pending_tasks.add(task)
                    task.add_done_callback(self._pending_tasks.discard)
                else:
                    self._logger.debug('Event loop not running, skipping async callback')
            except RuntimeError:
                self._logger.debug('No event loop available for async callback')

    def _extract_progress_values(self, progress_dict: dict) -> tuple[int, int]:
        """Extract current and total bytes from progress dict."""
        current = progress_dict.get('downloaded_bytes', 0)
        total = progress_dict.get('total_bytes') or progress_dict.get('total_bytes_estimate', 0)
        return current, total

    def _invoke_callback_safely(
        self,
        callback: Callable[[int, int], None],
        current: int,
        total: int,
    ) -> None:
        """Safely invoke progress callback."""
        try:
            callback(current, total)
        except Exception as e:
            self._logger.warning(f'Progress callback error: {e}')
