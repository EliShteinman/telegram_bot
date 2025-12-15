import logging

from sqlalchemy import BigInteger, Column, String
from sqlalchemy.exc import NoResultFound, SQLAlchemyError

from bot.helpers.sql_helper import BASE, SESSION

LOGGER = logging.getLogger(__name__)


class ParentID(BASE):
    """
    מודל לאחסון מזהי תיקיות הורה ב-Google Drive לכל משתמש
    """

    __tablename__ = 'ParentID'
    chat_id = Column(BigInteger, primary_key=True)
    parent_id = Column(String, nullable=False)

    def __init__(self, chat_id, parent_id):
        self.chat_id = chat_id
        self.parent_id = parent_id


def search_parent(chat_id):
    """
    מחפש את מזהה תיקיית ההורה של משתמש מסוים

    Args:
        chat_id: מזהה הצ'אט/המשתמש

    Returns:
        מזהה תיקיית ההורה או 'root' אם לא נמצא
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר
        return SESSION.query(ParentID).filter(ParentID.chat_id == chat_id).one().parent_id
    except (NoResultFound, ValueError):
        return 'root'  # ברירת מחדל אם לא נמצא או אם המזהה לא תקין
    except SQLAlchemyError as e:
        LOGGER.error(f'שגיאה בחיפוש מזהה הורה: {e}')
        return 'root'
    finally:
        SESSION.close()


def set_parent(chat_id, parent_id):
    """
    הגדרת מזהה תיקיית הורה למשתמש

    Args:
        chat_id: מזהה הצ'אט/המשתמש
        parent_id: מזהה תיקיית Google Drive

    Returns:
        bool: האם הפעולה הצליחה
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר

        if not parent_id or not isinstance(parent_id, str):
            parent_id = 'root'  # אם המזהה לא תקין, החזר לברירת מחדל

        adder = SESSION.query(ParentID).get(chat_id)
        if adder:
            adder.parent_id = parent_id
        else:
            adder = ParentID(chat_id, parent_id)

        SESSION.add(adder)
        SESSION.commit()
        return True
    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(f'שגיאה בהגדרת מזהה הורה: {e}')
        SESSION.rollback()  # שחזור במקרה של שגיאה
        return False
    finally:
        SESSION.close()


def clear_parent(chat_id):
    """
    מחיקת רשומת מזהה הורה למשתמש

    Args:
        chat_id: מזהה הצ'אט/המשתמש

    Returns:
        bool: האם הפעולה הצליחה
    """
    try:
        chat_id = int(chat_id)  # וידוא שהמזהה הוא מספר
        rem = SESSION.query(ParentID).get(chat_id)
        if rem:
            SESSION.delete(rem)
            SESSION.commit()
            return True
        return False  # לא היה מה למחוק
    except (ValueError, SQLAlchemyError) as e:
        LOGGER.error(f'שגיאה במחיקת מזהה הורה: {e}')
        SESSION.rollback()  # שחזור במקרה של שגיאה
        return False
    finally:
        SESSION.close()
