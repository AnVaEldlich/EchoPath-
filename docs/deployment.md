# Despliegue a producción

Arquitectura y motivos: [ADR 0011](decisions/0011-despliegue.md). Variables: `.env.example`.

## 1. Servicios externos

1. **Cloudflare R2:** bucket privado `echopath-audio`, token de API (lectura y escritura) y CORS: métodos `GET` y `PUT`, origen = tu dominio, encabezado `Content-Type`, exponer `ETag`.
2. **Anthropic** (`ANTHROPIC_API_KEY`) y **Deepgram** (`DEEPGRAM_API_KEY`): claves de producción.
3. **Sentry** (opcional): `SENTRY_DSN`.

## 2. Render (API + worker + Postgres + Redis)

1. Sube el repo a GitHub y haz merge a `main`.
2. En Render: **New → Blueprint**, elige el repo. Lee `render.yaml` y crea todo.
3. Cuando lo pida, completa las variables `sync:false`: `WEB_ORIGIN`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `ANTHROPIC_API_KEY`, `DEEPGRAM_API_KEY`, `SENTRY_DSN`. Si lo prefieres, rellénalas luego en el panel y redespliega. Las dos listas (API y worker) son independientes: pon el mismo valor en ambos.
4. `SECRET_KEY` se genera sola y se comparte mediante el grupo de entorno `echopath-secrets`.
5. Carga el currículo una vez (shell del servicio `echopath-api`):
   ```bash
   echopath content sync
   ```
   Repítelo cada vez que cambies `content/`.
6. Comprueba `https://<api>.onrender.com/api/v1/health` (debe dar `status: ok`) y `/api/v1/docs`.

> `preDeployCommand` requiere un plan de pago (Starter o superior). Los planes en `render.yaml` son el mínimo razonable para una beta; el gratuito duerme el servicio y no admite workers.

## 3. Vercel (web)

1. **Add New → Project**, importa el repo. *Root Directory:* `apps/web`; activa *Include source files outside of the Root Directory* (el workspace usa `packages/api-client`).
2. Variable de entorno: `API_URL=https://<api>.onrender.com` (sin `/` final).
3. Despliega. Si cambias `API_URL`, redespliega.

## 4. Dominio y verificación

1. Asigna tu dominio a Vercel y vuelve a Render para poner `WEB_ORIGIN=https://tu-dominio` exacto (API y worker).
2. Configura el origen en el CORS de R2 con el mismo dominio.
3. Prueba completa: registro → onboarding → una lección → subir una grabación → prueba de ubicación.

## 5. Operación

- Activa backups de Postgres en Render y prueba una restauración antes de abrir la beta.
- Mantén `TUTOR_DAILY_MESSAGE_LIMIT` bajo mientras midas el costo de IA.
- Las migraciones se aplican solas en cada despliegue; escríbelas retrocompatibles.
- Para probar la imagen en local: `docker build -f apps/api/Dockerfile -t echopath-api .`
