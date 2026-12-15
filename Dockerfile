# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Stage 1: Build isolated Python virtual environment
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# ---------------------------------------------------------------------------
# Stage 2: Minimal hardened runtime image
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="VektorStudio" \
      org.opencontainers.image.description="Privacy-first, self-hosted raster-to-vector workbench (Potrace + VTracer)" \
      org.opencontainers.image.licenses="AGPL-3.0-or-later"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    HOST="0.0.0.0" \
    PORT="8000" \
    VEKTORSTUDIO_JOB_ROOT="/var/lib/vektorstudio"

# Install only runtime vectorization & PDF inspection binaries (no compilers)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       potrace \
       poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated non-root user and private job storage directory
RUN groupadd --system --gid 10001 vektorstudio \
    && useradd --system --uid 10001 --gid 10001 --home-dir /app --shell /usr/sbin/nologin vektorstudio \
    && mkdir -p /var/lib/vektorstudio \
    && chown vektorstudio:vektorstudio /var/lib/vektorstudio \
    && chmod 0700 /var/lib/vektorstudio

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
# Keep application source owned by root:root (read-only for the runtime user)
COPY vektorstudio ./vektorstudio
COPY wsgi.py pyproject.toml LICENSE ./

USER vektorstudio

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/healthz', timeout=3)"]

CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers ${WORKERS:-2} --threads ${THREADS:-4} --timeout 180 --access-logfile - --error-logfile - wsgi:app"]
