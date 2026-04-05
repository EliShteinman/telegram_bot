FROM python:3.14-slim

# הגדרת משתנה סביבה לאי-שמירת קבצי Python בתוך הקונטיינר
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# התקנת תלויות מערכת הפעלה נדרשות (כולל nodejs עבור yt-dlp)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    ffmpeg wget gcc build-essential libpq-dev nodejs && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# יצירת תיקיית הורדות ומתן הרשאות
RUN mkdir -p /app/downloads && \
    chmod 777 /app/downloads

# העתקת קובץ הדרישות והתקנת תלויות Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# העתקת קוד המקור
COPY . .

# הסרת .env אם קיים (לא רצוי לכלול אותו בתמונת הדוקר)
RUN if [ -f .env ]; then rm .env; fi

# הפעלת הבוט
CMD ["python", "-m", "bot"]
