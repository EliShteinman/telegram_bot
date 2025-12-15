import json
import logging
import pickle
import threading
from typing import Any

from google.oauth2.credentials import Credentials
from sqlalchemy import BigInteger, Column, LargeBinary
from sqlalchemy.exc import SQLAlchemyError

from bot.helpers.sql_helper import BASE, SESSION

LOGGER = logging.getLogger(__name__)


class gDriveCreds(BASE):
    """
    מודל לשמירת אישורי Google Drive של משתמשים במסד הנתונים
    """

    __tablename__ = 'gDrive'
    chat_id = Column(BigInteger, primary_key=True)
    credential_string = Column(LargeBinary, nullable=True)

    def __init__(self, chat_id: int):
        self.chat_id = chat_id


# מנעול להבטחת אטומיות פעולות במקרה של ריבוי חוטים
INSERTION_LOCK = threading.RLock()


def save_credentials(chat_id: int, credential_string: Any) -> bool:
    """
    שמירת אישורי Google Drive למשתמש במסד הנתונים
    Uses JSON serialization for new google-auth credentials (better than pickle)

    Args:
        chat_id: מזהה הצ'אט/המשתמש
        credential_string: אובייקט האישורים מ-Google API (Credentials object)

    Returns:
        bool: האם הפעולה הצליחה
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר
        LOGGER.debug(f'Attempting to save credentials for user {chat_id}')

        if credential_string is None:
            LOGGER.error(f'Attempted to save None credentials for user {chat_id}')
            return False

        with INSERTION_LOCK:
            saved_cred = SESSION.query(gDriveCreds).get(chat_id)
            if not saved_cred:
                LOGGER.debug(f'Creating new credentials entry for user {chat_id}')
                saved_cred = gDriveCreds(chat_id)
            else:
                LOGGER.debug(f'Updating existing credentials for user {chat_id}')

            # Serialize credentials to JSON (modern google-auth Credentials)
            if isinstance(credential_string, Credentials):
                LOGGER.debug('Serializing google.oauth2.credentials.Credentials to JSON')
                creds_dict = {
                    'token': credential_string.token,
                    'refresh_token': credential_string.refresh_token,
                    'token_uri': credential_string.token_uri,
                    'client_id': credential_string.client_id,
                    'client_secret': credential_string.client_secret,
                    'scopes': credential_string.scopes,
                    '_format': 'json',  # Marker for new format
                }
                saved_cred.credential_string = json.dumps(creds_dict).encode('utf-8')
            else:
                # Fallback to pickle for unknown credential types (backward compat)
                LOGGER.warning(
                    f'Using pickle for credentials (type: {type(credential_string).__name__})'
                )
                saved_cred.credential_string = pickle.dumps(credential_string)

            SESSION.add(saved_cred)
            SESSION.commit()
            LOGGER.info(f'Credentials saved successfully for user {chat_id}')
            return True

    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(
            f'Failed to save credentials for user {chat_id}: {e}',
            exc_info=True,
            extra={'user_id': chat_id, 'error_type': type(e).__name__},
        )
        SESSION.rollback()
        return False
    finally:
        SESSION.close()


def search(chat_id: int) -> Any | None:
    """
    חיפוש אישורי Google Drive של משתמש
    Supports both JSON (new) and pickle (old) formats for backward compatibility

    Args:
        chat_id: מזהה הצ'אט/המשתמש

    Returns:
        אובייקט האישורים אם קיים, None אחרת (google.oauth2.credentials.Credentials)
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר
        LOGGER.debug(f'Searching for credentials for user {chat_id}')

        with INSERTION_LOCK:
            saved_cred = SESSION.query(gDriveCreds).get(chat_id)
            creds = None

            if saved_cred is not None and saved_cred.credential_string is not None:
                try:
                    # Try JSON format first (new google-auth credentials)
                    creds_bytes = saved_cred.credential_string
                    try:
                        creds_dict = json.loads(creds_bytes.decode('utf-8'))
                        if creds_dict.get('_format') == 'json':
                            LOGGER.debug('Deserializing credentials from JSON format')
                            creds = Credentials(
                                token=creds_dict.get('token'),
                                refresh_token=creds_dict.get('refresh_token'),
                                token_uri=creds_dict.get('token_uri'),
                                client_id=creds_dict.get('client_id'),
                                client_secret=creds_dict.get('client_secret'),
                                scopes=creds_dict.get('scopes'),
                            )
                            LOGGER.debug(f'Successfully loaded JSON credentials for user {chat_id}')
                        else:
                            # JSON but no format marker, try pickle
                            raise ValueError('No JSON format marker')
                    except (json.JSONDecodeError, ValueError, UnicodeDecodeError):
                        # Fall back to pickle (old oauth2client credentials)
                        LOGGER.debug('JSON deserialization failed, trying pickle format')
                        try:
                            creds = pickle.loads(creds_bytes)
                            LOGGER.warning(
                                f'Loaded credentials using pickle for user {chat_id}. '
                                'Consider re-authorizing to upgrade to JSON format.'
                            )
                        except (ModuleNotFoundError, ImportError) as e:
                            # Legacy credentials from oauth2client - cannot be unpickled
                            LOGGER.warning(
                                f'Found legacy incompatible credentials (oauth2client) for user {chat_id}. '
                                f'Deleting and resetting: {e}'
                            )
                            SESSION.delete(saved_cred)
                            SESSION.commit()
                            return None

                except (pickle.UnpicklingError, EOFError) as e:
                    LOGGER.error(
                        f'Failed to deserialize credentials for user {chat_id}: {e}',
                        exc_info=True,
                        extra={'user_id': chat_id},
                    )
                except Exception as e:
                    LOGGER.error(
                        f'Unexpected error loading credentials for user {chat_id}: {e}',
                        exc_info=True,
                        extra={'user_id': chat_id},
                    )

            if creds:
                LOGGER.debug(f'Credentials found for user {chat_id}')
            else:
                LOGGER.debug(f'No credentials found for user {chat_id}')

            return creds

    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(
            f'Database error while searching credentials for user {chat_id}: {e}',
            exc_info=True,
            extra={'user_id': chat_id, 'error_type': type(e).__name__},
        )
        return None
    finally:
        SESSION.close()


def clear_credentials(chat_id: int) -> bool:
    """
    מחיקת אישורי Google Drive של משתמש

    Args:
        chat_id: מזהה הצ'אט/המשתמש

    Returns:
        bool: האם הפעולה הצליחה
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר

        with INSERTION_LOCK:
            saved_cred = SESSION.query(gDriveCreds).get(chat_id)
            if saved_cred:
                SESSION.delete(saved_cred)
                SESSION.commit()
                LOGGER.info(f'נמחקו אישורי Google Drive למשתמש {chat_id}')
                return True
            return False  # אין מה למחוק
    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(f'שגיאה במחיקת אישורי Google Drive: {e}')
        SESSION.rollback()
        return False
    finally:
        SESSION.close()


# לצורך תאימות אחורה עם קוד קיים
_set = save_credentials
_clear = clear_credentials
