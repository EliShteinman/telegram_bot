"""
User-facing message strings for the Telegram bot.

This module provides a static proxy interface to the i18n LocalizationService.
All messages are retrieved dynamically from translation files (he.json, en.json).

Migration Note:
This module has been refactored to use the i18n system. All hardcoded strings have been
moved to bot/resources/i18n/{lang}.json files. The Messages class now provides static
methods that internally call the translator with appropriate keys.

Usage:
    # Old (deprecated): text = Messages.WELCOME_MSG
    # New:               text = Messages.start_msg(user_name)
"""

from bot.core.i18n import translator


class Messages:
    """
    Static proxy for i18n-backed message strings.

    All methods default to Hebrew (lang="he") but can accept lang parameter for
    dynamic language selection. Variable substitution is handled via **kwargs.
    """

    @staticmethod
    def start_msg(user_name: str, lang: str = 'he') -> str:
        """Get start message with user name."""
        return translator.get('general.start_msg', lang=lang, user_name=user_name)

    @staticmethod
    def help_msg(lang: str = 'he') -> list[str]:
        """Get help message sections as list."""
        from bot.core.constants import BotCommands

        return [
            '.',
            translator.get('help.intro', lang=lang),
            translator.get(
                'help.auth_section',
                lang=lang,
                cmd_authorize=BotCommands.Authorize[0],
                cmd_revoke=BotCommands.Revoke[0],
                cmd_authorize2=BotCommands.Authorize[0],
            ),
            translator.get('help.direct_links_section', lang=lang, cmd_ytdl=BotCommands.YtDl[0]),
            translator.get(
                'help.custom_folder_section', lang=lang, cmd_setfolder=BotCommands.SetFolder[0]
            ),
            translator.get(
                'help.delete_clone_section',
                lang=lang,
                cmd_delete=BotCommands.Delete[0],
                cmd_delete2=BotCommands.Delete[0],
                cmd_emptytrash=BotCommands.EmptyTrash[0],
                cmd_clone=BotCommands.Clone[0],
            ),
            translator.get('help.rules_section', lang=lang),
            translator.get('help.credits', lang=lang),
        ]

    @staticmethod
    def rate_limit_exceeded_message(lang: str = 'he') -> str:
        """Get rate limit exceeded message."""
        return translator.get('error.rate_limit_exceeded', lang=lang)

    @staticmethod
    def file_not_found_message(file_id: str, lang: str = 'he') -> str:
        """Get file not found message."""
        return translator.get('error.file_not_found', lang=lang, file_id=file_id)

    @staticmethod
    def invalid_gdrive_url(lang: str = 'he') -> str:
        """Get invalid Google Drive URL message."""
        return translator.get('error.invalid_gdrive_url', lang=lang)

    @staticmethod
    def copied_successfully(name: str, url: str, size: str, lang: str = 'he') -> str:
        """Get copied successfully message."""
        return translator.get('clone.copied_successfully', lang=lang, name=name, url=url, size=size)

    @staticmethod
    def not_auth(lang: str = 'he') -> str:
        """Get not authorized message."""
        from bot.core.constants import BotCommands

        return translator.get('auth.not_auth', lang=lang, command=BotCommands.Authorize[0])

    @staticmethod
    def downloaded_successfully(filename: str, size: str, lang: str = 'he') -> str:
        """Get downloaded successfully message."""
        return translator.get(
            'download.downloaded_successfully', lang=lang, filename=filename, size=size
        )

    @staticmethod
    def uploaded_successfully(name: str, url: str, size: str, lang: str = 'he') -> str:
        """Get uploaded successfully message."""
        return translator.get(
            'upload.uploaded_successfully', lang=lang, name=name, url=url, size=size
        )

    @staticmethod
    def download_error(error: str, link: str, lang: str = 'he') -> str:
        """Get download error message."""
        return translator.get('download.download_error', lang=lang, error=error, link=link)

    @staticmethod
    def downloading(link: str, lang: str = 'he') -> str:
        """Get downloading message."""
        return translator.get('download.downloading', lang=lang, link=link)

    @staticmethod
    def already_auth(lang: str = 'he') -> str:
        """Get already authorized message."""
        return translator.get('auth.already_auth', lang=lang)

    @staticmethod
    def flow_is_none(lang: str = 'he') -> str:
        """Get flow is none message."""
        from bot.core.constants import BotCommands

        return translator.get('auth.flow_is_none', lang=lang, command=BotCommands.Authorize[0])

    @staticmethod
    def auth_successfully(lang: str = 'he') -> str:
        """Get auth successfully message."""
        return translator.get('auth.auth_successfully', lang=lang)

    @staticmethod
    def invalid_auth_code(lang: str = 'he') -> str:
        """Get invalid auth code message."""
        return translator.get('auth.invalid_auth_code', lang=lang)

    @staticmethod
    def auth_text(url: str, lang: str = 'he') -> str:
        """Get auth text message."""
        return translator.get('auth.auth_text', lang=lang, url=url)

    @staticmethod
    def download_tg_file(filename: str, size: str, mime_type: str, lang: str = 'he') -> str:
        """Get download Telegram file message."""
        return translator.get(
            'download.download_tg_file',
            lang=lang,
            filename=filename,
            size=size,
            mime_type=mime_type,
        )

    @staticmethod
    def parent_set_success(folder_id: str, lang: str = 'he') -> str:
        """Get parent set success message."""
        from bot.core.constants import BotCommands

        return translator.get(
            'folder.parent_set_success',
            lang=lang,
            folder_id=folder_id,
            command=BotCommands.SetFolder[0],
        )

    @staticmethod
    def parent_clear_success(lang: str = 'he') -> str:
        """Get parent clear success message."""
        from bot.core.constants import BotCommands

        return translator.get(
            'folder.parent_clear_success', lang=lang, command=BotCommands.SetFolder[0]
        )

    @staticmethod
    def current_parent(folder_id: str, lang: str = 'he') -> str:
        """Get current parent message."""
        from bot.core.constants import BotCommands

        return translator.get(
            'folder.current_parent',
            lang=lang,
            folder_id=folder_id,
            command=BotCommands.SetFolder[0],
        )

    @staticmethod
    def revoked(lang: str = 'he') -> str:
        """Get revoked message."""
        from bot.core.constants import BotCommands

        return translator.get('auth.revoked', lang=lang, command=BotCommands.Authorize[0])

    @staticmethod
    def not_folder_link(lang: str = 'he') -> str:
        """Get not folder link message."""
        return translator.get('error.not_folder_link', lang=lang)

    @staticmethod
    def cloning(link: str, lang: str = 'he') -> str:
        """Get cloning message."""
        return translator.get('clone.cloning', lang=lang, link=link)

    @staticmethod
    def provide_gdrive_url(command: str, lang: str = 'he') -> str:
        """Get provide Google Drive URL message."""
        return translator.get('error.provide_gdrive_url', lang=lang, command=command)

    @staticmethod
    def insufficient_permissions(file_id: str, lang: str = 'he') -> str:
        """Get insufficient permissions message."""
        return translator.get('error.insufficient_permissions', lang=lang, file_id=file_id)

    @staticmethod
    def deleted_successfully(file_id: str, lang: str = 'he') -> str:
        """Get deleted successfully message."""
        return translator.get('delete.deleted_successfully', lang=lang, file_id=file_id)

    @staticmethod
    def went_wrong(lang: str = 'he') -> str:
        """Get went wrong message."""
        return translator.get('error.went_wrong', lang=lang)

    @staticmethod
    def empty_trash(lang: str = 'he') -> str:
        """Get empty trash message."""
        return translator.get('delete.empty_trash', lang=lang)

    @staticmethod
    def provide_ytdl_link(lang: str = 'he') -> str:
        """Get provide yt-dlp link message."""
        return translator.get('error.provide_ytdl_link', lang=lang)

    @staticmethod
    def clone_success(name: str, file_id: str, lang: str = 'he') -> str:
        """Get clone success message."""
        return translator.get('clone.clone_success', lang=lang, name=name, file_id=file_id)

    @staticmethod
    def clone_error(error: str, lang: str = 'he') -> str:
        """Get clone error message."""
        return translator.get('clone.clone_error', lang=lang, error=error)

    @staticmethod
    def upload_success(name: str, file_id: str, size_info: str, link: str, lang: str = 'he') -> str:
        """Get upload success message."""
        return translator.get(
            'upload.upload_success',
            lang=lang,
            name=name,
            file_id=file_id,
            size_info=size_info,
            link=link,
        )

    @staticmethod
    def upload_error(error: str, lang: str = 'he') -> str:
        """Get upload error message."""
        return translator.get('upload.upload_error', lang=lang, error=error)

    @staticmethod
    def upload_progress(
        filename: str,
        current_size: str,
        total_size: str,
        speed: str,
        eta: str,
        percent: str,
        progress_bar: str,
        lang: str = 'he',
    ) -> str:
        """Get upload progress message."""
        return translator.get(
            'upload.upload_progress',
            lang=lang,
            filename=filename,
            current_size=current_size,
            total_size=total_size,
            speed=speed,
            eta=eta,
            percent=percent,
            progress_bar=progress_bar,
        )

    @staticmethod
    def upload_size_info(size: str, lang: str = 'he') -> str:
        """Get upload size info."""
        return translator.get('upload.upload_size_info', lang=lang, size=size)

    @staticmethod
    def download_no_downloader_support(url: str, lang: str = 'he') -> str:
        """Get download no downloader support message."""
        return translator.get('download.no_downloader_support', lang=lang, url=url)

    @staticmethod
    def download_failed_error(error: str, lang: str = 'he') -> str:
        """Get download failed error message."""
        return translator.get('download.download_failed_error', lang=lang, error=error)

    @staticmethod
    def download_invalid_url(url: str, lang: str = 'he') -> str:
        """Get download invalid URL message."""
        return translator.get('download.invalid_url', lang=lang, url=url)

    @staticmethod
    def download_empty_destination(lang: str = 'he') -> str:
        """Get download empty destination message."""
        return translator.get('download.empty_destination', lang=lang)

    @staticmethod
    def checking_link(lang: str = 'he') -> str:
        """Get checking link message."""
        return translator.get('download.checking_link', lang=lang)

    @staticmethod
    def checking_file(lang: str = 'he') -> str:
        """Get checking file message."""
        return translator.get('download.checking_file', lang=lang)

    @staticmethod
    def rate_limit_wait(seconds: int, lang: str = 'he') -> str:
        """Get rate limit wait message."""
        return translator.get('download.rate_limit_wait', lang=lang, seconds=seconds)

    @staticmethod
    def unexpected_error(error: str, lang: str = 'he') -> str:
        """Get unexpected error message."""
        return translator.get('download.unexpected_error', lang=lang, error=error)

    @staticmethod
    def generic_error(error: str, lang: str = 'he') -> str:
        """Get generic error message."""
        return translator.get('download.generic_error', lang=lang, error=error)

    @staticmethod
    def cancel_button(lang: str = 'he') -> str:
        """Get cancel button text."""
        return translator.get('download.cancel_button', lang=lang)

    @staticmethod
    def video_found(title: str, duration: str, lang: str = 'he') -> str:
        """Get video found message."""
        return translator.get('download.video_found', lang=lang, title=title, duration=duration)

    @staticmethod
    def not_your_video(lang: str = 'he') -> str:
        """Get not your video message."""
        return translator.get('download.not_your_video', lang=lang)

    @staticmethod
    def starting_download_format(format_type: str, lang: str = 'he') -> str:
        """Get starting download format message."""
        return translator.get('download.starting_download_format', lang=lang, format=format_type)

    @staticmethod
    def youtube_download_error(error: str, lang: str = 'he') -> str:
        """Get YouTube download error message."""
        return translator.get('download.youtube_download_error', lang=lang, error=error)

    @staticmethod
    def unsupported_file_type(lang: str = 'he') -> str:
        """Get unsupported file type message."""
        return translator.get('download.unsupported_file_type', lang=lang)

    @staticmethod
    def youtube_info_failed(lang: str = 'he') -> str:
        """Get YouTube info failed message."""
        return translator.get('download.youtube_info_failed', lang=lang)

    @staticmethod
    def best_quality_auto(lang: str = 'he') -> str:
        """Get best quality automatic button text."""
        return translator.get('download.best_quality_auto', lang=lang)

    @staticmethod
    def download_cancelled(lang: str = 'he') -> str:
        """Get download cancelled message."""
        return translator.get('download.download_cancelled', lang=lang)

    @staticmethod
    def request_cancelled(lang: str = 'he') -> str:
        """Get request cancelled message."""
        return translator.get('download.request_cancelled', lang=lang)

    @staticmethod
    def youtube_link_not_found(lang: str = 'he') -> str:
        """Get YouTube link not found message."""
        return translator.get('download.youtube_link_not_found', lang=lang)

    @staticmethod
    def upload_file_not_found(path: str, lang: str = 'he') -> str:
        """Get upload file not found message."""
        return translator.get('upload.file_not_found', lang=lang, path=path)

    @staticmethod
    def upload_not_a_file(path: str, lang: str = 'he') -> str:
        """Get upload not a file message."""
        return translator.get('upload.not_a_file', lang=lang, path=path)

    @staticmethod
    def upload_empty_display_name(lang: str = 'he') -> str:
        """Get upload empty display name message."""
        return translator.get('upload.empty_display_name', lang=lang)

    @staticmethod
    def upload_permission_denied(lang: str = 'he') -> str:
        """Get upload permission denied message."""
        return translator.get('upload.permission_denied', lang=lang)

    @staticmethod
    def upload_folder_not_found(lang: str = 'he') -> str:
        """Get upload folder not found message."""
        return translator.get('upload.folder_not_found', lang=lang)

    @staticmethod
    def upload_rate_limit(lang: str = 'he') -> str:
        """Get upload rate limit message."""
        return translator.get('upload.rate_limit', lang=lang)

    @staticmethod
    def upload_server_error(lang: str = 'he') -> str:
        """Get upload server error message."""
        return translator.get('upload.server_error', lang=lang)

    @staticmethod
    def upload_service_unavailable(lang: str = 'he') -> str:
        """Get upload service unavailable message."""
        return translator.get('upload.service_unavailable', lang=lang)

    @staticmethod
    def upload_http_error(status_code: str, lang: str = 'he') -> str:
        """Get upload HTTP error message."""
        return translator.get('upload.http_error', lang=lang, status_code=status_code)

    @staticmethod
    def upload_no_file_id(lang: str = 'he') -> str:
        """Get upload no file ID message."""
        return translator.get('upload.no_file_id', lang=lang)

    @staticmethod
    def delete_insufficient_permissions(path: str, lang: str = 'he') -> str:
        """Get delete insufficient permissions message."""
        return translator.get('delete.insufficient_permissions', lang=lang, path=path)

    @staticmethod
    def oauth_flow_missing(user_id: str, lang: str = 'he') -> str:
        """Get OAuth flow missing message."""
        return translator.get('auth.oauth_flow_missing', lang=lang, user_id=user_id)

    @staticmethod
    def oauth_refresh_token_missing(lang: str = 'he') -> str:
        """Get OAuth refresh token missing message."""
        return translator.get('auth.oauth_refresh_token_missing', lang=lang)

    @staticmethod
    def error_refresh_credentials(error: str, command: str, lang: str = 'he') -> str:
        """Get error refreshing credentials message."""
        return translator.get(
            'auth.error_refresh_credentials', lang=lang, error=error, command=command
        )

    @staticmethod
    def auth_link_button(lang: str = 'he') -> str:
        """Get authorization link button text."""
        return translator.get('auth.auth_link_button', lang=lang)

    @staticmethod
    def checking_code(lang: str = 'he') -> str:
        """Get checking code message."""
        return translator.get('auth.checking_code', lang=lang)

    @staticmethod
    def auth_save_failed(lang: str = 'he') -> str:
        """Get auth save failed message."""
        return translator.get('auth.auth_save_failed', lang=lang)

    @staticmethod
    def session_expired(command: str, lang: str = 'he') -> str:
        """Get session expired message."""
        return translator.get('auth.session_expired', lang=lang, command=command)

    @staticmethod
    def error_processing_code(command: str, lang: str = 'he') -> str:
        """Get error processing code message."""
        return translator.get('auth.error_processing_code', lang=lang, command=command)

    @staticmethod
    def language_selection(current_lang: str, lang: str = 'he') -> str:
        """Get language selection message."""
        lang_display = 'עברית' if current_lang == 'he' else 'English'
        return translator.get('language.selection', lang=lang, language=lang_display)

    @staticmethod
    def language_changed(lang: str = 'he') -> str:
        """Get language changed confirmation message."""
        return translator.get('language.language_changed', lang=lang)

    @staticmethod
    def command_start_desc(lang: str = 'he') -> str:
        """Get start command description."""
        return translator.get('commands.start_desc', lang=lang)

    @staticmethod
    def command_help_desc(lang: str = 'he') -> str:
        """Get help command description."""
        return translator.get('commands.help_desc', lang=lang)

    @staticmethod
    def command_download_desc(lang: str = 'he') -> str:
        """Get download command description."""
        return translator.get('commands.download_desc', lang=lang)

    @staticmethod
    def command_ytdl_desc(lang: str = 'he') -> str:
        """Get ytdl command description."""
        return translator.get('commands.ytdl_desc', lang=lang)

    @staticmethod
    def command_auth_desc(lang: str = 'he') -> str:
        """Get auth command description."""
        return translator.get('commands.auth_desc', lang=lang)

    @staticmethod
    def command_revoke_desc(lang: str = 'he') -> str:
        """Get revoke command description."""
        return translator.get('commands.revoke_desc', lang=lang)

    @staticmethod
    def command_setfolder_desc(lang: str = 'he') -> str:
        """Get setfolder command description."""
        return translator.get('commands.setfolder_desc', lang=lang)

    @staticmethod
    def command_delete_desc(lang: str = 'he') -> str:
        """Get delete command description."""
        return translator.get('commands.delete_desc', lang=lang)

    @staticmethod
    def command_emptytrash_desc(lang: str = 'he') -> str:
        """Get emptytrash command description."""
        return translator.get('commands.emptytrash_desc', lang=lang)

    @staticmethod
    def command_copy_desc(lang: str = 'he') -> str:
        """Get copy command description."""
        return translator.get('commands.copy_desc', lang=lang)

    @staticmethod
    def command_log_desc(lang: str = 'he') -> str:
        """Get log command description."""
        return translator.get('commands.log_desc', lang=lang)

    @staticmethod
    def command_restart_desc(lang: str = 'he') -> str:
        """Get restart command description."""
        return translator.get('commands.restart_desc', lang=lang)

    @staticmethod
    def command_debug_desc(lang: str = 'he') -> str:
        """Get debug command description."""
        return translator.get('commands.debug_desc', lang=lang)

    @staticmethod
    def download_progress_telegram(
        filename: str,
        current_size: str,
        total_size: str,
        speed: str,
        eta: str,
        percent: str,
        progress_bar: str,
        lang: str = 'he',
    ) -> str:
        """Get Telegram download progress message."""
        return translator.get(
            'download.download_progress_telegram',
            lang=lang,
            filename=filename,
            current_size=current_size,
            total_size=total_size,
            speed=speed,
            eta=eta,
            percent=percent,
            progress_bar=progress_bar,
        )

    @staticmethod
    def download_progress_youtube(
        format_type: str,
        current_size: str,
        total_size: str,
        speed: str,
        eta: str,
        percent: str,
        progress_bar: str,
        lang: str = 'he',
    ) -> str:
        """Get YouTube download progress message."""
        return translator.get(
            'download.download_progress_youtube',
            lang=lang,
            format_type=format_type,
            current_size=current_size,
            total_size=total_size,
            speed=speed,
            eta=eta,
            percent=percent,
            progress_bar=progress_bar,
        )

    @staticmethod
    def format_type_audio(lang: str = 'he') -> str:
        """Get audio format type string."""
        return translator.get('download.format_type_audio', lang=lang)

    @staticmethod
    def format_type_video(lang: str = 'he') -> str:
        """Get video format type string."""
        return translator.get('download.format_type_video', lang=lang)

    # ========== ADMIN MESSAGES ==========

    @staticmethod
    def debug_status_active(lang: str = 'he') -> str:
        """Get debug status active message."""
        return translator.get('admin.debug_status_active', lang=lang)

    @staticmethod
    def debug_status_inactive(lang: str = 'he') -> str:
        """Get debug status inactive message."""
        return translator.get('admin.debug_status_inactive', lang=lang)

    @staticmethod
    def debug_toggle_enable(lang: str = 'he') -> str:
        """Get debug toggle enable button text."""
        return translator.get('admin.debug_toggle_enable', lang=lang)

    @staticmethod
    def debug_toggle_disable(lang: str = 'he') -> str:
        """Get debug toggle disable button text."""
        return translator.get('admin.debug_toggle_disable', lang=lang)

    @staticmethod
    def debug_toggled_on(lang: str = 'he') -> str:
        """Get debug toggled on message."""
        return translator.get('admin.debug_toggled_on', lang=lang)

    @staticmethod
    def debug_toggled_off(lang: str = 'he') -> str:
        """Get debug toggled off message."""
        return translator.get('admin.debug_toggled_off', lang=lang)

    @staticmethod
    def log_selection(lang: str = 'he') -> str:
        """Get log file selection message."""
        return translator.get('admin.log_selection', lang=lang)

    @staticmethod
    def log_app_button(lang: str = 'he') -> str:
        """Get app log button text."""
        return translator.get('admin.log_app_button', lang=lang)

    @staticmethod
    def log_error_button(lang: str = 'he') -> str:
        """Get error log button text."""
        return translator.get('admin.log_error_button', lang=lang)

    @staticmethod
    def log_not_found(log_file: str, lang: str = 'he') -> str:
        """Get log not found message."""
        return translator.get('admin.log_not_found', lang=lang, log_file=log_file)

    @staticmethod
    def log_sending(lang: str = 'he') -> str:
        """Get log sending message."""
        return translator.get('admin.log_sending', lang=lang)

    @staticmethod
    def log_sent_success(lang: str = 'he') -> str:
        """Get log sent success message."""
        return translator.get('admin.log_sent_success', lang=lang)

    @staticmethod
    def log_error(error: str, lang: str = 'he') -> str:
        """Get log error message."""
        return translator.get('admin.log_error', lang=lang, error=error)

    @staticmethod
    def restart_in_progress(lang: str = 'he') -> str:
        """Get restart in progress message."""
        return translator.get('admin.restart_in_progress', lang=lang)

    @staticmethod
    def restart_success(lang: str = 'he') -> str:
        """Get restart success message."""
        return translator.get('admin.restart_success', lang=lang)

    @staticmethod
    def restart_error(error: str, lang: str = 'he') -> str:
        """Get restart error message."""
        return translator.get('admin.restart_error', lang=lang, error=error)

    @staticmethod
    def debug_error(error: str, lang: str = 'he') -> str:
        """Get debug error message."""
        return translator.get('admin.debug_error', lang=lang, error=error)
