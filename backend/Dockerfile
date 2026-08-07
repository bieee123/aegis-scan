FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    SCAN_EXECUTION_MODE=queued \
    DEBUG=false

WORKDIR /app

# Scanner isolation (PRD section 54): a dedicated non-root user, a minimal
# package set, and no build toolchain. The worker/API containers built from
# this image drop capabilities and run read-only in docker-compose.prod.yml.
RUN groupadd --gid 10001 aegisscan \
    && useradd --uid 10001 --gid 10001 --shell /usr/sbin/nologin --no-create-home aegisscan \
    && mkdir -p /tmp/aegisscan && chown -R aegisscan:aegisscan /tmp/aegisscan

COPY pyproject.toml ./
COPY app ./app
COPY prompts ./prompts
COPY alembic.ini ./
COPY alembic ./alembic

RUN pip install --no-cache-dir . \
    && chown -R aegisscan:aegisscan /app

# Persistable cache dir (read-only rootfs means only explicitly mounted writable
# paths can be written; the worker needs a scratch dir for tool temp files).
VOLUME ["/tmp/aegisscan"]

USER aegisscan

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3).status==200 else 1)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
