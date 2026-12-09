# EchoPath — guía para agentes

E-learning de speaking/listening (B1–B2 → C1 → C2). Monorepo: `apps/web` (Next.js), `apps/api` (FastAPI + arq), `packages/api-client` (generado), `content/` (YAML).

Antes de cambiar código:

1. Lee `docs/implementation-plan.md` (fase actual) y `docs/architecture.md`.
2. Sigue las reglas de `.cursor/rules/` — son la fuente de verdad:
   - Siempre: `architecture.mdc`, `security.mdc`, `coding-style.mdc`.
   - Backend: `backend.mdc`, `ai-integrations.mdc`. Frontend: `frontend.mdc`, `design-ux.mdc`.
   - Ejercicios y contenido: `exercises.mdc`, `content.mdc`. Pruebas: `testing.mdc`.
3. Una dependencia o servicio nuevo requiere un ADR en `docs/decisions/` primero.

Reglas que más se rompen:

- La lógica de negocio (XP, streak, desbloqueos, calificación) va en el API, nunca en el frontend.
- Un módulo no importa modelos ni repositorios de otro.
- Proveedores (Claude, STT, TTS, S3) solo vía `integrations/<x>/port.py`; en pruebas, fakes.
- Tipos del API en el frontend solo desde `packages/api-client`.
