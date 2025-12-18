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
        """Create yt-dlp-compatible progress hook."""

        def hook(progress_dict: dict) -> None:
            if progress_dict['status'] == 'downloading':
                self._update_progress(progress_dict, callback)

        return hook

    def _update_progress(
        self,
        progress_dict: dict,
        callback: Callable[[int, int], None] | None,
    ) -> None:
        """Update progress state and invoke callback."""
        current, total = self._extract_progress_values(progress_dict)
        if callback and total > 0:
            self._invoke_callback_safely(callback, current, total)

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
