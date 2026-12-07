# apps/api — FastAPI + worker arq

Se crea en la **Fase 0** con `uv init --package` (paquete `echopath` en `src/echopath/`).
Estructura objetivo y reglas: `docs/architecture.md` §4 y `.cursor/rules/backend.mdc`, `ai-integrations.mdc`.

Comandos previstos:

```bash
uv run fastapi dev src/echopath/main.py   # API en :8000
uv run arq echopath.worker.WorkerSettings # worker
uv run alembic upgrade head               # migraciones
uv run echopath content sync              # cargar currículo
```
