# CareNexa production image. Works on any container platform (Fly.io, Render, Railway,
# Google Cloud Run, Azure Container Apps, AWS App Runner, a plain VM with Docker).
#
# Layout inside the image mirrors the repository: /app/backend and /app/frontend.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CARENEXA_ENV=production \
    CARENEXA_DB=/data/carenexa.db \
    PORT=8000 \
    WEB_CONCURRENCY=1

WORKDIR /app

RUN groupadd --system carenexa \
    && useradd --system --gid carenexa --uid 10001 --home /app carenexa \
    && mkdir -p /data && chown carenexa:carenexa /data

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend/app /app/backend/app
COPY backend/data/seed_data.py /app/backend/data/seed_data.py
COPY backend/migrations /app/backend/migrations
COPY frontend /app/frontend
COPY deploy/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

WORKDIR /app

# The platform sets PORT (Cloud Run uses 8080, Render uses 10000). Default is 8000.
EXPOSE 8000

# Probe the port the platform actually assigned.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os,urllib.request,sys; p=os.environ.get('PORT','8000'); sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{p}/api/v1/health', timeout=4).status == 200 else 1)"

STOPSIGNAL SIGTERM
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
# Behind a cloud load balancer or the platform proxy, trusting forwarded headers is expected.
CMD ["sh", "-c", "exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips '*' --workers ${WEB_CONCURRENCY:-1} --timeout-graceful-shutdown 20"]
