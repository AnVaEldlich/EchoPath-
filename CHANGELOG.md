# Changelog

## Unreleased

- **Fase 0 completa.**
- API (FastAPI): configuración por entorno, errores con formato uniforme `{ "error": { code, message, details } }`, logs JSON con `request_id`, `GET /health` (base de datos y Redis), bus de eventos en proceso, worker arq y CLI `echopath openapi`.
- Cuentas: registro e inicio de sesión con argon2, JWT de acceso de 15 minutos y refresh rotativo en cookies `httpOnly`, detección de reuso del refresh (cierra toda la familia de tokens), bloqueo tras intentos fallidos de login y cierre de sesión. Primera migración Alembic (`users`, `refresh_tokens`).
- Web (Next.js 16): landing, registro, inicio de sesión, camino vacío autenticado y página de estado; tokens de marca EchoPath, botones "3D", rutas protegidas con `proxy.ts` y `/api/v1` reenviado al API.
- `@echopath/api-client`: cliente TypeScript generado desde OpenAPI que renueva la sesión y reintenta tras un 401.
- CI en GitHub Actions (API, web y verificación del cliente generado). Guía de desarrollo en `docs/development.md`.
- Almacenamiento S3 local con SeaweedFS en lugar de MinIO (ADR 0005).
- Plan de implementación por fases, arquitectura (monolito modular + monorepo), metodología de aprendizaje, modelo de dominio y contratos de API.
- ADRs: 0001 stack (Next.js + FastAPI), 0002 monorepo (pnpm + Turborepo + uv), 0003 pipeline de voz, 0004 IA y tutor Echo.
- Reglas para agentes y personas en `.cursor/rules/` y `CLAUDE.md`.
- `docker-compose` de desarrollo (Postgres, Redis, MinIO) y ejemplo de currículo en `content/`.
