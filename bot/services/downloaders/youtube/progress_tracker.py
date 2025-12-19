"""
YouTube Progress Tracker - Manages download progress tracking.

This class handles progress hook creation, progress updates,
and safe callback invocation for yt-dlp downloads.
"""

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

    def create_progress_hook(
        self,
        callback: Callable[[int, int], None] | None,
    ) -> Callable:
        """
        Create yt-dlp-compatible progress hook.
        
        Note: The hook must be synchronous as required by yt-dlp.
        If the callback is async, it will be scheduled as a task without blocking.
        """
        import asyncio
        import inspect

        def hook(progress_dict: dict) -> None:
            if progress_dict['status'] == 'downloading':
                current, total = self._extract_progress_values(progress_dict)
                if callback and total > 0:
                    # Check if callback is async
                    if inspect.iscoroutinefunction(callback):
                        # Schedule async callback without blocking
                        try:
                            loop = asyncio.get_event_loop()
                            loop.create_task(callback(current, total))
                        except RuntimeError:
                            # No event loop available, skip this update
                            self._logger.debug('No event loop available for async callback')
                    else:
                        # Synchronous callback, call directly
                        self._invoke_callback_safely(callback, current, total)

        return hook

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
