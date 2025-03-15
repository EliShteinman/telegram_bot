import pickle
import threading
from typing import Optional, Any
from sqlalchemy import Column, BigInteger, LargeBinary
from sqlalchemy.exc import SQLAlchemyError
from bot.helpers.sql_helper import BASE, SESSION
from bot import LOGGER


class gDriveCreds(BASE):
    """
    מודל לשמירת אישורי Google Drive של משתמשים במסד הנתונים
    """
    __tablename__ = "gDrive"
    chat_id = Column(BigInteger, primary_key=True)
    credential_string = Column(LargeBinary, nullable=True)

    def __init__(self, chat_id: int):
        self.chat_id = chat_id


# יצירת הטבלה אם אינה קיימת
gDriveCreds.__table__.create(checkfirst=True)

# מנעול להבטחת אטומיות פעולות במקרה של ריבוי חוטים
INSERTION_LOCK = threading.RLock()


def save_credentials(chat_id: int, credential_string: Any) -> bool:
    """
    שמירת אישורי Google Drive למשתמש במסד הנתונים

    Args:
        chat_id: מזהה הצ'אט/המשתמש
        credential_string: אובייקט האישורים מ-Google API

    Returns:
        bool: האם הפעולה הצליחה
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר

        if credential_string is None:
            LOGGER.error(f"ניסיון לשמור אישור ריק עבור צ'אט {chat_id}")
            return False

        with INSERTION_LOCK:
            saved_cred = SESSION.query(gDriveCreds).get(chat_id)
            if not saved_cred:
                saved_cred = gDriveCreds(chat_id)

            # שמירת האובייקט כבייטים באמצעות pickle
            saved_cred.credential_string = pickle.dumps(credential_string)

            SESSION.add(saved_cred)
            SESSION.commit()
            LOGGER.info(f"נשמרו אישורי Google Drive למשתמש {chat_id}")
            return True
    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(f"שגיאה בשמירת אישורי Google Drive: {e}")
        SESSION.rollback()
        return False
    finally:
        SESSION.close()


def search(chat_id: int) -> Optional[Any]:
    """
    חיפוש אישורי Google Drive של משתמש

    Args:
        chat_id: מזהה הצ'אט/המשתמש

    Returns:
        אובייקט האישורים אם קיים, None אחרת
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר

        with INSERTION_LOCK:
            saved_cred = SESSION.query(gDriveCreds).get(chat_id)
            creds = None

            if saved_cred is not None and saved_cred.credential_string is not None:
                try:
                    # המרת הבייטים חזרה לאובייקט אישורים
                    creds = pickle.loads(saved_cred.credential_string)
                except (pickle.UnpicklingError, EOFError) as e:
                    LOGGER.error(f"שגיאה בפתיחת אישורים שמורים: {e}")

            return creds
    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(f"שגיאה בחיפוש אישורי Google Drive: {e}")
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
                LOGGER.info(f"נמחקו אישורי Google Drive למשתמש {chat_id}")
                return True
            return False  # אין מה למחוק
    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(f"שגיאה במחיקת אישורי Google Drive: {e}")
        SESSION.rollback()
        return False
    finally:
        SESSION.close()


# לצורך תאימות אחורה עם קוד קיים
_set = save_credentials
_clear = clear_credentials
