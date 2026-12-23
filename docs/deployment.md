# Despliegue (modo gratuito)

Decisión y límites: [ADR 0012](decisions/0012-despliegue-gratuito.md). Variables: `.env.example`.
Los planes gratuitos cambian; verifica los límites vigentes en cada sitio.

## 0. Antes de empezar
1. Merge a `main` y push a GitHub (los servicios despliegan desde el repo).
2. Genera una `SECRET_KEY`:
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(64))"
   ```

## 1. Postgres — Neon
1. Crea un proyecto en neon.tech (región cercana a la de Render).
2. En **Connect**, desactiva *Connection pooling* y copia la cadena **directa** (`postgresql://...neon.tech/...?sslmode=require`). El pooler (pgbouncer) no se lleva bien con asyncpg.
3. Esa cadena es tu `DATABASE_URL`; el contenedor la adapta solo.

## 2. Redis — Upstash
1. Crea una base Redis en upstash.com.
2. Copia la URL TCP con TLS: `rediss://default:<password>@<host>:6379`. Es tu `REDIS_URL`.

## 3. Audio (S3) — Backblaze B2
1. Crea un bucket **privado** (p. ej. `echopath-audio`) y una *Application Key* con acceso a ese bucket.
2. Anota: `keyID` → `S3_ACCESS_KEY_ID`, `applicationKey` → `S3_SECRET_ACCESS_KEY`, endpoint `https://s3.<región>.backblazeb2.com` → `S3_ENDPOINT_URL`, y la región (p. ej. `us-west-004`) → `S3_REGION` (no uses `auto`).
3. CORS del bucket: orígenes = tu dominio de Vercel; métodos `GET` y `PUT`; encabezados `Content-Type`; exponer `ETag`. (B2: *Bucket Settings → CORS Rules*, o la CLI.)
4. Sin estas variables la app funciona, pero foto y grabaciones responden `503`.

## 4. API + worker — Render (Web Service gratuito, a mano)
1. **New → Web Service** → conecta el repo, rama `main`.
2. *Runtime:* Docker · *Dockerfile Path:* `apps/api/Dockerfile` · *Docker Build Context:* `.` (raíz) · *Instance type:* **Free**.
3. *Health Check Path:* `/api/v1/health`.
4. Variables de entorno:

| Variable | Valor |
|---|---|
| `APP_ENV` | `production` |
| `SECRET_KEY` | la generada en el paso 0 |
| `DATABASE_URL` | Neon (paso 1) |
| `REDIS_URL` | Upstash (paso 2) |
| `WEB_ORIGIN` | `https://<tu-proyecto>.vercel.app` (sin `/` final) |
| `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | B2 (paso 3) |

   `ANTHROPIC_API_KEY`, `DEEPGRAM_API_KEY` y `SENTRY_DSN` aún no se usan en el código; omítelas.
5. Al desplegar, el contenedor ejecuta `alembic upgrade head`, lanza el worker y arranca el API (`start.sh`).
6. Carga el currículo una vez. El plan gratuito no tiene shell, así que hazlo desde tu PC apuntando a la base de Neon:
   ```powershell
   cd apps/api
   $env:DATABASE_URL = "<cadena de Neon>"; $env:SECRET_KEY = "<la misma>"
   uv run echopath content sync
   ```
   Repítelo cada vez que cambies `content/`. Con la misma conexión puedes hacer admin a tu cuenta: `uv run echopath users set-role <tu-correo> admin` ([ADR 0015](decisions/0015-rol-admin.md)).
7. Verifica `https://<api>.onrender.com/api/v1/health` → `status: ok`.

## 5. Web — Vercel (Hobby)
1. **Add New → Project**, importa el repo. *Root Directory:* `apps/web`; activa *Include source files outside of the Root Directory*.
2. Variable: `API_URL=https://<api>.onrender.com` (sin `/` final).
3. Despliega. Si cambias `API_URL`, redespliega (los `rewrites` se fijan en el build).
4. Vuelve a Render y confirma que `WEB_ORIGIN` coincide con la URL final de Vercel.

## 6. Prueba y límites
- Smoke test: registro → onboarding → una lección → subir una grabación → prueba de ubicación.
- La primera petición tras un rato de inactividad tarda 30–60 s (el servicio gratuito se duerme).
- Para evitarlo no uses "pings" automáticos sin revisar los términos de Render; mejor pasa a un plan de pago cuando haya usuarios reales.
- Imagen en local: `docker build -f apps/api/Dockerfile -t echopath-api .`
