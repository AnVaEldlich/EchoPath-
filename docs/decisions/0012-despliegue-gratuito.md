# ADR 0012 — Despliegue gratuito para demo y beta cerrada

- **Estado:** Aceptado (reemplaza las partes de pago del [ADR 0011](0011-despliegue.md))
- **Fecha:** 2026-12-15

## Contexto

El ADR 0011 usaba planes de pago de Render (worker, Postgres, Redis y `preDeployCommand`). Para una demo o una beta con pocas personas se busca costo cero.

## Decisión

| Pieza | Servicio gratuito |
|---|---|
| Web | Vercel Hobby |
| API + worker | **Un solo** Web Service gratuito de Render (imagen `apps/api/Dockerfile`) |
| Postgres | Neon |
| Redis | Upstash (`rediss://`) |
| Audio | Backblaze B2 (API S3), o Supabase Storage / Cloudflare R2 |

- El contenedor arranca con `start.sh`: `alembic upgrade head`, el worker de `arq` en segundo plano y el API como proceso principal. `RUN_WORKER=0` y `RUN_MIGRATIONS=0` lo desactivan si más adelante se separan los servicios.
- `docker-entrypoint.sh` adapta `DATABASE_URL` (`sslmode` → `ssl`, sin `channel_binding`) para asyncpg.
- Se elimina `render.yaml`: los Blueprints crean servicios de pago por defecto. Los servicios se crean a mano ([deployment.md](../deployment.md)).

## Consecuencias

- El servicio gratuito se duerme tras ~15 min sin tráfico: la primera petición tarda de 30 a 60 s. Mientras duerme tampoco corre el worker (la purga de audios se retrasa, no se pierde).
- 512 MB de RAM compartidos entre API y worker.
- Si el worker muere, no se reinicia solo; reiniciar el servicio lo recupera.
- Los límites y precios gratuitos cambian: revisarlos antes de depender de ellos.
- Para producción real, volver al ADR 0011 (servicios separados y planes de pago).
