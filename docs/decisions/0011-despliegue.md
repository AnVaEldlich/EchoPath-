# ADR 0011 — Despliegue: Vercel + Render + Cloudflare R2

- **Estado:** Aceptado; sustituido en parte por el [ADR 0012](0012-despliegue-gratuito.md) (opción gratuita)
- **Fecha:** 2026-12-14

## Contexto

El plan ([implementation-plan.md](../implementation-plan.md)) fijaba Vercel (web), Render (API, worker, Postgres, Redis) y Cloudflare R2 (audio). El API necesita Postgres, Redis y un worker de `arq` que corre de forma continua; eso no cabe en funciones serverless, por lo que el backend no puede ir en Vercel.

## Decisión

- **Web** en Vercel (`vercel.json`, *Root Directory* `apps/web`). `API_URL` apunta al API de Render y Next reenvía `/api/v1/*`, así las cookies siguen siendo de primer partido.
- **API y worker** en Render con la misma imagen Docker (`apps/api/Dockerfile`, contexto = raíz del repo porque necesita `content/`). Definidos en `render.yaml` junto con Postgres 16 y Redis (`noeviction`, porque `arq` guarda ahí sus trabajos).
- **Migraciones** con `preDeployCommand: alembic upgrade head`: se aplican antes de cambiar el tráfico, por lo que cada migración debe ser compatible con la versión anterior del código.
- **Audio** en Cloudflare R2 vía `integrations/storage/port.py` (sin cambios de código).
- **STT** en producción: Deepgram (`STT_PROVIDER=deepgram`); faster-whisper necesita más RAM de la que justifica el MVP.

## Consecuencias

- Costo base aproximado: 2 servicios Starter + Postgres + Redis en Render; Vercel y R2 caben en sus planes gratuitos al inicio.
- Cambiar `API_URL` exige redesplegar la web (los `rewrites` se resuelven en el build).
- Mover a otro proveedor (Railway, Fly.io) solo requiere reutilizar el Dockerfile y las mismas variables.
