# ─────────────────────────────────────────────────────────────────
# Stage 1 — Builder
# Installs dependencies into a virtual environment so we can copy
# only the venv into the final image (keeps the image lean and
# avoids shipping pip, wheel, and build tools to production).
# ─────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# System packages needed to compile pyodbc (MSSQL driver).
# These are only needed at build time; the final stage gets the
# pre-built .so from the venv copy.
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip && \
    # pyodbc is optional (only used when DB_TYPE=mssql); ignore if it
    # fails to compile in CI or on non-MSSQL deployments.
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt || \
    grep -v "^pyodbc" requirements.txt | /opt/venv/bin/pip install --no-cache-dir -r /dev/stdin


# ─────────────────────────────────────────────────────────────────
# Stage 2 — Runtime
# Minimal image: only the app, the venv, and the ODBC runtime lib.
# ─────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="ERP/POS AI Middleware" \
      org.opencontainers.image.description="Local AI-powered suggestions via Ollama. 100% on-premise." \
      org.opencontainers.image.source="https://github.com/jeyachandran123/Python-AI-project"

# ODBC runtime (needed by pyodbc at runtime when DB_TYPE=mssql)
RUN apt-get update && apt-get install -y --no-install-recommends \
        unixodbc \
    && rm -rf /var/lib/apt/lists/*

# Copy only the built venv from the builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Non-root user for security
RUN useradd --create-home --shell /bin/bash appuser
WORKDIR /app
RUN mkdir -p /app/logs && chown appuser:appuser /app/logs
USER appuser

# Copy application source
COPY --chown=appuser:appuser app/ ./app/
COPY --chown=appuser:appuser sample_db/ ./sample_db/
COPY --chown=appuser:appuser alembic/ ./alembic/
COPY --chown=appuser:appuser alembic.ini .

# Pre-seed the SQLite sample database so the container works out of
# the box without any external database configured.
RUN python sample_db/seed.py

# Runtime configuration — all overridable via environment variables
# or a mounted .env file (see docker-compose.yml).
ENV APP_HOST="0.0.0.0" \
    APP_PORT="8000" \
    DB_TYPE="sqlite" \
    SQLITE_PATH="sample_db/sample.db" \
    LOG_LEVEL="INFO"

EXPOSE 8000

# Healthcheck — Docker will restart the container if /health/ping
# stops returning 200 (e.g. the process crashes or hangs).
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/live')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
