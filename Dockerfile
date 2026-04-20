FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

# Cloud Run sets PORT env var; gunicorn binds to it
CMD ["sh", "-c", "python -c \"from app import init_db; init_db()\" && gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --threads 4 app:app"]
