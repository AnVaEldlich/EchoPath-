# apps/api — FastAPI + worker arq

Paquete Python `echopath` (en `src/echopath/`), gestionado con uv. Estructura y reglas: `docs/architecture.md` §4 y `.cursor/rules/backend.mdc`, `ai-integrations.mdc`.

```bash
uv run fastapi dev src/echopath/main.py --port 8000   # API con recarga
uv run arq echopath.worker.WorkerSettings             # worker
uv run alembic upgrade head                           # migraciones
uv run pytest                                         # pruebas (necesitan pnpm infra:up)
uv run ruff check . && uv run mypy                    # lint y tipos
uv run echopath openapi --output openapi.json         # exportar el esquema OpenAPI
```
