"""
Unit tests for GoogleOAuthService.

These tests verify OAuth flow management, token exchange, and credential
refresh functionality with comprehensive mocking of Google libraries.
"""
from unittest.mock import MagicMock, Mock, patch

import pytest
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from bot.services.auth import GoogleOAuthService


class TestGoogleOAuthService:
    """Test suite for GoogleOAuthService."""

    @pytest.fixture
    def oauth_service(self):
        """Create a GoogleOAuthService instance for testing."""
        return GoogleOAuthService()

    @pytest.fixture
    def mock_flow(self):
        """Create a mock Flow object."""
        flow = Mock(spec=Flow)
        flow.authorization_url = Mock(
            return_value=('https://accounts.google.com/o/oauth2/auth?...', 'state123')
        )
        flow.fetch_token = Mock()
        flow.credentials = Mock(spec=Credentials)
        flow.credentials.token = 'access_token_123'
        flow.credentials.refresh_token = 'refresh_token_123'
        flow.credentials.scopes = ['https://www.googleapis.com/auth/drive']
        return flow

    @pytest.fixture
    def mock_credentials(self):
        """Create mock credentials."""
        creds = Mock(spec=Credentials)
        creds.token = 'access_token_123'
        creds.refresh_token = 'refresh_token_123'
        creds.scopes = ['https://www.googleapis.com/auth/drive']
        creds.expired = False
        return creds

    def test_initialization(self, oauth_service):
        """Test that service initializes with empty flow storage."""
        assert oauth_service._active_flows == {}

    @patch('bot.services.auth.google_oauth_service.Flow.from_client_config')
    def test_create_authorization_url(self, mock_from_client_config, oauth_service, mock_flow):
        """Test authorization URL generation."""
        mock_from_client_config.return_value = mock_flow

        url = oauth_service.create_authorization_url(user_id=123)

        # Verify URL was generated
        assert url == 'https://accounts.google.com/o/oauth2/auth?...'

        # Verify flow was stored
        assert 123 in oauth_service._active_flows
        assert oauth_service._active_flows[123] == mock_flow

        # Verify authorization_url was called with correct parameters
        mock_flow.authorization_url.assert_called_once_with(
            access_type='offline', prompt='consent', include_granted_scopes='true'
        )

    @patch('bot.services.auth.google_oauth_service.Flow.from_client_config')
    def test_create_authorization_url_multiple_users(
        self, mock_from_client_config, oauth_service, mock_flow
    ):
        """Test that multiple users can have concurrent OAuth flows."""
        mock_from_client_config.return_value = mock_flow

        url1 = oauth_service.create_authorization_url(user_id=123)
        url2 = oauth_service.create_authorization_url(user_id=456)

        # Both users should have flows
        assert 123 in oauth_service._active_flows
        assert 456 in oauth_service._active_flows

    @patch('bot.services.auth.google_oauth_service.Flow.from_client_config')
    @pytest.mark.asyncio
    async def test_exchange_code_success(
        self, mock_from_client_config, oauth_service, mock_flow
    ):
        """Test successful code exchange."""
        mock_from_client_config.return_value = mock_flow

        # Setup: Create auth URL first (stores flow)
        oauth_service.create_authorization_url(user_id=123)

        # Exchange code
        auth_response = 'http://localhost/?code=abc123&state=state123'
        creds = await oauth_service.exchange_code(
            user_id=123, authorization_response=auth_response
        )

        # Verify token was fetched
        mock_flow.fetch_token.assert_called_once_with(
            authorization_response=auth_response
        )

        # Verify credentials were returned
        assert creds == mock_flow.credentials
        assert creds.token == 'access_token_123'
        assert creds.refresh_token == 'refresh_token_123'

        # Verify flow was cleaned up
        assert 123 not in oauth_service._active_flows

    @pytest.mark.asyncio
    async def test_exchange_code_no_active_flow(self, oauth_service):
        """Test that exchange fails if no flow exists for user."""
        with pytest.raises(ValueError) as exc_info:
            await oauth_service.exchange_code(
                user_id=999, authorization_response='http://localhost/?code=...'
            )

        assert 'No active OAuth flow' in str(exc_info.value)

    @patch('bot.services.auth.google_oauth_service.Flow.from_client_config')
    @pytest.mark.asyncio
    async def test_exchange_code_cleans_up_on_failure(
        self, mock_from_client_config, oauth_service, mock_flow
    ):
        """Test that flow is cleaned up even if exchange fails."""
        mock_from_client_config.return_value = mock_flow
        mock_flow.fetch_token.side_effect = Exception('OAuth error')

        # Setup
        oauth_service.create_authorization_url(user_id=123)

        # Try to exchange (should fail)
        with pytest.raises(Exception):
            await oauth_service.exchange_code(
                user_id=123, authorization_response='http://localhost/?code=...'
            )

        # Flow should still be cleaned up
        assert 123 not in oauth_service._active_flows

    @pytest.mark.asyncio
    async def test_refresh_credentials_success(self, oauth_service, mock_credentials):
        """Test successful credential refresh."""
        mock_credentials.expired = True
        mock_credentials.refresh = Mock()

        refreshed = await oauth_service.refresh_credentials(mock_credentials)

        mock_credentials.refresh.assert_called_once()
        assert refreshed == mock_credentials

    @pytest.mark.asyncio
    async def test_refresh_credentials_no_refresh_token(self, oauth_service):
        """Test that refresh fails without refresh token."""
        creds = Mock(spec=Credentials)
        creds.refresh_token = None

        with pytest.raises(ValueError) as exc_info:
            await oauth_service.refresh_credentials(creds)

        assert 'no refresh token' in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_refresh_credentials_failure(self, oauth_service, mock_credentials):
        """Test handling of refresh failures."""
        mock_credentials.refresh = Mock(side_effect=Exception('Refresh error'))

        with pytest.raises(Exception):
            await oauth_service.refresh_credentials(mock_credentials)

    def test_cancel_flow_existing(self, oauth_service):
        """Test cancelling an existing flow."""
        # Create a flow
        oauth_service._active_flows[123] = Mock()

        cancelled = oauth_service.cancel_flow(user_id=123)

        assert cancelled is True
        assert 123 not in oauth_service._active_flows

    def test_cancel_flow_nonexistent(self, oauth_service):
        """Test cancelling a nonexistent flow."""
        cancelled = oauth_service.cancel_flow(user_id=999)

        assert cancelled is False

    def test_has_active_flow_true(self, oauth_service):
        """Test has_active_flow when flow exists."""
        oauth_service._active_flows[123] = Mock()

        assert oauth_service.has_active_flow(user_id=123) is True

    def test_has_active_flow_false(self, oauth_service):
        """Test has_active_flow when no flow exists."""
        assert oauth_service.has_active_flow(user_id=999) is False

    @patch('bot.services.auth.google_oauth_service.Flow.from_client_config')
    def test_create_flow_internal(self, mock_from_client_config, oauth_service):
        """Test internal _create_flow method."""
        mock_flow = Mock(spec=Flow)
        mock_from_client_config.return_value = mock_flow

        flow = oauth_service._create_flow()

        # Verify Flow was created with correct config
        mock_from_client_config.assert_called_once()
        args, kwargs = mock_from_client_config.call_args

        assert 'client_config' in kwargs
        assert 'scopes' in kwargs
        assert 'redirect_uri' in kwargs

        assert flow == mock_flow

    @patch('bot.services.auth.google_oauth_service.Flow.from_client_config')
    def test_create_flow_uses_settings(self, mock_from_client_config, oauth_service):
        """Test that _create_flow reads from settings."""
        mock_flow = Mock(spec=Flow)
        mock_from_client_config.return_value = mock_flow

        oauth_service._create_flow()

        args, kwargs = mock_from_client_config.call_args
        client_config = kwargs['client_config']

        # Verify settings were used (client_id and client_secret should be present)
        assert 'web' in client_config
        assert 'client_id' in client_config['web']
        assert 'client_secret' in client_config['web']
