"""
Tests for bot/core/constants.py

Tests validate that BotCommands class correctly defines all command aliases
and that command definitions remain consistent.
"""

from bot.core.constants import BotCommands


class TestBotCommandsDefinition:
    """Test that BotCommands class defines all required commands."""

    def test_download_commands_defined(self) -> None:
        """Test that Download command has correct aliases."""
        assert BotCommands.Download == ['download', 'dl']

    def test_authorize_commands_defined(self) -> None:
        """Test that Authorize command has correct aliases."""
        assert BotCommands.Authorize == ['auth', 'authorize']

    def test_setfolder_commands_defined(self) -> None:
        """Test that SetFolder command has correct aliases."""
        assert BotCommands.SetFolder == ['setfolder', 'setfl']

    def test_revoke_commands_defined(self) -> None:
        """Test that Revoke command has correct aliases."""
        assert BotCommands.Revoke == ['revoke']

    def test_clone_commands_defined(self) -> None:
        """Test that Clone command has correct aliases."""
        assert BotCommands.Clone == ['copy', 'clone']

    def test_delete_commands_defined(self) -> None:
        """Test that Delete command has correct aliases."""
        assert BotCommands.Delete == ['delete', 'del']

    def test_emptytrash_commands_defined(self) -> None:
        """Test that EmptyTrash command has correct aliases."""
        assert BotCommands.EmptyTrash == ['emptytrash']

    def test_ytdl_commands_defined(self) -> None:
        """Test that YtDl command has correct aliases."""
        assert BotCommands.YtDl == ['ytdl']

    def test_language_commands_defined(self) -> None:
        """Test that Language command has correct aliases."""
        assert BotCommands.Language == ['lang', 'language']


class TestBotCommandsTypes:
    """Test that all command definitions are lists of strings."""

    def test_download_is_list(self) -> None:
        """Test that Download is a list."""
        assert isinstance(BotCommands.Download, list)

    def test_authorize_is_list(self) -> None:
        """Test that Authorize is a list."""
        assert isinstance(BotCommands.Authorize, list)

    def test_setfolder_is_list(self) -> None:
        """Test that SetFolder is a list."""
        assert isinstance(BotCommands.SetFolder, list)

    def test_all_commands_are_strings(self) -> None:
        """Test that all command aliases are strings."""
        commands = [
            BotCommands.Download,
            BotCommands.Authorize,
            BotCommands.SetFolder,
            BotCommands.Revoke,
            BotCommands.Clone,
            BotCommands.Delete,
            BotCommands.EmptyTrash,
            BotCommands.YtDl,
            BotCommands.Language,
        ]

        for command_list in commands:
            for alias in command_list:
                assert isinstance(alias, str)

    def test_all_commands_non_empty(self) -> None:
        """Test that all command aliases are non-empty strings."""
        commands = [
            BotCommands.Download,
            BotCommands.Authorize,
            BotCommands.SetFolder,
            BotCommands.Revoke,
            BotCommands.Clone,
            BotCommands.Delete,
            BotCommands.EmptyTrash,
            BotCommands.YtDl,
            BotCommands.Language,
        ]

        for command_list in commands:
            assert len(command_list) > 0
            for alias in command_list:
                assert len(alias) > 0


class TestBotCommandsImmutability:
    """Test that command definitions are consistent and immutable."""

    def test_primary_commands_are_first_in_list(self) -> None:
        """Test that primary command is always the first alias."""
        assert BotCommands.Download[0] == 'download'
        assert BotCommands.Authorize[0] == 'auth'
        assert BotCommands.SetFolder[0] == 'setfolder'
        assert BotCommands.Revoke[0] == 'revoke'
        assert BotCommands.Clone[0] == 'copy'
        assert BotCommands.Delete[0] == 'delete'
        assert BotCommands.EmptyTrash[0] == 'emptytrash'
        assert BotCommands.YtDl[0] == 'ytdl'
        assert BotCommands.Language[0] == 'lang'

    def test_all_aliases_lowercase(self) -> None:
        """Test that all command aliases are lowercase."""
        commands = [
            BotCommands.Download,
            BotCommands.Authorize,
            BotCommands.SetFolder,
            BotCommands.Revoke,
            BotCommands.Clone,
            BotCommands.Delete,
            BotCommands.EmptyTrash,
            BotCommands.YtDl,
            BotCommands.Language,
        ]

        for command_list in commands:
            for alias in command_list:
                assert alias == alias.lower()
