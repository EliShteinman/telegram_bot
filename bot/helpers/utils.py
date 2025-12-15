import re
import math
import time
from typing import Union, Optional
from pyrogram import filters
from bot.helpers.sql_helper import gDriveDB
from bot import LOGGER


class CustomFilters:
    """
    מסננים מותאמים אישית לשימוש עם Pyrogram
    """
    # מסנן למשתמשים מאומתים שיש להם אישור לGoogle Drive
    auth_users = filters.create(
        lambda _, __, message: bool(gDriveDB.search(message.from_user.id))
    )


def humanbytes(size: Union[int, float]) -> str:
    """
    מתרגם גודל בבייטים ליחידות קריאות לאדם (KB, MB, GB וכו')

    Args:
        size: גודל בבייטים

    Returns:
        מחרוזת מעוצבת עם גודל והיחידה המתאימה
    """
    try:
        size = float(size)
    except (ValueError, TypeError):
        return "0 B"

    if not size or size < 0:
        return "0 B"

    # שימוש בלוגריתם לחישוב יעיל יותר של יחידת המידה
    units = ["B", "KB", "MB", "GB", "TB", "PB", "EB"]
    # השתמש בחזקה של 1024 (2^10) לקביעת היחידה המתאימה
    unit_index = min(int(math.log(size, 1024)), len(units) - 1) if size > 0 else 0

    # חישוב הערך המספרי ביחידות הנכונות
    size_value = size / (1024 ** unit_index)

    # עיגול לשתי ספרות אחרי הנקודה
    return f"{size_value:.2f} {units[unit_index]}"


def time_formatter(seconds: Union[int, float]) -> str:
    """
    מתרגם זמן בשניות לפורמט קריא של שעות:דקות:שניות

    Args:
        seconds: מספר שניות

    Returns:
        זמן בפורמט קריא (שעות:דקות:שניות)
    """
    try:
        seconds = int(seconds)
    except (ValueError, TypeError):
        return "00:00"

    if not seconds or seconds < 0:
        return "00:00"

    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)

    if days:
        return f"{days}d {hours:02}:{minutes:02}:{seconds:02}"
    else:
        return f"{hours:02}:{minutes:02}:{seconds:02}"


def is_gdrive_link(url: str) -> bool:
    """
    בודק אם הקישור הוא קישור חוקי של Google Drive

    Args:
        url: הקישור שיש לבדוק

    Returns:
        True אם הקישור הוא של Google Drive, False אחרת
    """
    if not url or not isinstance(url, str):
        return False

    # תבנית בסיסית לזיהוי קישורי גוגל דרייב
    patterns = [
        r'https?://drive\.google\.com/(?:file/d/|open\?id=)([^/&?#]+)',
        r'https?://drive\.google\.com/(?:drive/)?(?:u/\d+/)?(?:mobile/)?(?:folders/|file/d/|id=)([^/&?#]+)',
        r'https?://docs\.google\.com/(?:document|presentation|spreadsheets|forms|drawings)/d/([^/&?#]+)'
    ]

    for pattern in patterns:
        if re.match(pattern, url):
            return True

    return False


def safe_filename(filename: str) -> str:
    """
    מסיר תווים לא חוקיים משם קובץ

    Args:
        filename: שם הקובץ המקורי

    Returns:
        שם קובץ מנוקה מתווים לא חוקיים
    """
    # תווים אסורים בשמות קבצים
    forbidden_chars = r'[<>:"/\\|?*\x00-\x1f]'

    # החלף תווים אסורים בקו תחתון
    safe_name = re.sub(forbidden_chars, '_', filename)

    # וודא ששם הקובץ אינו ריק או מכיל רק רווחים/קווים תחתונים
    if not safe_name or safe_name.isspace() or safe_name.replace('_', '').strip() == '':
        safe_name = "unnamed_file"

    return safe_name
