"""
YouTube Options Builder - Constructs yt-dlp options dictionaries.

This class builds configuration dictionaries for yt-dlp based on
download parameters (audio/video, format selection, retries, etc.).
"""

import os
from collections.abc import Callable


class YoutubeOptionsBuilder:
    """
    Builds yt-dlp options dictionaries.

    Responsibility: Construct yt-dlp configuration based on download
    parameters and settings.

    Architecture:
        - Single Responsibility (options building only)
        - Stateless (configuration injected via __init__)
        - Uncle Bob Compliance (all methods ≤10 lines)
    """

    def __init__(
        self,
        download_dir: str,
        retries: int,
    ) -> None:
        """
        Initialize options builder.

        Args:
            download_dir: Directory for downloads
            retries: Number of retry attempts
        """
        self._download_dir = download_dir
        self._retries = retries

    def build_download_options(
        self,
        uuid_filename: str,
        audio_only: bool,
        format_id: str,
        progress_hook: Callable,
    ) -> dict:
        """Build complete yt-dlp options dict for download."""
        base_opts = self._get_base_options(uuid_filename, progress_hook)
        format_opts = self._get_format_options(audio_only, format_id)
        return {**base_opts, **format_opts}

    def build_format_query_options(self) -> dict:
        """Build yt-dlp options for format query."""
        return {
            'noplaylist': True,
            'nocheckcertificate': True,
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
        }

    def _get_base_options(self, uuid_filename: str, progress_hook: Callable) -> dict:
        """Get base yt-dlp options."""
        base_name = os.path.splitext(uuid_filename)[0]
        outtmpl = os.path.join(self._download_dir, f'{base_name}.%(ext)s')
        return self._build_base_options_dict(outtmpl, progress_hook)

    def _build_base_options_dict(self, outtmpl: str, progress_hook: Callable) -> dict:
        """Build base options dictionary."""
        from bot.core.config import settings

        return {
            'outtmpl': outtmpl,
            'noplaylist': True,
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'progress_hooks': [progress_hook],
            'retries': self._retries,
            'fragment_retries': settings.YOUTUBE_FRAGMENT_RETRIES,
            'continuedl': True,
            'js_runtimes': {'node': {'executable': settings.NODE_EXECUTABLE_PATH}},
        }

    def _get_format_options(self, audio_only: bool, format_id: str) -> dict:
        """Get format-specific yt-dlp options."""
        if audio_only:
            return self._get_audio_options(format_id)
        return self._get_video_options(format_id)

    def _get_audio_options(self, format_id: str) -> dict:
        """Get audio download options."""
        from bot.core.config import settings

        return {
            'format': format_id if format_id != 'best' else 'bestaudio[ext=m4a]/bestaudio',
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': settings.YOUTUBE_AUDIO_QUALITY,
                }
            ],
        }

    def _get_video_options(self, format_id: str) -> dict:
        """Get video download options."""
        return {
            'format': format_id
            if format_id != 'best'
            else 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'merge_output_format': 'mp4',
        }
