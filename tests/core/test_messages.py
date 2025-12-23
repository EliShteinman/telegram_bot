"""
Tests for bot/core/messages.py

Tests validate that Messages class correctly provides static proxy methods to the i18n
system, ensuring all dynamic methods work properly with translation keys and variable
substitution. This is critical for Phase 1.4 i18n compliance.
"""

from unittest.mock import MagicMock, patch

import pytest

from bot.core.messages import Messages


@pytest.fixture
def mock_translator() -> MagicMock:
    """Create a mock translator."""
    mock = MagicMock()
    mock.get.return_value = 'Mock translation'
    return mock


class TestMessagesBasicMethods:
    """Test basic message methods without variable substitution."""

    def test_start_msg_calls_translator_with_correct_key(self, mock_translator: MagicMock) -> None:
        """Test that start_msg calls translator with correct key and parameters."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.start_msg(user_name='Alice', lang='he')

            mock_translator.get.assert_called_once_with(
                'general.start_msg', lang='he', user_name='Alice'
            )

    def test_not_auth_calls_translator(self, mock_translator: MagicMock) -> None:
        """Test that not_auth calls translator with correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.not_auth(lang='en')

            args = mock_translator.get.call_args
            assert 'auth.not_auth' in args[0]
            assert args[1]['lang'] == 'en'

    def test_already_auth_calls_translator(self, mock_translator: MagicMock) -> None:
        """Test that already_auth calls translator with correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.already_auth(lang='he')

            mock_translator.get.assert_called_once_with('auth.already_auth', lang='he')

    def test_went_wrong_calls_translator(self, mock_translator: MagicMock) -> None:
        """Test that went_wrong calls translator with correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.went_wrong(lang='he')

            mock_translator.get.assert_called_once_with('error.went_wrong', lang='he')


class TestMessagesWithVariableSubstitution:
    """Test message methods that use variable substitution."""

    def test_downloaded_successfully_with_variables(self, mock_translator: MagicMock) -> None:
        """Test that downloaded_successfully passes variables correctly."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.downloaded_successfully(filename='test.pdf', size='5 MB', lang='he')

            mock_translator.get.assert_called_once_with(
                'download.downloaded_successfully', lang='he', filename='test.pdf', size='5 MB'
            )

    def test_uploaded_successfully_with_variables(self, mock_translator: MagicMock) -> None:
        """Test that uploaded_successfully passes variables correctly."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.uploaded_successfully(
                name='document.pdf',
                url='https://drive.google.com/file/123',
                size='10 MB',
                lang='en',
            )

            mock_translator.get.assert_called_once_with(
                'upload.uploaded_successfully',
                lang='en',
                name='document.pdf',
                url='https://drive.google.com/file/123',
                size='10 MB',
            )

    def test_download_error_with_variables(self, mock_translator: MagicMock) -> None:
        """Test that download_error passes error and link correctly."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.download_error(error='Network timeout', link='https://example.com', lang='he')

            mock_translator.get.assert_called_once_with(
                'download.download_error',
                lang='he',
                error='Network timeout',
                link='https://example.com',
            )

    def test_file_not_found_message_with_file_id(self, mock_translator: MagicMock) -> None:
        """Test that file_not_found_message passes file_id correctly."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.file_not_found_message(file_id='ABC123', lang='en')

            mock_translator.get.assert_called_once_with(
                'error.file_not_found', lang='en', file_id='ABC123'
            )


class TestMessagesDefaultLanguage:
    """Test that messages default to Hebrew when lang not specified."""

    def test_start_msg_defaults_to_hebrew(self, mock_translator: MagicMock) -> None:
        """Test that start_msg defaults to Hebrew language."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.start_msg(user_name='Bob')

            args = mock_translator.get.call_args
            assert args[1]['lang'] == 'he'

    def test_help_msg_defaults_to_hebrew(self, mock_translator: MagicMock) -> None:
        """Test that help_msg defaults to Hebrew language."""
        mock_translator.get.return_value = 'Section text'

        with patch('bot.core.messages.translator', mock_translator):
            Messages.help_msg()

            calls = mock_translator.get.call_args_list
            for call in calls:
                assert call[1]['lang'] == 'he'

    def test_not_auth_defaults_to_hebrew(self, mock_translator: MagicMock) -> None:
        """Test that not_auth defaults to Hebrew language."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.not_auth()

            args = mock_translator.get.call_args
            assert args[1]['lang'] == 'he'


class TestMessagesHelpMethod:
    """Test the special help_msg method that returns a list."""

    def test_help_msg_returns_list(self, mock_translator: MagicMock) -> None:
        """Test that help_msg returns a list of strings."""
        mock_translator.get.return_value = 'Section'

        with patch('bot.core.messages.translator', mock_translator):
            result = Messages.help_msg(lang='he')

        assert isinstance(result, list)
        assert len(result) > 0

    def test_help_msg_includes_all_sections(self, mock_translator: MagicMock) -> None:
        """Test that help_msg includes all expected sections."""
        mock_translator.get.return_value = 'Section'

        with patch('bot.core.messages.translator', mock_translator):
            result = Messages.help_msg(lang='en')

        assert result[0] == '.'
        assert len(result) == 8

    def test_help_msg_calls_translator_for_each_section(self, mock_translator: MagicMock) -> None:
        """Test that help_msg calls translator for all sections."""
        mock_translator.get.return_value = 'Section text'

        with patch('bot.core.messages.translator', mock_translator):
            Messages.help_msg(lang='en')

        expected_keys = [
            'help.intro',
            'help.auth_section',
            'help.direct_links_section',
            'help.custom_folder_section',
            'help.delete_clone_section',
            'help.rules_section',
            'help.credits',
        ]

        calls = mock_translator.get.call_args_list
        called_keys = [call[0][0] for call in calls]

        for expected_key in expected_keys:
            assert expected_key in called_keys


class TestMessagesProgressMethods:
    """Test progress message methods with multiple variables."""

    def test_upload_progress_with_all_variables(self, mock_translator: MagicMock) -> None:
        """Test that upload_progress passes all progress variables."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.upload_progress(
                filename='video.mp4',
                current_size='50 MB',
                total_size='100 MB',
                speed='5 MB/s',
                eta='10s',
                percent='50%',
                progress_bar='▓▓▓▓▓░░░░░',
                lang='he',
            )

            mock_translator.get.assert_called_once()
            args = mock_translator.get.call_args
            assert args[0][0] == 'upload.upload_progress'
            assert args[1]['filename'] == 'video.mp4'
            assert args[1]['current_size'] == '50 MB'
            assert args[1]['total_size'] == '100 MB'
            assert args[1]['speed'] == '5 MB/s'
            assert args[1]['eta'] == '10s'
            assert args[1]['percent'] == '50%'
            assert args[1]['progress_bar'] == '▓▓▓▓▓░░░░░'

    def test_download_progress_telegram_with_all_variables(
        self, mock_translator: MagicMock
    ) -> None:
        """Test that download_progress_telegram passes all variables."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.download_progress_telegram(
                filename='document.pdf',
                current_size='25 MB',
                total_size='50 MB',
                speed='2 MB/s',
                eta='12s',
                percent='50%',
                progress_bar='▓▓▓▓▓░░░░░',
                lang='en',
            )

            args = mock_translator.get.call_args
            assert args[0][0] == 'download.download_progress_telegram'
            assert args[1]['lang'] == 'en'


class TestMessagesAuthMethods:
    """Test authentication-related message methods."""

    def test_auth_text_with_url(self, mock_translator: MagicMock) -> None:
        """Test that auth_text passes URL correctly."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.auth_text(url='https://oauth.example.com', lang='he')

            mock_translator.get.assert_called_once_with(
                'auth.auth_text', lang='he', url='https://oauth.example.com'
            )

    def test_flow_is_none_includes_command(self, mock_translator: MagicMock) -> None:
        """Test that flow_is_none includes the authorize command."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.flow_is_none(lang='en')

            args = mock_translator.get.call_args
            assert 'command' in args[1]

    def test_revoked_includes_command(self, mock_translator: MagicMock) -> None:
        """Test that revoked message includes the authorize command."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.revoked(lang='he')

            args = mock_translator.get.call_args
            assert 'command' in args[1]


class TestMessagesFolderMethods:
    """Test folder-related message methods."""

    def test_parent_set_success_with_folder_id(self, mock_translator: MagicMock) -> None:
        """Test that parent_set_success passes folder_id and command."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.parent_set_success(folder_id='FOLDER_123', lang='he')

            args = mock_translator.get.call_args
            assert args[0][0] == 'folder.parent_set_success'
            assert args[1]['folder_id'] == 'FOLDER_123'
            assert 'command' in args[1]

    def test_current_parent_with_folder_id(self, mock_translator: MagicMock) -> None:
        """Test that current_parent passes folder_id and command."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.current_parent(folder_id='FOLDER_456', lang='en')

            args = mock_translator.get.call_args
            assert args[0][0] == 'folder.current_parent'
            assert args[1]['folder_id'] == 'FOLDER_456'


class TestMessagesCloneMethods:
    """Test clone-related message methods."""

    def test_copied_successfully_with_all_fields(self, mock_translator: MagicMock) -> None:
        """Test that copied_successfully passes name, url, and size."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.copied_successfully(
                name='File.pdf', url='https://drive.google.com/123', size='10 MB', lang='he'
            )

            mock_translator.get.assert_called_once_with(
                'clone.copied_successfully',
                lang='he',
                name='File.pdf',
                url='https://drive.google.com/123',
                size='10 MB',
            )

    def test_clone_success_with_name_and_file_id(self, mock_translator: MagicMock) -> None:
        """Test that clone_success passes name and file_id."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.clone_success(name='Document', file_id='ABC123', lang='en')

            mock_translator.get.assert_called_once_with(
                'clone.clone_success', lang='en', name='Document', file_id='ABC123'
            )


class TestMessagesAdminMethods:
    """Test admin-related message methods."""

    def test_debug_status_active(self, mock_translator: MagicMock) -> None:
        """Test that debug_status_active calls correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.debug_status_active(lang='he')

            mock_translator.get.assert_called_once_with('admin.debug_status_active', lang='he')

    def test_log_selection(self, mock_translator: MagicMock) -> None:
        """Test that log_selection calls correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.log_selection(lang='en')

            mock_translator.get.assert_called_once_with('admin.log_selection', lang='en')

    def test_restart_in_progress(self, mock_translator: MagicMock) -> None:
        """Test that restart_in_progress calls correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.restart_in_progress(lang='he')

            mock_translator.get.assert_called_once_with('admin.restart_in_progress', lang='he')


class TestMessagesLanguageMethods:
    """Test language-related message methods."""

    def test_language_selection_with_current_lang_hebrew(self, mock_translator: MagicMock) -> None:
        """Test that language_selection formats Hebrew correctly."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.language_selection(current_lang='he', lang='he')

            args = mock_translator.get.call_args
            assert args[1]['language'] == 'עברית'

    def test_language_selection_with_current_lang_english(self, mock_translator: MagicMock) -> None:
        """Test that language_selection formats English correctly."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.language_selection(current_lang='en', lang='en')

            args = mock_translator.get.call_args
            assert args[1]['language'] == 'English'

    def test_language_changed(self, mock_translator: MagicMock) -> None:
        """Test that language_changed calls correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.language_changed(lang='en')

            mock_translator.get.assert_called_once_with('language.language_changed', lang='en')


class TestMessagesCommandDescriptions:
    """Test command description methods."""

    def test_command_start_desc(self, mock_translator: MagicMock) -> None:
        """Test that command_start_desc calls correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.command_start_desc(lang='he')

            mock_translator.get.assert_called_once_with('commands.start_desc', lang='he')

    def test_command_help_desc(self, mock_translator: MagicMock) -> None:
        """Test that command_help_desc calls correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.command_help_desc(lang='en')

            mock_translator.get.assert_called_once_with('commands.help_desc', lang='en')

    def test_command_download_desc(self, mock_translator: MagicMock) -> None:
        """Test that command_download_desc calls correct key."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.command_download_desc(lang='he')

            mock_translator.get.assert_called_once_with('commands.download_desc', lang='he')


class TestMessagesReturnValues:
    """Test that message methods return translator results."""

    def test_start_msg_returns_translator_result(self, mock_translator: MagicMock) -> None:
        """Test that start_msg returns the translated string."""
        mock_translator.get.return_value = 'שלום Alice!'

        with patch('bot.core.messages.translator', mock_translator):
            result = Messages.start_msg(user_name='Alice', lang='he')

        assert result == 'שלום Alice!'

    def test_not_auth_returns_translator_result(self, mock_translator: MagicMock) -> None:
        """Test that not_auth returns the translated string."""
        mock_translator.get.return_value = 'You are not authorized'

        with patch('bot.core.messages.translator', mock_translator):
            result = Messages.not_auth(lang='en')

        assert result == 'You are not authorized'


class TestMessagesEdgeCases:
    """Test edge cases and special scenarios."""

    def test_messages_handle_empty_strings(self, mock_translator: MagicMock) -> None:
        """Test that messages handle empty string parameters."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.download_error(error='', link='', lang='he')

            mock_translator.get.assert_called_once_with(
                'download.download_error', lang='he', error='', link=''
            )

    def test_messages_handle_special_characters(self, mock_translator: MagicMock) -> None:
        """Test that messages handle special characters in parameters."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.start_msg(user_name='Alice™️ <>&', lang='he')

            args = mock_translator.get.call_args
            assert args[1]['user_name'] == 'Alice™️ <>&'

    def test_messages_handle_unicode(self, mock_translator: MagicMock) -> None:
        """Test that messages handle Unicode characters."""
        with patch('bot.core.messages.translator', mock_translator):
            Messages.downloaded_successfully(filename='文件.pdf', size='5 MB', lang='he')

            args = mock_translator.get.call_args
            assert args[1]['filename'] == '文件.pdf'
