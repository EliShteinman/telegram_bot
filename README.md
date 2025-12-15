# בוט להעלאת קבצים ל-Google Drive דרך טלגרם
**בוט טלגרם להעלאת קבצים מטלגרם או מקישורים ישירים ל-Google Drive.**

## תכונות
- [X] תמיכה בקבצים מטלגרם.
- [X] תמיכה בקישורים ישירים.
- [X] ספריית העלאה מותאמת אישית.
- [X] תמיכה ב-TeamDrive.
- [X] שיבוט/העתקת קבצים ב-Google Drive.
- [X] מחיקת קבצים ב-Google Drive.
- [X] ריקון סל המחזור ב-Google Drive.
- [X] תמיכה ב-yt-dlp.
- [X] תמיכה מלאה ב-Docker עם PostgreSQL מובנה.
- [X] טיפול מתקדם בשגיאות ואבטחה משופרת.
- [X] תאימות לגרסאות עדכניות של Pyrogram.

## התקנה

### שימוש ב-Docker (מומלץ)
1. התקן Docker ו-Docker Compose במערכת שלך.
2. שכפל את המאגר:
```sh
git clone https://github.com/a0533057932/telegram_bot
cd telegram_bot
```
3. צור קובץ .env בתיקיית הפרויקט:
```properties
BOT_TOKEN=קבל_מBotFather
APP_ID=קבל_מmy_telegram_org
API_HASH=קבל_מmy_telegram_org
SUDO_USERS=מזהי_המשתמשים_המורשים
SUPPORT_CHAT_LINK=קישור_לצאט_תמיכה
DOWNLOAD_DIRECTORY=/app/downloads/
G_DRIVE_CLIENT_ID=מזהה_אפליקציית_Google
G_DRIVE_CLIENT_SECRET=סוד_אפליקציית_Google
```
4. הרץ את הבוט באמצעות Docker Compose:
```sh
docker-compose up -d
```

### התקנה מקומית (ללא Docker)
1. התקן את הדרישות הבסיסיות:
```sh
apt install -y git python3 ffmpeg
```
2. שכפל את המאגר:
```sh
git clone https://github.com/a0533057932/telegram_bot
cd telegram_bot
```
3. התקן את החבילות הנדרשות:
```sh
pip3 install -r requirements.txt
```
4. הגדר את הערכים ב-config.py.
5. הרץ את הבוט:
```sh
python3 -m bot
```

## הגדרה

### ערכי תצורה נדרשים
- `BOT_TOKEN` - ניתן לקבל אותו על ידי יצירת קשר עם [BotFather](https://t.me/botfather)
- `APP_ID` - ניתן לקבל אותו על ידי יצירת אפליקציה ב-[my.telegram.org](https://my.telegram.org/apps)
- `API_HASH` - ניתן לקבל אותו על ידי יצירת אפליקציה ב-[my.telegram.org](https://my.telegram.org/apps)
- `SUDO_USERS` - רשימת מזהים משתמשי Telegram של מנהלי המערכת, מופרדים ברווח.
- `SUPPORT_CHAT_LINK` - קישור לצ'אט התמיכה ב-Telegram (אופציונלי).
- `DATABASE_URL` - כתובת מסד נתונים של PostgreSQL. בשימוש עם Docker, הערך יוגדר אוטומטית.
- `DOWNLOAD_DIRECTORY` - נתיב להורדות. בשימוש עם Docker, השתמש ב-`/app/downloads/`.
- `G_DRIVE_CLIENT_ID` - מזהה אפליקציית Google API.
- `G_DRIVE_CLIENT_SECRET` - סוד אפליקציית Google API.

### הרצת מופעים מרובים (Multi-Instance)
אם ברצונך להריץ יותר ממופע אחד של הבוט (למשל, עבור מספר חשבונות או בוטים שונים), ניתן לעשות זאת באמצעות הפרדה בין המופעים.

**ברירת מחדל:** ללא הגדרה מיוחדת, הבוט ירוץ עם הערכים הסטנדרטיים.

**להרצת מופע שני:**
1. העתק את התיקייה לתיקייה נוספת
2. ערוך את קובץ ה-.env החדש עם הגדרות שונות לבוט
3. הגדר משתני סביבה נוספים כדי למנוע התנגשויות:

```sh
# מופע ראשון (ברירת מחדל)
docker-compose up -d

# מופע שני (מתיקייה אחרת)
PGDATA_VOLUME_NAME=pgdata2 \
BOT_CONTAINER_NAME=bot2 \
DB_CONTAINER_NAME=db2 \
DB_EXTERNAL_PORT=5434 \
docker-compose up -d
```

**משתני הסביבה להפרדת מופעים:**
- `BOT_CONTAINER_NAME` - שם ייחודי לקונטיינר הבוט (ברירת מחדל: `gdrive-telegram-bot`)
- `DB_CONTAINER_NAME` - שם ייחודי לקונטיינר מסד הנתונים (ברירת מחדל: `gdrive-telegram-db`)
- `PGDATA_VOLUME_NAME` - שם ייחודי לאחסון מסד הנתונים (ברירת מחדל: `pgdata`)
- `DB_EXTERNAL_PORT` - פורט חיצוני ייחודי למסד הנתונים (ברירת מחדל: `5433`)

כל מופע יהיה מבודד לחלוטין עם רשת Docker משלו, אחסון נפרד, וללא התנגשויות בשמות או פורטים.

### הוראות להגדרת Google API
1. בקר בקונסולת Google Cloud Platform
2. צור פרויקט חדש
3. הפעל את Google Drive API
4. צור אישורי OAuth 2.0
5. הגדר את URI ההפניה המורשה כ-`http://localhost/`

## שימוש בבוט

### פקודות עיקריות
- `/start` - התחל שיחה עם הבוט
- `/help` - הצג הוראות עזרה
- `/auth` - בצע אימות לחשבון Google Drive שלך
- `/revoke` - בטל הרשאות Google Drive
- `/setfolder` - קבע תיקיית יעד ב-Google Drive
- `/copy` - העתק קובץ/תיקייה מ-Google Drive
- `/delete` - מחק קובץ/תיקייה מ-Google Drive
- `/ytdl` - הורד מיוטיוב והעלה ל-Google Drive

## קרדיטים
- [Dan](https://github.com/delivrance) על יצירת [PyroGram](https://pyrogram.org)
- [Spechide](https://github.com/Spechide) על gDriveDB.py
- [Shivam Jha](https://github.com/lzzy12) על תכונת השיבוט (Clone Feature) מתוך [python-aria-mirror-bot](https://github.com/lzzy12/python-aria-mirror-bot)

## זכויות יוצרים ורישיון
- כל הזכויות שמורות (©) 2020 על ידי [Adnan Ahmad](https://github.com/viperadnan-git)
- שיפורים נוספים ותמיכה בדוקר בוצעו ב-2025
- מופץ תחת תנאי רישיון ה-GNU הציבורי הכללי, גרסה 3, 29 ביוני 2007

