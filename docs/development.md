# Desarrollo local — EchoPath

## Requisitos

| Herramienta | Versión | Instalación en Windows |
|---|---|---|
| Node.js | 22+ | https://nodejs.org |
| pnpm | 12 | `npm install -g pnpm` (o `corepack enable` desde una terminal de administrador) |
| Python | 3.12+ | https://python.org |
| uv | 0.13+ | `winget install astral-sh.uv` o `python -m pip install --user uv` |
| Docker Desktop | — | Debe estar abierto antes de `pnpm infra:up` |

Si instalaste uv con `pip --user`, agrega `%APPDATA%\Python\Python313\Scripts` al `PATH` para que `uv` funcione en cualquier terminal (los scripts de pnpm lo llaman como `uv`).

## Primer arranque

```bash
cp .env.example .env          # valores de desarrollo; nunca subas .env
pnpm install                  # dependencias JS de todo el monorepo
pnpm infra:up                 # Postgres :5432, Redis :6379, SeaweedFS (S3) :9000
pnpm db:migrate               # alembic upgrade head
pnpm content:sync             # carga content/ (etapas, unidades, lecciones) en la base de datos
pnpm dev                      # web :3000, API :8000 (recarga en caliente) y worker arq
```

- Web: http://localhost:3000 · Estado del sistema: http://localhost:3000/health
- API (Swagger): http://localhost:8000/api/v1/docs
- La web reenvía `/api/v1/*` al API; el navegador nunca llama a `:8000` directamente.

## Comandos frecuentes

| Comando | Qué hace |
|---|---|
| `pnpm test` | Pruebas de API (pytest contra Postgres de docker), cliente y web (Vitest). |
| `pnpm lint` · `pnpm typecheck` | ruff + ESLint · mypy estricto + `tsc`. |
| `pnpm gen:api` | Exporta el OpenAPI del API y regenera `packages/api-client`. Córrelo tras cambiar un endpoint o schema; CI falla si queda desactualizado. |
| `cd apps/api && uv run alembic revision --autogenerate -m "..."` | Nueva migración (revísala antes de commitear). |
| `pnpm content:sync` | Valida `content/` y lo carga en la base de datos. Córrelo tras editar el YAML. Idempotente: lo que se borra del YAML queda archivado, no se elimina. |
| `pnpm content:difficulty` | Comprueba que la dificultad sube por etapa ([guía](progresion-de-dificultad.md)): palabras de shadowing, duración de las respuestas habladas, frases meta y ejercicios por lección. Sale con código 1 si hay avisos. |
| `pnpm content:stats` | Lecciones escritas contra la meta de cada etapa (`docs/sizing.md`). |
| `pnpm infra:down` | Detiene los contenedores (los datos quedan en volúmenes). |

## Cuenta de administrador

Para ver todas las etapas con todas las lecciones abiertas (revisar contenido o probar funciones), haz admin a tu cuenta local ([ADR 0015](decisions/0015-rol-admin.md)):

```powershell
cd apps/api
uv run echopath users set-role tu-correo@ejemplo.com admin
```

`learner` lo deshace. Aplica en la siguiente petición; recarga la página. Las lecciones siguen pidiendo su habla mínima para cerrarse. Para probar el desbloqueo normal, usa otra cuenta.

## Pruebas del API

Usan la base `echopath_test` (se crea sola) y la base 15 de Redis, así no tocan tus datos de desarrollo. Necesitan `pnpm infra:up`. El almacenamiento se simula con un fake en memoria (`tests/fakes.py`), así que no usan SeaweedFS.

## Almacenamiento de archivos (foto y grabaciones)

El navegador sube y descarga **directo** del almacenamiento con URLs prefirmadas ([ADR 0010](decisions/0010-grabaciones-y-foto-de-perfil.md)), así que el bucket debe aceptar CORS desde `WEB_ORIGIN`:

- **Local (SeaweedFS):** no hace falta nada. Responde a `PUT` y `GET` desde cualquier origen.
- **Producción (Cloudflare R2):** en la política CORS del bucket, permite los métodos `GET` y `PUT`, el origen de la web, el encabezado `Content-Type` y expón `ETag`.
- Sin `S3_ACCESS_KEY_ID` y `S3_SECRET_ACCESS_KEY`, la foto y las grabaciones responden `503 storage_unavailable`.
- Los audios caducan a los `AUDIO_RETENTION_DAYS` días; el worker (`purge_recordings`) los borra cada hora.

## Agregar un componente de shadcn/ui

```bash
cd apps/web
pnpm dlx shadcn@latest add dialog
```

Los componentes quedan en `src/components/ui/`; no se editan a mano (ajusta los tokens en `src/app/globals.css`).
