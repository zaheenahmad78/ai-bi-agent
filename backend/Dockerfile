FROM python:3.11-slim

WORKDIR /app

# System dependencies (psycopg2 ke liye)
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# EXPOSE 8000 (Render isko ignore karta hai, par local ke liye theek hai)
EXPOSE 8000

# Yahan $PORT use kiya gaya hai jo cloud platforms provide karte hain
# setup_db.py: tables, sample data aur (READONLY_DB_PASSWORD set ho toh) read-only role. Baar baar chalana safe hai.
CMD ["sh", "-c", "python setup_db.py && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]