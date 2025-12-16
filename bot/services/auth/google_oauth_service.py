"""
Google OAuth Service - Manages OAuth 2.0 authentication flow for Google Drive.

This service encapsulates all OAuth-related logic, replacing the scattered
implementation previously found in plugins. It provides a clean, testable
interface for authentication operations.
"""
import logging
from typing import Dict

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

    The service maintains per-user OAuth flows in memory to handle the
    asynchronous nature of the OAuth flow (user clicks link, comes back later).

    Example Usage:
        ```python
        oauth_service = GoogleOAuthService()

        # Step 1: Generate auth URL for user
        auth_url = oauth_service.create_authorization_url(user_id=123)
        # Send auth_url to user via Telegram

        # Step 2: User completes OAuth, sends back code
        credentials = await oauth_service.exchange_code(
            user_id=123,
            authorization_response="http://localhost/?code=..."
        )

        # Step 3: Save credentials for future use
        # (handled by CredentialStore)
        ```

    Thread Safety:
        This service is not thread-safe due to the in-memory flow storage.
        In production, consider using a distributed cache (Redis) for flows.
    """

    def __init__(self) -> None:
        """Initialize the OAuth service with empty flow storage."""
        # Per-user OAuth flow storage: user_id -> Flow
        # This allows multiple users to authenticate concurrently
        self._active_flows: Dict[int, Flow] = {}

        LOGGER.debug('GoogleOAuthService initialized')

    def create_authorization_url(self, user_id: int) -> str:
        """
        Generate an OAuth 2.0 authorization URL for a user.

        This method creates a new OAuth flow and stores it for later use
        during token exchange. The user must visit the returned URL to
        grant permissions.

        Args:
            user_id: Telegram user ID to associate with this flow

        Returns:
            Authorization URL that the user should visit

        Example:
            ```python
            url = oauth_service.create_authorization_url(user_id=123)
            # url = "https://accounts.google.com/o/oauth2/auth?..."
            ```

        Observability:
            - DEBUG: Flow creation details
            - INFO: Authorization URL generated for user
        """
        LOGGER.debug(f'Creating OAuth flow for user {user_id}')

        # Create new OAuth flow
        flow = self._create_flow()

        # Generate authorization URL with offline access (to get refresh token)
        auth_url_tuple = flow.authorization_url(
            access_type='offline',  # Request refresh token
            prompt='consent',  # Force consent screen to ensure refresh token
            include_granted_scopes='true',  # Incremental authorization
        )
        auth_url: str = auth_url_tuple[0]
        state: str = auth_url_tuple[1]

        # Store flow for later token exchange
        self._active_flows[user_id] = flow

        LOGGER.info(
            f'Authorization URL generated for user {user_id}',
            extra={'user_id': user_id, 'state': state},
        )
        LOGGER.debug(f'Auth URL (first 50 chars): {auth_url[:50]}...')

        return auth_url

    async def exchange_code(
        self, user_id: int, authorization_response: str
    ) -> Credentials:
        """
        Exchange an authorization code for credentials.

        After the user visits the authorization URL and grants permissions,
        they are redirected to the redirect URI with an authorization code.
        This method exchanges that code for access and refresh tokens.

        Args:
            user_id: Telegram user ID
            authorization_response: Full redirect URL from OAuth flow
                (e.g., "http://localhost/?code=...&state=...")

        Returns:
            Google OAuth2 Credentials with access and refresh tokens

        Raises:
            ValueError: If no active flow exists for this user (expired/not initiated)
            google.auth.exceptions.OAuthError: If code exchange fails

        Example:
            ```python
            creds = await oauth_service.exchange_code(
                user_id=123,
                authorization_response="http://localhost/?code=4/abc123..."
            )
            # creds.token = "ya29.xxx"
            # creds.refresh_token = "1//xxx"
            ```

        Observability:
            - DEBUG: Token exchange initiated, credentials obtained
            - INFO: Successful authentication for user
            - ERROR: Token exchange failures (with exception details)
        """
        LOGGER.debug(f'Starting token exchange for user {user_id}')

        # Retrieve stored flow
        flow = self._active_flows.get(user_id)
        if not flow:
            LOGGER.error(
                f'Token exchange attempted but no flow found for user {user_id}. '
                'Flow may have expired or auth was never initiated.',
                extra={'user_id': user_id},
            )
            raise ValueError(
                f'No active OAuth flow for user {user_id}. '
                'Please restart authentication process.'
            )

        try:
            # Exchange authorization response for tokens
            LOGGER.debug('Fetching token from authorization response')
            flow.fetch_token(authorization_response=authorization_response)

            credentials: Credentials = flow.credentials

            # Log credential metadata (NOT the actual tokens!)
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

            return credentials

        except Exception as e:
            LOGGER.error(
                f'Token exchange failed for user {user_id}: {e}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(e).__name__},
            )
            raise

        finally:
            # Clean up: Remove flow from memory after exchange attempt
            if user_id in self._active_flows:
                del self._active_flows[user_id]
                LOGGER.debug(f'Cleaned up OAuth flow for user {user_id}')

    async def refresh_credentials(self, credentials: Credentials) -> Credentials:
        """
        Refresh expired credentials using the refresh token.

        Google access tokens expire after 1 hour. This method uses the
        refresh token (which doesn't expire) to obtain a new access token.

        Args:
            credentials: Existing credentials with a refresh token

        Returns:
            Updated credentials with a new access token

        Raises:
            google.auth.exceptions.RefreshError: If refresh fails
            ValueError: If credentials don't have a refresh token

        Example:
            ```python
            if creds.expired:
                creds = await oauth_service.refresh_credentials(creds)
            ```

        Observability:
            - DEBUG: Refresh initiated
            - INFO: Credentials refreshed successfully
            - ERROR: Refresh failures
        """
        LOGGER.debug('Refreshing expired credentials')

        if not credentials.refresh_token:
            LOGGER.error('Attempted to refresh credentials without refresh token')
            raise ValueError(
                'Cannot refresh credentials: no refresh token available. '
                'User must re-authenticate.'
            )

        try:
            request = Request()  # type: ignore[no-untyped-call]
            credentials.refresh(request)
            LOGGER.info('Credentials refreshed successfully')
            return credentials

        except Exception as e:
            LOGGER.error(
                f'Failed to refresh credentials: {e}',
                exc_info=True,
                extra={'error_type': type(e).__name__},
            )
            raise

    def cancel_flow(self, user_id: int) -> bool:
        """
        Cancel an active OAuth flow for a user.

        This is useful if the user wants to restart the authentication
        process or if the flow has expired.

        Args:
            user_id: Telegram user ID

        Returns:
            True if a flow was cancelled, False if no flow existed

        Example:
            ```python
            cancelled = oauth_service.cancel_flow(user_id=123)
            ```
        """
        if user_id in self._active_flows:
            del self._active_flows[user_id]
            LOGGER.info(f'Cancelled OAuth flow for user {user_id}')
            return True

        LOGGER.debug(f'No active flow to cancel for user {user_id}')
        return False

    def has_active_flow(self, user_id: int) -> bool:
        """
        Check if a user has an active OAuth flow.

        Args:
            user_id: Telegram user ID

        Returns:
            True if an active flow exists, False otherwise
        """
        return user_id in self._active_flows

    def _create_flow(self) -> Flow:
        """
        Create a new OAuth 2.0 flow instance.

        This is an internal method that encapsulates the Flow creation logic.
        It reads OAuth credentials from settings and configures the flow.

        Returns:
            Configured Flow instance

        Raises:
            ValueError: If OAuth client credentials are invalid
        """
        LOGGER.debug('Creating new OAuth2 flow instance')

        # Build client config from settings
        client_config = {
            'web': {
                'client_id': settings.G_DRIVE_CLIENT_ID,
                'client_secret': settings.G_DRIVE_CLIENT_SECRET,
                'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
                'token_uri': 'https://oauth2.googleapis.com/token',
                'redirect_uris': [REDIRECT_URI],
            }
        }

        flow = Flow.from_client_config(
            client_config=client_config,
            scopes=OAUTH_SCOPE,
            redirect_uri=REDIRECT_URI,
        )

        LOGGER.debug(f'OAuth2 flow created: scopes={OAUTH_SCOPE}')
        return flow
