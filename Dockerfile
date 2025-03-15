FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && \
    apt-get install -y ffmpeg wget && \
    rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
COPY .env .
RUN pip install --upgrade pip && pip install -r requirements.txt
COPY . .
CMD ["python", "-m", "bot"]
