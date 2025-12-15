"""
OAuth2 authorization handler for Google Drive API
Migrated from deprecated oauth2client to modern google-auth libraries
"""
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot import G_DRIVE_CLIENT_ID, G_DRIVE_CLIENT_SECRET, LOGGER
from bot.config import BotCommands, Messages
from bot.helpers.sql_helper import gDriveDB
from bot.helpers.utils import CustomFilters

# OAuth2 configuration
OAUTH_SCOPE = ['https://www.googleapis.com/auth/drive']
REDIRECT_URI = 'http://localhost/'

# Global flow instance (temporary storage during auth process)
flow = None


def create_flow() -> Flow:
    """
    Creates a new OAuth2 flow instance

    Returns:
        Flow: Configured OAuth2 flow for Google Drive
    """
    LOGGER.debug('Creating new OAuth2 flow')
    client_config = {
        'web': {
            'client_id': G_DRIVE_CLIENT_ID,
            'client_secret': G_DRIVE_CLIENT_SECRET,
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

    # Request offline access to get refresh token
    flow.authorization_url(
        access_type='offline',
        prompt='consent',  # Force consent screen to get refresh token
        include_granted_scopes='true',
    )

    LOGGER.debug(f'OAuth2 flow created successfully: scopes={OAUTH_SCOPE}')
    return flow


@Client.on_message(filters.private & filters.incoming & filters.command(BotCommands.Authorize))
async def _auth(client, message):
    """
    Handles the authorization process with comprehensive logging

    If user is already authorized, attempts to refresh credentials.
    If not, generates authorization URL and sends it to the user.
    """
    user_id = message.from_user.id
    LOGGER.info(f'Authorization requested by user {user_id}')
    LOGGER.debug(f'_auth called: user_id={user_id}, command={message.command}')

    # Check if user already has credentials
    creds = gDriveDB.search(user_id)

    if creds is not None:
        LOGGER.debug(f'Found existing credentials for user {user_id}')
        try:
            # Attempt to refresh existing credentials
            LOGGER.info(f'Attempting to refresh credentials for user {user_id}')
            if creds.expired and creds.refresh_token:
                LOGGER.debug('Credentials expired, refreshing with refresh_token')
                creds.refresh(Request())
                gDriveDB._set(user_id, creds)
                LOGGER.info(f'Credentials refreshed successfully for user {user_id}')
                await message.reply_text(Messages.ALREADY_AUTH, quote=True)
            else:
                LOGGER.debug('Credentials still valid, no refresh needed')
                await message.reply_text(Messages.ALREADY_AUTH, quote=True)

        except Exception as e:
            LOGGER.error(
                f'Failed to refresh credentials for user {user_id}: {e}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(e).__name__},
            )
            await message.reply_text(
                f'**שגיאה בעדכון אישורים:** ```{e}```\n'
                f'אנא נסה להרשות מחדש עם /{BotCommands.Authorize[0]}',
                quote=True,
            )
    else:
        LOGGER.info(f'No existing credentials for user {user_id}, starting new auth flow')
        global flow
        try:
            # Create new OAuth flow
            flow = create_flow()
            auth_url, _ = flow.authorization_url()

            LOGGER.info(f'Authorization URL generated for user {user_id}')
            LOGGER.debug(f'Auth URL: {auth_url[:50]}...')  # Log first 50 chars only

            await message.reply_text(
                text=Messages.AUTH_TEXT.format(auth_url),
                quote=True,
                reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton('קישור הרשאה', url=auth_url)]]
                ),
            )

        except Exception as e:
            LOGGER.error(
                f'Failed to create OAuth flow for user {user_id}: {e}',
                exc_info=True,
                extra={'user_id': user_id, 'error_type': type(e).__name__},
            )
            await message.reply_text(f'**שגיאה:** ```{e}```', quote=True)


@Client.on_message(
    filters.private
    & filters.incoming
    & filters.command(BotCommands.Revoke)
    & CustomFilters.auth_users
)
async def _revoke(client, message):
    """
    Handles revocation of authorization

    Clears user's credentials from database with comprehensive logging.
    """
    user_id = message.from_user.id
    LOGGER.info(f'Revocation requested by user {user_id}')
    LOGGER.debug(f'_revoke called: user_id={user_id}')

    try:
        # Clear credentials from database
        success = gDriveDB._clear(user_id)
        if success:
            LOGGER.info(f'Authorization revoked successfully for user {user_id}')
            await message.reply_text(Messages.REVOKED, quote=True)
        else:
            LOGGER.warning(f'No credentials found to revoke for user {user_id}')
            await message.reply_text(Messages.REVOKED, quote=True)

    except Exception as e:
        LOGGER.error(
            f'Failed to revoke authorization for user {user_id}: {e}',
            exc_info=True,
            extra={'user_id': user_id, 'error_type': type(e).__name__},
        )
        await message.reply_text(f'**שגיאה:** ```{e}```', quote=True)


@Client.on_message(filters.private & filters.incoming & filters.text & ~CustomFilters.auth_users)
async def _token(client, message):
    """
    Handles OAuth token exchange process with comprehensive logging

    Extracts authorization code from redirect URL and exchanges it for credentials.
    """
    try:
        if '?code=' in message.text or 'localhost/?code=' in message.text:
            LOGGER.debug(f'Potential auth code detected in message from user {message.from_user.id}')

            # Extract code from URL
            if '?code=' in message.text:
                code = message.text.split('?code=')[1].split('&')[0]
            else:
                code = message.text.split('code=')[1].split('&')[0]

            LOGGER.debug(f'Extracted code length: {len(code)} characters')

            # Basic validation of code format
            if len(code) > 20:
                user_id = message.from_user.id
                LOGGER.info(f'Starting token exchange for user {user_id}')
                sent_message = await message.reply_text('🕵️**בודק את הקוד שהתקבל...**', quote=True)

                global flow
                if flow:
                    try:
                        LOGGER.debug('Fetching token with authorization code')

                        # Exchange authorization code for credentials
                        flow.fetch_token(code=code)
                        creds = flow.credentials

                        LOGGER.debug(
                            f'Token exchange successful: '
                            f'has_refresh_token={creds.refresh_token is not None}, '
                            f'scopes={creds.scopes}'
                        )

                        # Save credentials to database
                        gDriveDB._set(user_id, creds)
                        LOGGER.info(f'Authorization successful for user {user_id}')

                        await sent_message.edit(Messages.AUTH_SUCCESSFULLY)
                        flow = None

                    except Exception as e:
                        # Catch all OAuth errors (InvalidGrantError, etc.)
                        LOGGER.error(
                            f'Token exchange failed for user {user_id}: {e}',
                            exc_info=True,
                            extra={
                                'user_id': user_id,
                                'error_type': type(e).__name__,
                                'code_length': len(code),
                            },
                        )
                        await sent_message.edit(Messages.INVALID_AUTH_CODE)
                else:
                    LOGGER.warning(
                        f'Token exchange attempted but flow is None for user {user_id}'
                    )
                    await message.reply_text(Messages.FLOW_IS_NONE, quote=True)
            else:
                # Code too short, likely invalid
                LOGGER.warning(
                    f'Invalid auth code (too short) from user {message.from_user.id}: '
                    f'length={len(code)}'
                )
                await message.reply_text(Messages.INVALID_AUTH_CODE, quote=True)

    except Exception as e:
        # Handle parsing errors or unexpected exceptions
        LOGGER.error(
            f'Error processing token message from user {message.from_user.id}: {e}',
            exc_info=True,
            extra={'user_id': message.from_user.id, 'message_text_length': len(message.text)},
        )
        await message.reply_text(Messages.INVALID_AUTH_CODE, quote=True)
