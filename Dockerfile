# Container for Google Cloud Run. Build and deploy with:
#   gcloud run deploy encore --source . --region us-east4 (full command in README)
FROM python:3.14-slim

# Print logs immediately (Cloud Run reads stdout); don't write .pyc files.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Don't run as root inside the container.
RUN useradd --create-home appuser
USER appuser

# Cloud Run tells the app which port to listen on through $PORT (8080 by default).
# Gunicorn is the production server; debug mode is never on here.
CMD exec gunicorn --bind :${PORT:-8080} --workers 2 --threads 4 --timeout 60 app:app
