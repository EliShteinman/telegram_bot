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

# Per-user auth state management (replaces global flow)
# Maps user_id -> Flow object
auth_states = {}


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
        try:
            # Create new OAuth flow for this specific user
            user_flow = create_flow()
            auth_url, _ = user_flow.authorization_url()

            # Store flow in per-user state dictionary
            auth_states[user_id] = user_flow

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


@Client.on_message(filters.private & filters.incoming & filters.text)
async def _token(client, message):
    """
    Handles OAuth token exchange process with comprehensive logging

    Extracts authorization code from redirect URL or raw code and exchanges it for credentials.
    Works for both authenticated and unauthenticated users to allow re-authorization.
    """
    user_id = message.from_user.id
    message_text = message.text.strip()

    # Debug log at entry point to verify message is received
    LOGGER.debug(f'Received potential auth code from {user_id}: {message_text[:100]}...')

    # Skip if this looks like a command or regular message (not an auth code)
    if message_text.startswith('/') or len(message_text) < 20:
        return

    try:
        code = None

        # Try to extract code from various URL formats
        if 'code=' in message_text:
            LOGGER.debug(f'Detected "code=" pattern in message from user {user_id}')
            # Handle formats: http://localhost/?code=XXX or just ?code=XXX
            code = message_text.split('code=')[1].split('&')[0].split('#')[0].strip()
        elif len(message_text) > 30 and '/' not in message_text:
            # Assume it's a raw authorization code (no URL wrapping)
            LOGGER.debug(f'Treating message as raw authorization code from user {user_id}')
            code = message_text

        if code and len(code) > 20:
            LOGGER.info(f'Starting token exchange for user {user_id}')
            LOGGER.debug(f'Extracted code length: {len(code)} characters')

            sent_message = await message.reply_text('🕵️**בודק את הקוד שהתקבל...**', quote=True)

            # Retrieve user-specific flow from auth states
            user_flow = auth_states.get(user_id)

            if user_flow:
                try:
                    LOGGER.debug(f'Fetching token with authorization code for user {user_id}')

                    # Exchange authorization code for credentials
                    user_flow.fetch_token(code=code)
                    creds = user_flow.credentials

                    LOGGER.debug(
                        f'Token exchange successful for user {user_id}: '
                        f'has_refresh_token={creds.refresh_token is not None}, '
                        f'scopes={creds.scopes}'
                    )

                    # Save credentials to database
                    save_success = gDriveDB._set(user_id, creds)

                    if save_success:
                        LOGGER.info(f'Authorization successful for user {user_id}')
                        await sent_message.edit(Messages.AUTH_SUCCESSFULLY)
                    else:
                        LOGGER.error(f'Failed to save credentials to DB for user {user_id}')
                        await sent_message.edit(
                            '✅ **אימות הצליח אך שמירת האישורים נכשלה.**\n'
                            'אנא נסה שוב או פנה לתמיכה.'
                        )

                    # Clean up: remove flow from memory after successful exchange
                    del auth_states[user_id]
                    LOGGER.debug(f'Cleaned up auth state for user {user_id}')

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

                    # Clean up failed flow
                    if user_id in auth_states:
                        del auth_states[user_id]

            else:
                # Flow doesn't exist for this user (expired session or bot restart)
                LOGGER.warning(
                    f'Token exchange attempted but no auth session found for user {user_id}. '
                    'Session may have expired or bot was restarted.'
                )
                await message.reply_text(
                    f'❌ **תקופת האימות פגה.**\n'
                    f'הבוט עשוי להיות אותחל מחדש או שהזמן עבר.\n'
                    f'אנא התחל את תהליך האימות מחדש עם /{BotCommands.Authorize[0]}',
                    quote=True,
                )

        elif code:
            # Code was extracted but too short
            LOGGER.warning(
                f'Invalid auth code (too short) from user {user_id}: length={len(code)}'
            )
            # Don't reply for short codes - might be a regular message

    except Exception as e:
        # Handle parsing errors or unexpected exceptions
        LOGGER.error(
            f'Error processing potential auth message from user {user_id}: {e}',
            exc_info=True,
            extra={'user_id': user_id, 'message_text_length': len(message_text)},
        )
        # Only reply if it looks like they were trying to auth
        if 'code=' in message_text or len(message_text) > 50:
            await message.reply_text(
                f'❌ **שגיאה בעיבוד קוד האימות.**\n'
                f'אנא נסה שוב עם /{BotCommands.Authorize[0]}',
                quote=True,
            )
