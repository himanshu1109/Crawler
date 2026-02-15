# Part 1 — Crawler API for Cloud Run / ECS / App Service
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Cloud Run uses PORT env (default 8080)
ENV PORT=8080
EXPOSE 8080

# JSON form + exec so uvicorn gets signals (e.g. SIGTERM) correctly
CMD ["sh", "-c", "exec uvicorn app:app --host 0.0.0.0 --port ${PORT}"]
