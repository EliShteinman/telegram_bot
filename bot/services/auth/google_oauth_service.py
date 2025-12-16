"""
Google OAuth Service - Manages OAuth 2.0 authentication flow for Google Drive.

This service encapsulates all OAuth-related logic, replacing the scattered
implementation previously found in plugins. It provides a clean, testable
interface for authentication operations.
"""
import logging
from typing import Dict, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from bot.core.config import settings

LOGGER = logging.getLogger(__name__)

# OAuth2 configuration constants
OAUTH_SCOPE = ['https://www.googleapis.com/auth/drive']
REDIRECT_URI = 'http://localhost/'


class GoogleOAuthService:
    """
    Service for managing Google OAuth 2.0 authentication flow.

    This service handles:
    - Authorization URL generation
    - OAuth code exchange for tokens
    - Credential refresh
    - Per-user flow state management

    Thread Safety:
        This service is not thread-safe due to the in-memory flow storage.
        In production, consider using a distributed cache (Redis) for flows.
    """

    def __init__(self) -> None:
        """Initialize the OAuth service with empty flow storage."""
        self._active_flows: Dict[int, Flow] = {}
        LOGGER.debug('GoogleOAuthService initialized')

    # ========== AUTHORIZATION URL ==========

    def create_authorization_url(self, user_id: int) -> str:
        """Generate an OAuth 2.0 authorization URL for a user."""
        self._log_auth_url_start(user_id)
        flow = self._create_flow()
        auth_url, state = self._generate_authorization_url(flow)
        self._store_flow(user_id, flow)
        self._log_auth_url_success(user_id, auth_url, state)
        return auth_url

    def _log_auth_url_start(self, user_id: int) -> None:
        """Log the start of auth URL generation."""
        LOGGER.debug(f'Creating OAuth flow for user {user_id}')

    def _generate_authorization_url(self, flow: Flow) -> Tuple[str, str]:
        """Generate authorization URL with offline access configuration."""
        auth_url_tuple = flow.authorization_url(
            access_type='offline',
            prompt='consent',
            include_granted_scopes='true',
        )
        return auth_url_tuple[0], auth_url_tuple[1]

    def _store_flow(self, user_id: int, flow: Flow) -> None:
        """Store flow for later token exchange."""
        self._active_flows[user_id] = flow

    def _log_auth_url_success(self, user_id: int, auth_url: str, state: str) -> None:
        """Log successful authorization URL generation."""
        LOGGER.info(
            f'Authorization URL generated for user {user_id}',
            extra={'user_id': user_id, 'state': state},
        )
        LOGGER.debug(f'Auth URL (first 50 chars): {auth_url[:50]}...')

    # ========== CODE EXCHANGE ==========

    async def exchange_code(
        self, user_id: int, authorization_response: str
    ) -> Credentials:
        """Exchange an authorization code for credentials."""
        self._log_exchange_start(user_id)

        try:
            flow = self._retrieve_and_validate_flow(user_id)
            credentials = self._fetch_token_from_flow(flow, authorization_response)
            self._log_exchange_success(user_id, credentials)
            return credentials
        except Exception as e:
            self._handle_exchange_error(e, user_id)
            raise  # For mypy
        finally:
            self._cleanup_flow(user_id)

    def _log_exchange_start(self, user_id: int) -> None:
        """Log the start of token exchange."""
        LOGGER.debug(f'Starting token exchange for user {user_id}')

    def _retrieve_and_validate_flow(self, user_id: int) -> Flow:
        """Retrieve stored flow and validate it exists."""
        flow = self._active_flows.get(user_id)
        if not flow:
            self._raise_missing_flow_error(user_id)
        return flow  # type: ignore[return-value]

    def _raise_missing_flow_error(self, user_id: int) -> None:
        """Raise error for missing flow."""
        LOGGER.error(
            f'Token exchange attempted but no flow found for user {user_id}. '
            'Flow may have expired or auth was never initiated.',
            extra={'user_id': user_id},
        )
        raise ValueError(
            f'No active OAuth flow for user {user_id}. '
            'Please restart authentication process.'
        )

    def _fetch_token_from_flow(self, flow: Flow, authorization_response: str) -> Credentials:
        """Fetch token from authorization response."""
        LOGGER.debug('Fetching token from authorization response')
        flow.fetch_token(authorization_response=authorization_response)
        return flow.credentials

    def _log_exchange_success(self, user_id: int, credentials: Credentials) -> None:
        """Log successful token exchange."""
        LOGGER.debug(
            f'Token exchange successful for user {user_id}: '
            f'has_refresh_token={credentials.refresh_token is not None}, '
            f'scopes={credentials.scopes}'
        )
        LOGGER.info(
            f'User {user_id} authenticated successfully',
            extra={
                'user_id': user_id,
                'has_refresh_token': credentials.refresh_token is not None,
            },
        )

    def _handle_exchange_error(self, error: Exception, user_id: int) -> None:
        """Handle errors during token exchange."""
        LOGGER.error(
            f'Token exchange failed for user {user_id}: {error}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(error).__name__},
        )

    def _cleanup_flow(self, user_id: int) -> None:
        """Clean up flow from memory after exchange attempt."""
        if user_id in self._active_flows:
            del self._active_flows[user_id]
            LOGGER.debug(f'Cleaned up OAuth flow for user {user_id}')

    # ========== CREDENTIAL REFRESH ==========

    async def refresh_credentials(self, credentials: Credentials) -> Credentials:
        """Refresh expired credentials using the refresh token."""
        self._log_refresh_start()
        self._validate_has_refresh_token(credentials)

        try:
            refreshed_credentials = self._execute_credential_refresh(credentials)
            self._log_refresh_success()
            return refreshed_credentials
        except Exception as e:
            self._handle_refresh_error(e)
            raise  # For mypy

    def _log_refresh_start(self) -> None:
        """Log the start of credential refresh."""
        LOGGER.debug('Refreshing expired credentials')

    def _validate_has_refresh_token(self, credentials: Credentials) -> None:
        """Validate that credentials have a refresh token."""
        if not credentials.refresh_token:
            LOGGER.error('Attempted to refresh credentials without refresh token')
            raise ValueError(
                'Cannot refresh credentials: no refresh token available. '
                'User must re-authenticate.'
            )

    def _execute_credential_refresh(self, credentials: Credentials) -> Credentials:
        """Execute the credential refresh operation."""
        request = Request()  # type: ignore[no-untyped-call]
        credentials.refresh(request)
        return credentials

    def _log_refresh_success(self) -> None:
        """Log successful credential refresh."""
        LOGGER.info('Credentials refreshed successfully')

    def _handle_refresh_error(self, error: Exception) -> None:
        """Handle errors during credential refresh."""
        LOGGER.error(
            f'Failed to refresh credentials: {error}',
            exc_info=True,
            extra={'error_type': type(error).__name__},
        )

    # ========== FLOW MANAGEMENT ==========

    def cancel_flow(self, user_id: int) -> bool:
        """Cancel an active OAuth flow for a user."""
        if user_id in self._active_flows:
            del self._active_flows[user_id]
            LOGGER.info(f'Cancelled OAuth flow for user {user_id}')
            return True
        LOGGER.debug(f'No active flow to cancel for user {user_id}')
        return False

    def has_active_flow(self, user_id: int) -> bool:
        """Check if a user has an active OAuth flow."""
        return user_id in self._active_flows

    # ========== FLOW CREATION ==========

    def _create_flow(self) -> Flow:
        """Create a new OAuth 2.0 flow instance."""
        LOGGER.debug('Creating new OAuth2 flow instance')
        client_config = self._build_client_config()
        flow = self._build_flow_from_config(client_config)
        LOGGER.debug(f'OAuth2 flow created: scopes={OAUTH_SCOPE}')
        return flow

    def _build_client_config(self) -> Dict[str, Dict[str, str]]:
        """Build client configuration from settings."""
        return {
            'web': {
                'client_id': settings.G_DRIVE_CLIENT_ID,
                'client_secret': settings.G_DRIVE_CLIENT_SECRET,
                'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
                'token_uri': 'https://oauth2.googleapis.com/token',
                'redirect_uris': [REDIRECT_URI],
            }
        }

    def _build_flow_from_config(self, client_config: Dict[str, Dict[str, str]]) -> Flow:
        """Build Flow instance from client configuration."""
        return Flow.from_client_config(
            client_config=client_config,
            scopes=OAUTH_SCOPE,
            redirect_uri=REDIRECT_URI,
        )
