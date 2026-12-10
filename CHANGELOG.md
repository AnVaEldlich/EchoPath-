# Changelog

## Unreleased

- **Fase 1: gamificación (E07).**
- Módulo `gamification` con las tablas `daily_activity`, `streaks` y `xp_ledger`, y `GET /gamification/summary`. Escucha los eventos de `learning`.
- Streak por día local con freezes (1 al empezar y 1 cada 7 días, máximo 2). Se evalúa al leerlo, sin cron.
- Meta diaria con los minutos de cada lección completada, y XP de cada lección con media recompensa al repetirla.
- Web: llama del streak en el encabezado, tarjeta de meta diaria con la semana en el camino, progreso del día en el resumen de la lección y "Your progress" en el perfil.
- El reloj del API es una dependencia (`core/clock.py`), para probar cambios de día y de zona horaria.
- Los intentos guardan su pasada (`run`), así que repetir una lección ya no depende de las marcas de tiempo.
- Si un suscriptor del bus de eventos falla, se registra en el log sin tumbar la petición.
- Corregido: la asistente de onboarding volvía al paso 1 cuando la ventana recuperaba el foco.
- **Fase 1: camino y reproductor (E05/E06).**
- Mapa del camino en `/learn`: etapas, unidades y lecciones con estados bloqueada / disponible / en curso / completada, horas de la etapa y botón para seguir. Las etapas del tramo C2 aparecen como "próximamente".
- Reproductor en `/lesson/[id]`: un ejercicio por pantalla, barra de progreso, calificación en el servidor, panel verde o ámbar y resumen final. Retoma a mitad de lección.
- Los 5 ejercicios de la Fase 1 (`listen_and_repeat`, `shadowing` con resaltado palabra por palabra, `dictation`, `listen_and_answer`, `speak_prompt`) con sus evaluadores. Hooks `usePlayer` y `useRecorder` en `lib/audio/`.
- Módulo `learning`: tablas `lesson_progress`, `exercise_attempts` y `stage_progress`; `GET /learning/path`, `GET /learning/lessons/{id}`, `POST /learning/attempts` (idempotente) y `POST /learning/lessons/{id}/complete`. Publica `ExerciseAttempted` y `LessonCompleted` para la gamificación.
- Audio del MVP con la voz del navegador y grabación local ([ADR 0008](docs/decisions/0008-audio-del-mvp.md)).
- Unidad "Your daily stand-up" de la Etapa 1 completa: 6 lecciones.
- **Fase 1, primera parte.**
- Currículo como código ([ADR 0007](docs/decisions/0007-carga-del-curriculo.md)): esquemas Pydantic de dominios, etapas, unidades, lecciones y de los 5 tipos de ejercicio de la Fase 1; `echopath content validate | sync | stats` (`pnpm content:sync`, `pnpm content:stats`); tablas `domain_packs`, `stages`, `units`, `lessons`, `exercises` con archivado en lugar de borrado. La CI valida `content/`.
- Onboarding (`/onboarding`): área y rol, meta C1 o C2, meta diaria con los meses estimados hasta la meta, idioma de las explicaciones y objetivo opcional. Tabla `learner_profiles`; `GET /onboarding/options`, `GET`/`PUT`/`PATCH /onboarding/profile`. Las cuentas nuevas van al onboarding, y el camino redirige allí mientras no haya perfil.
- Perfil (`/profile`): plan de aprendizaje, cuenta (nombre, zona horaria, idioma) y contraseña. `PATCH /me`; un cambio de zona horaria espera al siguiente día local una vez el usuario fue ubicado. `POST /auth/change-password` cierra las demás sesiones y mantiene la actual.
- **Camino hasta C2** ([ADR 0006](docs/decisions/0006-ruta-c2.md)): tramo C1 (etapas 1–5, 220 h) y tramo C2 (etapas 6–7, +150 h), meta de nivel elegida por el usuario, umbral de checkpoint por etapa y 5 ejercicios nuevos para C2. Las 7 etapas tienen su `stage.yaml` en `content/`.
- Dimensionamiento del plan en `docs/sizing.md`: meses según la meta diaria, ~720 lecciones por área, consumo de IA por estudiante y semanas de desarrollo.
- Plan reorganizado en hitos (A beta, B ruta C1, C ruta C2), épicas E01–E15 y fases; nueva Fase 8 (ruta C2). Perfil y ajustes del usuario (E02) y cambio de contraseña entran en la Fase 1.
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
- `docker-compose` de desarrollo (Postgres, Redis, SeaweedFS) y ejemplo de currículo en `content/`.
