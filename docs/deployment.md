# Despliegue a producción (Vercel + Render + R2)

Arquitectura y motivos: [ADR 0011](decisions/0011-despliegue.md). Variables: `.env.example`.

**Orden obligatorio:** R2 → Render (API) → Vercel (web) → volver a Render con el dominio final. La web necesita la URL del API, y el API necesita la URL de la web.

## 0. Antes de empezar
- El código está en `main` en GitHub y el CI pasa.
- Cuentas en Cloudflare, Render y Vercel, todas conectadas al repo (Render y Vercel por GitHub).
- Anthropic y Deepgram **no** hacen falta todavía: el código aún no los usa.

## 1. Cloudflare R2 (audio y fotos)
1. R2 → **Create bucket** `echopath-audio` (privado).
2. **Manage R2 API Tokens → Create token**, permiso *Object Read & Write* sobre ese bucket. Guarda `Access Key ID` y `Secret Access Key`.
3. Anota el endpoint: `https://<account-id>.r2.cloudflarestorage.com` (aparece en el panel del bucket).
4. Bucket → **Settings → CORS policy** (el origen real lo pones en el paso 4; puedes empezar con `https://<tu-proyecto>.vercel.app`):
   ```json
   [{"AllowedOrigins": ["https://<tu-dominio>"],
     "AllowedMethods": ["GET", "PUT"],
     "AllowedHeaders": ["Content-Type"],
     "ExposeHeaders": ["ETag"]}]
   ```

## 2. Render (API + worker + Postgres + Redis)
1. **New → Blueprint** → elige el repo y la rama `main`. Render lee `render.yaml` y propone: `echopath-db`, `echopath-redis`, `echopath-api`, `echopath-worker` y el grupo `echopath-secrets`.
2. Cuando pida valores (`sync:false`), completa **en el API y en el worker, con el mismo valor**:
   | Variable | Valor |
   |---|---|
   | `WEB_ORIGIN` | `https://<tu-proyecto>.vercel.app` (provisional; se ajusta en el paso 4) |
   | `S3_ENDPOINT_URL` | el endpoint de R2 |
   | `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | del token de R2 |
   | `SENTRY_DSN` | opcional (aún sin uso en el código) |
3. **Apply.** El primer build tarda unos minutos. El API aplica las migraciones y sincroniza el currículo antes de aceptar peticiones.
4. Verifica: `https://<api>.onrender.com/api/v1/health` debe responder `{"status":"ok",...}`.
5. Revisa los logs del API: deben mostrar la salida de `echopath content sync` con `domain_packs 1 in content`.
6. Revisa los logs del worker: debe mostrar que `arq` arrancó y que las tareas `purge_recordings` están registradas.

Notas:
- `FORWARDED_ALLOW_IPS=*` ya está en el blueprint; sin ello el límite de login vería la IP del proxy.
- Si cambias `content/`, despliega el API; el currículo se sincroniza en cada arranque.
- `preDeployCommand` y los workers requieren plan de pago (Starter o superior).

## 3. Vercel (web)
1. **Add New → Project** → importa el repo.
2. **Root Directory:** `apps/web`. Activa **Include source files outside of the Root Directory** (el workspace usa `packages/api-client`).
3. Framework: Next.js (se detecta solo). Install y build vienen de `vercel.json`; si Vercel no los toma, usa `pnpm install --frozen-lockfile` y `pnpm turbo run build --filter=@echopath/web`.
4. **Environment Variables:** `API_URL=https://<api>.onrender.com` (sin `/` final). Se lee en el build, no en tiempo de ejecución.
5. **Deploy.** Abre `https://<proyecto>.vercel.app/health`: debe mostrar el estado del API.

## 4. Dominio final
1. Vercel → **Settings → Domains**: añade tu dominio y configura el DNS que indique.
2. Render → `echopath-api` **y** `echopath-worker` → `WEB_ORIGIN=https://tu-dominio` (exacto, sin `/` final) → guarda y redespliega.
3. R2 → CORS: pon el mismo dominio en `AllowedOrigins`.
4. Si cambiaste la URL del API (dominio propio), actualiza `API_URL` en Vercel y **redespliega** la web.

## 5. Prueba de humo
Registro → onboarding → una lección → ver XP y streak → subir foto de perfil → grabar un ejercicio hablado y escucharlo en `/profile` → prueba de ubicación. Si la foto o las grabaciones fallan con 503, faltan las claves de R2; si fallan en el navegador, revisa el CORS de R2.

## 6. Operación
- Cada push a `main` redespliega web y API. Las migraciones se aplican antes del cambio de tráfico: escríbelas retrocompatibles.
- Activa los backups de Postgres en Render y prueba una restauración antes de abrir la beta.
- Cuando lleguen la transcripción y el tutor (Fases 2–3), añade `ANTHROPIC_API_KEY`, `DEEPGRAM_API_KEY` y `STT_PROVIDER=deepgram` en el API y el worker.
- Imagen en local: `docker build -f apps/api/Dockerfile -t echopath-api .`
