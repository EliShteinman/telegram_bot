"""
Authentication services - OAuth and credential management.

This module provides services for managing user authentication with Google Drive:
- OAuth 2.0 flow (authorization URL generation, token exchange)
- Credential persistence and retrieval
- Token refresh and validation
"""

from bot.helpers.sql_helper import SESSION
from bot.repositories.credential_repository import CredentialRepository
from bot.services.auth.credential_store import CredentialStore
from bot.services.auth.google_oauth_service import GoogleOAuthService


def create_credential_store() -> CredentialStore:
    """
    Factory function to create a CredentialStore with proper dependencies.

    Returns:
        CredentialStore instance with injected repository
    """
    repository = CredentialRepository(session=SESSION)
    return CredentialStore(repository=repository)


__all__ = [
    'GoogleOAuthService',
    'CredentialStore',
    'create_credential_store',
]
