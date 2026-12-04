FROM python:3.12-slim-bookworm as builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    PIP_DEFAULT_TIMEOUT=100

RUN groupadd -r appgroup --gid 123 && useradd -r -m -g appgroup appuser

WORKDIR /app
COPY requirements*.txt .
RUN pip install --no-cache-dir --prefix=/install \
      $(cat requirements.txt requirements-dev.txt 2>/dev/null || echo "PyYAML requests")

ENV PYTHONPATH="/install/lib/python3.12/site-packages"
RUN usermod -aG appgroup appuser

FROM python:3.12-slim-bookworm as runtime

RUN apt-get update && \
    apt-get install --no-install-recommends -y \
        ca-certificates \
        curl \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=off

COPY --from=/install /install /usr/local/

WORKDIR /app
RUN chown appuser:appgroup /app && \
    useradd -m -g appgroup appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

CMD su -c "gunicorn liveops.webhook_app:app --bind 0.0.0.0:8001 --worker-ttl 30" appuser
