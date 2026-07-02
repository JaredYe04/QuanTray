# syntax=docker/dockerfile:1

# ---- Python builder ----
FROM python:3.12-slim AS python-builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY python-backend/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

COPY python-backend/quantray ./quantray

# ---- Python runtime ----
FROM python:3.12-slim AS api

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    QUANTRAY_API_HOST=0.0.0.0 \
    QUANTRAY_API_PORT=8765 \
    QUANTRAY_DATA_DIR=/data/storage

COPY --from=python-builder /install /usr/local
COPY --from=python-builder /build/quantray ./quantray

RUN mkdir -p /data/storage

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/v1/health')" || exit 1

CMD ["python", "-m", "quantray"]

# ---- Optional nginx reverse proxy ----
FROM nginx:1.27-alpine AS nginx-proxy

COPY docker/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

# Default target is the API service; use compose profile for nginx
FROM api AS default
