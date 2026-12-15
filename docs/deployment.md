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
5. El currículo se carga solo: el `preDeployCommand` (`apps/api/predeploy.sh`) aplica las migraciones y luego corre `echopath content sync` en cada despliegue. Para forzarlo a mano, desde la shell de `echopath-api`: `echopath content sync`.
6. Comprueba `https://<api>.onrender.com/api/v1/health` (debe dar `status: ok`) y `/api/v1/docs`.

> `preDeployCommand` requiere un plan de pago (Starter o superior). Los planes en `render.yaml` son el mínimo razonable para una beta; el gratuito duerme el servicio y no admite workers.

7. **IP real del cliente** (límite de intentos de login): `TRUSTED_PROXY_HOPS=2` supone que llegan dos proxies que agregan a `X-Forwarded-For` (el rewrite de Vercel y el proxy de Render). Compruébalo en staging antes de la beta: falla 10 logins de una cuenta desde una red (por ejemplo, datos móviles) y entra con la contraseña correcta desde otra (wifi). Si la segunda red también recibe 429, el valor no es el correcto: revisa el encabezado que recibe el API y ajusta el número.

## 3. Vercel (web)

1. **Add New → Project**, importa el repo. *Root Directory:* `apps/web`; activa *Include source files outside of the Root Directory* (el workspace usa `packages/api-client`).
2. Variables de entorno: `API_URL=https://<api>.onrender.com` (sin `/` final) y `STORAGE_ORIGIN=https://<account-id>.r2.cloudflarestorage.com`, que la política de seguridad de contenido (CSP) usa para permitir subir y reproducir audio y fotos. Sin `STORAGE_ORIGIN` se permite cualquier origen `https`.
3. Despliega. Si cambias `API_URL` o `STORAGE_ORIGIN`, redespliega (se leen en el build).

## 4. Dominio y verificación

1. Asigna tu dominio a Vercel y vuelve a Render para poner `WEB_ORIGIN=https://tu-dominio` exacto (API y worker).
2. Configura el origen en el CORS de R2 con el mismo dominio.
3. Prueba completa: registro → onboarding → una lección → subir una grabación → prueba de ubicación.

## 5. Operación

- Activa backups de Postgres en Render y prueba una restauración antes de abrir la beta.
- Mantén `TUTOR_DAILY_MESSAGE_LIMIT` bajo mientras midas el costo de IA.
- Las migraciones se aplican solas en cada despliegue; escríbelas retrocompatibles.
- Para probar la imagen en local: `docker build -f apps/api/Dockerfile -t echopath-api .`
