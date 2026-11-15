# CareNexa production image
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CARENEXA_DB=/data/carenexa.db \
    CARENEXA_ENV=production

WORKDIR /app

# Unprivileged user; the container never runs as root.
RUN groupadd --system carenexa && useradd --system --gid carenexa --uid 10001 --home /app carenexa \
    && mkdir -p /data && chown carenexa:carenexa /data

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY static ./static

USER carenexa
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

# Only the reverse proxy can reach this port (see docker-compose.yml), so trusting forwarded headers is safe.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips '*' --workers ${WEB_CONCURRENCY:-2}"]
