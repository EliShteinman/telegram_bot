"""
User-facing message strings for the Telegram bot.

This module contains all user-facing messages, organized in a single Messages class.
All strings are in Hebrew as per the bot's target audience.
"""

from bot.core.constants import BotCommands


class Messages:
    """User-facing message strings."""

    START_MSG = '**שלום {}.**\n__אני בוט להעלאת קבצים ל-Google Drive. תוכל להשתמש בי להעלאת כל קובץ / וידאו ל-Google Drive מקישור ישיר או מקבצי טלגרם.__\n__תוכל לדעת עוד מ /help.__'

    HELP_MSG = [
        '.',
        '**בוט העלאה ל-Google Drive**\n__אני יכול להעלות קבצים מקישור ישיר או מקבצי טלגרם לחשבון Google Drive שלך. כל מה שאני צריך הוא אימות לחשבון Google Drive שלך ושליחת קישור להורדה ישירה או קובץ טלגרם.__\n\nיש לי עוד תכונות...! רוצה לדעת עליהן? פשוט עבור על המדריך הזה וקרא את ההודעות בעיון.',
        f'**אימות Google Drive**\n__שלח את הפקודה /{BotCommands.Authorize[0]} ותקבל כתובת URL, בקר בכתובת ועקוב אחר השלבים ושלח את הקוד שהתקבל לכאן. השתמש ב-/{BotCommands.Revoke[0]} כדי לבטל את הרשאות חשבון Google Drive שלך הנוכחי.__\n\n**הערה: לא אגיב לאף פקודה או הודעה (למעט פקודת /{BotCommands.Authorize[0]}) עד שתאמת אותי.\nלכן, אימות הוא חובה!**',
        f"**קישורים ישירים**\n__שלח לי קישור להורדה ישירה של קובץ ואני אוריד אותו לשרת שלי ואעלה אותו לחשבון Google Drive שלך. תוכל לשנות שמות קבצים לפני העלאה ל-Google Drive. פשוט שלח לי את ה-URL ושם הקובץ החדש מופרדים על ידי ' | '.__\n\n**__דוגמאות:__**\n```https://example.com/AFileWithDirectDownloadLink.mkv | שם קובץ חדש.mkv```\n\n**קבצי טלגרם**\n__כדי להעלות קבצי טלגרם לחשבון Google Drive שלך פשוט שלח לי את הקובץ ואני אוריד ואעלה אותו לחשבון Google Drive שלך. שים לב: הורדת קבצי טלגרם היא איטית. זה עלול לקחת זמן רב עבור קבצים גדולים.__\n\n**תמיכה ב-YouTube-DL**\n__הורד קבצים באמצעות youtube-dl.\nהשתמש ב-/{BotCommands.YtDl[0]} (קישור YouTube / קישור אתר נתמך YouTube-DL)__",
        f'**תיקייה מותאמת אישית להעלאה**\n__רוצה להעלות בתיקייה מותאמת אישית או ב-__ **TeamDrive** __?\nהשתמש ב-/{BotCommands.SetFolder[0]} (כתובת URL של תיקייה) כדי להגדיר תיקיית העלאה מותאמת אישית.\nכל הקבצים מועלים לתיקייה המותאמת אישית שאתה מספק.__',
        f'**מחיקת קבצי Google Drive**\n__מחיקת קבצי Google Drive. השתמש ב-/{BotCommands.Delete[0]} (כתובת URL של קובץ/תיקייה) כדי למחוק קובץ או השב /{BotCommands.Delete[0]} להודעת הבוט.\nתוכל גם לרוקן את קבצי האשפה באמצעות /{BotCommands.EmptyTrash[0]}\nהערה: הקבצים נמחקים לצמיתות. לא ניתן לבטל תהליך זה.\n\n**העתקת קבצי Google Drive**\n__כן, ניתן לשכפל או להעתיק קבצי Google Drive.\n__השתמש ב-/{BotCommands.Clone[0]} (מזהה קובץ / מזהה תיקייה או כתובת URL) כדי להעתיק קבצי Google Drive לחשבון Google Drive שלך.__',
        '**כללים ואמצעי זהירות**\n__1. אל תעתיק קבצים/תיקיות גדולים של Google Drive. זה עלול לתקוע את הבוט והקבצים שלך עלולים להינזק.\n2. שלח בקשה אחת בכל פעם אחרת הבוט יעצור את כל התהליכים.\n3. אל תשלח קישורים איטיים, השתמש תחילה ב-@transload.\n4. אל תשתמש לרעה, תעמיס יתר על המידה או תנצל לרעה שירות חינמי זה.__',
        # אל תסיר את זה ↓ אם אתה מכבד את המפתח.
        '**פותח על ידי @viperadnan**',
    ]

    RATE_LIMIT_EXCEEDED_MESSAGE = (
        '❗ **חרגת ממגבלת הקצב.**\n__מגבלת הקצב של המשתמש חרגה, נסה שוב אחרי 24 שעות.__'
    )

    FILE_NOT_FOUND_MESSAGE = '❗ **קובץ/תיקייה לא נמצאו.**\n__מזהה קובץ - {} לא נמצא. ודא שהוא קיים ונגיש על ידי החשבון המחובר.__'

    INVALID_GDRIVE_URL = '❗ **כתובת URL של Google Drive לא חוקית**\nודא שכתובת ה-URL של Google Drive היא בפורמט חוקי.'

    COPIED_SUCCESSFULLY = '✅ **הועתק בהצלחה.**\n[{}]({}) __({})__'

    NOT_AUTH = (
        f'🔑 **לא אימתת אותי להעלאה לאף חשבון.**\n__שלח /{BotCommands.Authorize[0]} כדי לאמת.__'
    )

    DOWNLOADED_SUCCESSFULLY = '📤 **מעלה קובץ...**\n**שם קובץ:** `{}`\n**גודל:** `{}`'

    UPLOADED_SUCCESSFULLY = '✅ **הועלה בהצלחה.**\n[{}]({}) __({})__'

    DOWNLOAD_ERROR = '❗**המוריד נכשל**\n{}\n__קישור - {}__'

    DOWNLOADING = '📥 **מוריד קובץ...\nקישור:** `{}`'

    ALREADY_AUTH = '🔒 **כבר מאומת לחשבון Google Drive שלך.**\n__השתמש ב-/revoke כדי לבטל את החשבון הנוכחי.__\n__שלח לי קישור ישיר או קובץ להעלאה ל-Google Drive__'

    FLOW_IS_NONE = f'❗ **קוד לא חוקי**\n__הפעל קודם {BotCommands.Authorize[0]}.__'

    AUTH_SUCCESSFULLY = '🔐 **אומת בהצלחה לחשבון Google Drive.**'

    INVALID_AUTH_CODE = '❗ **קוד לא חוקי**\n__הקוד ששלחת אינו חוקי או כבר היה בשימוש. צור קוד חדש דרך כתובת האימות__'

    AUTH_TEXT = '⛓️ **כדי לאמת את חשבון Google Drive שלך:**\n1. בקר ב[כתובת URL]({})\n2. אשר את האפליקציה.\n3. תועבר לעמוד ריק.\n4. **העתק את שורת הכתובת המלאה** (מתחילה ב-`http://localhost/...`) ושלח אותה לכאן.\n\n__דוגמה: http://localhost/?code=...&state=...__'

    DOWNLOAD_TG_FILE = '📥 **מוריד קובץ...**\n**שם קובץ:** `{}`\n**גודל:** `{}`\n**סוג MIME:** `{}`'

    PARENT_SET_SUCCESS = '🆔✅ **נקבע בהצלחה קישור לתיקייה מותאמת אישית.**\n__מזהה התיקייה המותאמת אישית שלך - {}\nהשתמש ב-__ ```/{} clear``` __כדי לנקות אותו.__'

    PARENT_CLEAR_SUCCESS = f'🆔🚮 **נוקה בהצלחה מזהה תיקייה מותאמת אישית.**\n__השתמש ב-__ ```/{BotCommands.SetFolder[0]} (קישור לתיקייה)``` __כדי להגדיר אותו מחדש__.'

    CURRENT_PARENT = '🆔 **מזהה התיקייה המותאמת אישית הנוכחי שלך - {}**\n__השתמש ב-__ ```/{} (קישור לתיקייה)``` __כדי לשנות אותו.__'

    REVOKED = f'🔓 **בוטלה בהצלחה ההרשאה לחשבון הנוכחי.**\n__השתמש ב-/{BotCommands.Authorize[0]} כדי לאמת שוב ולהשתמש בבוט זה.__'

    NOT_FOLDER_LINK = '❗ **קישור לתיקייה לא חוקי.**\n__הקישור ששלחת אינו שייך לתיקייה.__'

    CLONING = '🗂️ **משכפל ל-Google Drive...**\n__קישור G-Drive - {}__'

    PROVIDE_GDRIVE_URL = (
        '**❗ ספק כתובת URL חוקית של Google Drive יחד עם הפקודה.**\n__שימוש - /{} (קישור GDrive)__'
    )

    INSUFFICIENT_PERMISSONS = '❗ **אין לך הרשאות מספיקות לקובץ זה.**\n__מזהה קובץ - {}__'

    DELETED_SUCCESSFULLY = '🗑️✅ **הקובץ נמחק בהצלחה.**\n__הקובץ נמחק לצמיתות!\nמזהה קובץ - {}__'

    WENT_WRONG = '⁉️ **שגיאה: משהו השתבש**\n__אנא נסה שוב מאוחר יותר.__'

    EMPTY_TRASH = '🗑️🚮**האשפה רוקנה בהצלחה!**'

    PROVIDE_YTDL_LINK = '❗**ספק קישור חוקי הנתמך על ידי yt-dlp**'

    # ========== CLONE MESSAGES ==========
    CLONE_SUCCESS = '✅ **שוכפל בהצלחה!**\n\n📄 **שם:** {}\n🆔 **מזהה:** {}'
    CLONE_ERROR = '❌ **שגיאה בשכפול:** `{}`'

    # ========== UPLOAD MESSAGES ==========
    UPLOAD_SUCCESS = '✅ **הועלה בהצלחה ל-Google Drive!**\n\n**שם:** `{}`\n**מזהה:** `{}`{}\n**קישור:** {}'
    UPLOAD_ERROR = '❌ **שגיאה בהעלאה:** `{}`'
    UPLOAD_PROGRESS = '⬆️ **מעלה ל-Google Drive...**\n**קובץ:** `{}`\n**גודל:** `{}` / `{}`\n**מהירות:** `{}/s`\n**זמן נותר:** `{}`\n**התקדמות:** `{}%`\n`[{}]`'
    UPLOAD_SIZE_INFO = '\n**גודל:** `{}`'

    # ========== SERVICE ERROR MESSAGES (Internal) ==========
    # These are for service-level errors that may be shown to users

    # Download errors
    DOWNLOAD_NO_DOWNLOADER_SUPPORT = '❗ **לא נמצא מוריד תומך לכתובת URL זו:**\n`{}`'
    DOWNLOAD_FAILED_ERROR = '❗ **ההורדה נכשלה:**\n`{}`'
    DOWNLOAD_INVALID_URL = '❗ **כתובת URL לא חוקית:**\n`{}`'
    DOWNLOAD_EMPTY_DESTINATION = '❗ **נתיב היעד לא יכול להיות ריק**'

    # Upload/Storage errors
    UPLOAD_FILE_NOT_FOUND = '❗ **הקובץ לא נמצא:**\n`{}`'
    UPLOAD_NOT_A_FILE = '❗ **הנתיב אינו קובץ:**\n`{}`'
    UPLOAD_EMPTY_DISPLAY_NAME = '❗ **שם התצוגה לא יכול להיות ריק**'
    UPLOAD_PERMISSION_DENIED = '⛔ **הגישה נדחתה. בדוק הרשאות תיקייה ומכסת API.**'
    UPLOAD_FOLDER_NOT_FOUND = '❗ **תיקיית היעד לא נמצאה. אנא בדוק את מזהה התיקייה.**'
    UPLOAD_RATE_LIMIT = '⏳ **חריגה ממגבלת קצב. אנא נסה שוב מאוחר יותר.**'
    UPLOAD_SERVER_ERROR = '❗ **שגיאת שרת Google Drive. אנא נסה שוב מאוחר יותר.**'
    UPLOAD_SERVICE_UNAVAILABLE = '❗ **שירות Google Drive אינו זמין. אנא נסה שוב מאוחר יותר.**'
    UPLOAD_HTTP_ERROR = '❗ **ההעלאה נכשלה: HTTP `{}`**'
    UPLOAD_NO_FILE_ID = '❗ **ההעלאה הושלמה אך לא התקבל מזהה קובץ**'

    # Delete errors
    DELETE_INSUFFICIENT_PERMISSIONS = '⛔ **אין הרשאות מספיקות למחוק את הקובץ:**\n`{}`'

    # Auth errors
    OAUTH_FLOW_MISSING = '🔑 **לא נמצא תהליך אימות פעיל עבור המשתמש {}.**\n__אנא התחל מחדש את תהליך האימות.__'
    OAUTH_REFRESH_TOKEN_MISSING = '🔑 **לא ניתן לרענן אישורים: אין אסימון רענון זמין.**\n__המשתמש חייב להתחבר מחדש.__'
