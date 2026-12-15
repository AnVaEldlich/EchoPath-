# Imagen única para el API y el worker (se elige el comando al arrancar).
# Contexto de build: la raíz del repositorio (necesita content/ y apps/api/).
#   docker build -f apps/api/Dockerfile -t echopath-api .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/apps/api/.venv/bin:$PATH"

# El código resuelve REPO_ROOT desde su propia ruta, así que se conserva la estructura del monorepo.
WORKDIR /app/apps/api

# Dependencias primero para aprovechar la caché de capas.
COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY apps/api/alembic.ini apps/api/docker-entrypoint.sh apps/api/predeploy.sh ./
COPY apps/api/migrations ./migrations
COPY apps/api/src ./src
COPY content /app/content
RUN uv sync --frozen --no-dev && chmod +x docker-entrypoint.sh predeploy.sh

RUN useradd --system --uid 10001 echopath && chown -R echopath /app
USER echopath

ENV APP_ENV=production \
    CONTENT_DIR=/app/content \
    PORT=8000
EXPOSE 8000

ENTRYPOINT ["./docker-entrypoint.sh"]
# Por defecto arranca el API; el worker usa: arq echopath.worker.WorkerSettings
CMD ["sh", "-c", "fastapi run src/echopath/main.py --host 0.0.0.0 --port ${PORT}"]
