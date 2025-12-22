"""
Tests for bot/plugins/authorize.py

Tests validate OAuth2 authorization handlers with global state management,
credential store integration, and token exchange flows.
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest


@pytest.fixture
def mock_client() -> AsyncMock:
    """Create mock Pyrogram Client."""
    return AsyncMock()


@pytest.fixture
def mock_message() -> AsyncMock:
    """Create mock Pyrogram Message."""
    message = AsyncMock()
    message.from_user = Mock()
    message.from_user.id = 12345
    message.command = ['auth']
    message.text = 'http://localhost/?code=test_code&state=test_state'
    message.reply_text = AsyncMock()
    return message


class TestAuthHandler:
    """Test _auth handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.create_credential_store')
    @patch('bot.plugins.authorize.Messages.already_auth')
    async def test_shows_already_authorized_when_creds_exist(
        self,
        mock_msg: Mock,
        mock_cred_store_factory: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows already authorized when credentials exist."""
        from bot.plugins.authorize import _auth

        mock_get_lang.return_value = 'he'
        mock_msg.return_value = 'Already authorized'

        mock_creds = Mock()
        mock_creds.expired = False
        mock_creds.refresh_token = 'refresh_token'

        mock_store = AsyncMock()
        mock_store.get = AsyncMock(return_value=mock_creds)
        mock_cred_store_factory.return_value = mock_store

        await _auth(mock_client, mock_message)

        mock_message.reply_text.assert_called_once_with('Already authorized', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.create_credential_store')
    @patch('bot.plugins.authorize.create_flow')
    @patch('bot.plugins.authorize.auth_states', {})
    @patch('bot.plugins.authorize.Messages.auth_text')
    async def test_creates_new_flow_when_no_creds(
        self,
        mock_msg: Mock,
        mock_create_flow: Mock,
        mock_cred_store_factory: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler creates new OAuth flow when no credentials."""
        from bot.plugins.authorize import _auth, auth_states

        mock_get_lang.return_value = 'en'
        mock_msg.return_value = 'Click to authorize'

        mock_store = AsyncMock()
        mock_store.get = AsyncMock(return_value=None)
        mock_cred_store_factory.return_value = mock_store

        mock_flow = Mock()
        mock_flow.authorization_url = Mock(return_value=('https://auth.url', 'state'))
        mock_create_flow.return_value = mock_flow

        await _auth(mock_client, mock_message)

        mock_create_flow.assert_called_once()
        assert 12345 in auth_states
        mock_message.reply_text.assert_called_once()

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.create_credential_store')
    @patch('bot.plugins.authorize.Messages.already_auth')
    async def test_refreshes_expired_credentials(
        self,
        mock_msg: Mock,
        mock_cred_store_factory: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler refreshes expired credentials."""
        from bot.plugins.authorize import _auth

        mock_get_lang.return_value = 'he'
        mock_msg.return_value = 'Already authorized'

        mock_creds = Mock()
        mock_creds.expired = True
        mock_creds.refresh_token = 'refresh_token'
        mock_creds.refresh = Mock()

        mock_store = AsyncMock()
        mock_store.get = AsyncMock(return_value=mock_creds)
        mock_store.save = AsyncMock()
        mock_cred_store_factory.return_value = mock_store

        await _auth(mock_client, mock_message)

        mock_creds.refresh.assert_called_once()
        mock_store.save.assert_called_once_with(12345, mock_creds)


class TestRevokeHandler:
    """Test _revoke handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.create_credential_store')
    @patch('bot.plugins.authorize.Messages.revoked')
    async def test_revokes_credentials_successfully(
        self,
        mock_msg: Mock,
        mock_cred_store_factory: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler revokes credentials successfully."""
        from bot.plugins.authorize import _revoke

        mock_get_lang.return_value = 'he'
        mock_msg.return_value = 'Authorization revoked'

        mock_store = AsyncMock()
        mock_store.delete = AsyncMock(return_value=True)
        mock_cred_store_factory.return_value = mock_store

        await _revoke(mock_client, mock_message)

        mock_store.delete.assert_called_once_with(12345)
        mock_message.reply_text.assert_called_once_with('Authorization revoked', quote=True)

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.create_credential_store')
    @patch('bot.plugins.authorize.LOGGER')
    async def test_handles_revoke_error_gracefully(
        self,
        mock_logger: Mock,
        mock_cred_store_factory: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler handles revoke errors gracefully."""
        from bot.plugins.authorize import _revoke

        mock_get_lang.return_value = 'en'

        mock_store = AsyncMock()
        mock_store.delete = AsyncMock(side_effect=Exception('Database error'))
        mock_cred_store_factory.return_value = mock_store

        with patch('bot.plugins.authorize.Messages'):
            await _revoke(mock_client, mock_message)

        mock_logger.error.assert_called_once()


class TestTokenHandler:
    """Test _token handler function."""

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.auth_states')
    async def test_ignores_short_messages(
        self,
        mock_states: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler ignores messages shorter than 20 characters."""
        from bot.plugins.authorize import _token

        mock_get_lang.return_value = 'he'
        mock_message.text = 'short'

        await _token(mock_client, mock_message)

        mock_message.reply_text.assert_not_called()

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.create_credential_store')
    @patch('bot.plugins.authorize.Messages.checking_code')
    @patch('bot.plugins.authorize.Messages.auth_successfully')
    async def test_processes_full_authorization_url(
        self,
        mock_success_msg: Mock,
        mock_checking_msg: Mock,
        mock_cred_store_factory: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler processes full authorization URL with state."""
        from bot.plugins.authorize import _token, auth_states

        mock_get_lang.return_value = 'he'
        mock_checking_msg.return_value = 'Checking code...'
        mock_success_msg.return_value = 'Authorization successful'
        mock_message.text = 'http://localhost/?code=test_code&state=test_state'

        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        mock_flow = Mock()
        mock_creds = Mock()
        mock_creds.refresh_token = 'refresh_token'
        mock_creds.scopes = ['drive']
        mock_flow.fetch_token = Mock()
        mock_flow.credentials = mock_creds

        auth_states[12345] = mock_flow

        mock_store = AsyncMock()
        mock_store.save = AsyncMock(return_value=True)
        mock_cred_store_factory.return_value = mock_store

        await _token(mock_client, mock_message)

        mock_flow.fetch_token.assert_called_once()
        mock_store.save.assert_called_once_with(12345, mock_creds)
        assert 12345 not in auth_states

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.Messages.checking_code')
    @patch('bot.plugins.authorize.Messages.session_expired')
    async def test_shows_session_expired_when_no_flow(
        self,
        mock_expired_msg: Mock,
        mock_checking_msg: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test that handler shows session expired when no flow exists."""
        from bot.plugins.authorize import _token, auth_states

        mock_get_lang.return_value = 'en'
        mock_checking_msg.return_value = 'Checking...'
        mock_expired_msg.return_value = 'Session expired. Use /auth'
        mock_message.text = 'http://localhost/?code=test_code'

        sent_message = AsyncMock()
        mock_message.reply_text = AsyncMock(return_value=sent_message)

        auth_states.clear()

        await _token(mock_client, mock_message)

        mock_message.reply_text.assert_called()
        call_args = mock_message.reply_text.call_args_list
        assert any('Session expired' in str(call) for call in call_args)


class TestCreateFlow:
    """Test create_flow function."""

    @patch('bot.plugins.authorize.Flow.from_client_config')
    @patch('bot.plugins.authorize.LOGGER')
    def test_creates_oauth_flow_with_correct_config(
        self, mock_logger: Mock, mock_flow_class: Mock
    ) -> None:
        """Test that create_flow creates OAuth flow with correct configuration."""
        from bot.plugins.authorize import create_flow

        mock_flow = Mock()
        mock_flow.authorization_url = Mock(return_value=('url', 'state'))
        mock_flow_class.return_value = mock_flow

        with patch('bot.plugins.authorize.G_DRIVE_CLIENT_ID', 'test_client_id'):
            with patch('bot.plugins.authorize.G_DRIVE_CLIENT_SECRET', 'test_secret'):
                result = create_flow()

        assert result is mock_flow
        mock_flow_class.assert_called_once()
        call_kwargs = mock_flow_class.call_args[1]
        assert 'client_config' in call_kwargs
        assert call_kwargs['scopes'] == ['https://www.googleapis.com/auth/drive']


class TestGlobalAuthStates:
    """Test global auth_states dictionary management."""

    def test_auth_states_is_dictionary(self) -> None:
        """Test that auth_states is a dictionary."""
        from bot.plugins.authorize import auth_states

        assert isinstance(auth_states, dict)

    @patch('bot.plugins.authorize.auth_states', {})
    def test_can_add_and_remove_from_auth_states(self) -> None:
        """Test that can add and remove flows from auth_states."""
        from bot.plugins.authorize import auth_states

        mock_flow = Mock()
        auth_states[12345] = mock_flow

        assert 12345 in auth_states
        assert auth_states[12345] is mock_flow

        del auth_states[12345]
        assert 12345 not in auth_states


class TestIntegrationScenarios:
    """Test integration scenarios."""

    @pytest.mark.asyncio
    @patch('bot.plugins.authorize.get_user_lang')
    @patch('bot.plugins.authorize.create_credential_store')
    @patch('bot.plugins.authorize.create_flow')
    @patch('bot.plugins.authorize.auth_states', {})
    async def test_complete_authorization_flow(
        self,
        mock_create_flow: Mock,
        mock_cred_store_factory: Mock,
        mock_get_lang: Mock,
        mock_client: AsyncMock,
        mock_message: AsyncMock,
    ) -> None:
        """Test complete authorization flow from start to token exchange."""
        from bot.plugins.authorize import _auth, _token, auth_states

        mock_get_lang.return_value = 'en'

        mock_store = AsyncMock()
        mock_store.get = AsyncMock(return_value=None)
        mock_store.save = AsyncMock(return_value=True)
        mock_cred_store_factory.return_value = mock_store

        mock_flow = Mock()
        mock_flow.authorization_url = Mock(return_value=('https://auth.url', 'state'))
        mock_creds = Mock()
        mock_creds.refresh_token = 'token'
        mock_creds.scopes = ['drive']
        mock_flow.fetch_token = Mock()
        mock_flow.credentials = mock_creds
        mock_create_flow.return_value = mock_flow

        with patch('bot.plugins.authorize.Messages'):
            await _auth(mock_client, mock_message)

            assert 12345 in auth_states

            mock_message.text = 'http://localhost/?code=test_code&state=test_state'
            sent_message = AsyncMock()
            mock_message.reply_text = AsyncMock(return_value=sent_message)

            await _token(mock_client, mock_message)

            assert 12345 not in auth_states
            mock_store.save.assert_called_once()
