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

from bot.core.logger import LOGGER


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

    def __init__(
        self,
        logger: logging.Logger = LOGGER,
        *,
        event_loop: asyncio.AbstractEventLoop | None = None,
    ) -> None:
        """
        Initialize progress tracker.

        Args:
            logger: Logger instance
            event_loop: Main event loop for thread-safe async operations (required for yt-dlp).
                Must be passed as keyword argument.
        """
        self._logger = logger
        self._progress_tracker: dict[str, Any] = {}
        self._stop_event = threading.Event()
        self._pending_tasks: set[Any] = set()  # Can hold both Task and Future objects
        self._main_loop = event_loop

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
        """
        Schedule async callback from yt-dlp thread context.

        Uses run_coroutine_threadsafe to bridge thread→loop boundary safely.
        """
        if self._main_loop is None:
            self._logger.debug('No event loop provided, skipping async callback')
            return

        try:
            # Use run_coroutine_threadsafe for thread-safe async execution
            future = asyncio.run_coroutine_threadsafe(callback(current, total), self._main_loop)
            # Track future to prevent garbage collection
            self._pending_tasks.add(future)
            future.add_done_callback(self._pending_tasks.discard)
        except Exception as e:
            self._logger.warning(f'Failed to schedule async callback: {e}')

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
