# Arquitectura — EchoPath

## 1. Vista general

```text
┌──────────────────────────┐        HTTPS (JSON, SSE)        ┌──────────────────────────┐
│  apps/web  (Next.js)     │ ──────────────────────────────▶ │  apps/api  (FastAPI)     │
│  UI, mapa, reproductor,  │ ◀────────────────────────────── │  monolito modular        │
│  grabador, tutor         │                                 │  /api/v1/...             │
└────────────┬─────────────┘                                 └──────┬─────────┬─────────┘
             │ subida directa de audio                              │         │ jobs
             │ (URLs prefirmadas S3)                                │         ▼
             ▼                                                      │   ┌─────────────┐
     ┌───────────────┐                                              │   │ worker (arq)│
     │ R2 / Seaweed  │ ◀────────────────────────────────────────────┼───│ transcribir,│
     │ audio         │                                              │   │ analizar,   │
     └───────────────┘                                              │   │ cron streak │
                                                                    ▼   └──────┬──────┘
                                                        ┌──────────────┐  ┌───▼────────────┐
                                                        │ PostgreSQL 16│  │ Redis 7        │
                                                        └──────────────┘  │ cola + caché   │
                                                                          └────────────────┘
             Proveedores externos (detrás de puertos/adaptadores en apps/api/src/echopath/integrations):
             Claude (feedback, tutor, contenido) · Deepgram / faster-whisper (STT) · Azure (TTS, pronunciación)
```

- **Monolito modular** en el backend: un solo despliegue, módulos con fronteras claras. Se separa en servicios solo si una carga lo exige (por ejemplo, el worker de transcripción ya corre en su propio proceso).
- **El frontend no tiene lógica de negocio.** Next.js renderiza y orquesta la UI; las reglas (XP, streak, desbloqueos, evaluación) viven en el API.
- **El audio nunca pasa por el API**: el navegador sube directo al almacenamiento con URLs prefirmadas; el API solo registra metadatos y encola trabajos.

## 2. Estructura del monorepo

```text
EchoPath/
├── apps/
│   ├── web/                 # Next.js (UI)
│   └── api/                 # FastAPI + worker arq (mismo paquete Python)
├── packages/
│   └── api-client/          # Tipos y cliente TS generados desde el OpenAPI del API
├── content/                 # Currículo versionado en YAML (etapas, unidades, lecciones, packs por área)
├── infra/
│   └── docker-compose.yml   # Postgres, Redis, SeaweedFS (S3) para desarrollo
├── docs/                    # Plan, arquitectura, ADRs
├── .cursor/rules/           # Reglas para agentes y personas (fuente de verdad del estilo)
├── CLAUDE.md                # Punto de entrada para Claude Code → apunta a las reglas
├── package.json             # Workspace pnpm + scripts de Turborepo
├── pnpm-workspace.yaml
└── turbo.json
```

Decisión en [ADR 0002](decisions/0002-monorepo.md).

## 3. Módulos de dominio

Los mismos nombres se usan en el backend (`apps/api/src/echopath/modules/<módulo>`) y en el frontend (`apps/web/src/features/<módulo>`).

| Módulo | Responsabilidad |
|---|---|
| `identity` | Usuarios, autenticación, sesiones, borrado de cuenta. |
| `onboarding` | Perfil de aprendizaje (área, meta de nivel C1/C2, meta diaria) y su edición desde `/profile`, y prueba de ubicación. |
| `curriculum` | Contenido: etapas, unidades, lecciones, ejercicios, packs por área. Solo lectura en tiempo de ejecución; se escribe con `content sync`. |
| `learning` | Camino del usuario, desbloqueos, intentos de ejercicio, progreso de lección, horas acumuladas. |
| `speech` | Grabaciones (cortas y Free Talk), subidas multiparte, transcripciones. |
| `feedback` | Análisis de lo hablado: métricas de fluidez, correcciones, rúbrica, reportes, banco de errores. |
| `gamification` | XP, meta diaria, streak, freezes, logros. |
| `tutor` | Conversaciones con el tutor Echo, límites y uso. |
| `notifications` | Eventos en vivo (SSE), recordatorios, Web Push. |
| `privacy` | Exportar los datos del usuario: junta lo que cada módulo entrega con `export_for_user` en su servicio. El borrado de la cuenta vive en `identity`. |

### Comunicación entre módulos

- Un módulo **no importa** modelos ni repositorios de otro. Solo usa su `service.py` público.
- Efectos secundarios entre módulos vía **eventos de dominio** en un bus en proceso:
  `ExerciseAttemptRecorded`, `LessonCompleted`, `RecordingTranscribed`, `FeedbackReady`, `DailyGoalReached`.
  Ejemplo: `learning` publica `LessonCompleted` → `gamification` suma XP y actualiza el streak → `notifications` avisa al navegador.

## 4. Backend (`apps/api`)

```text
apps/api/
├── pyproject.toml                 # gestionado con uv
├── alembic.ini
├── migrations/                    # Alembic
├── src/echopath/
│   ├── main.py                    # crea la app FastAPI, monta routers /api/v1
│   ├── worker.py                  # configuración de arq (jobs + cron)
│   ├── cli.py                     # `echopath content sync`, utilidades
│   ├── core/                      # transversal: config, db, seguridad, errores, eventos, logging
│   │   ├── config.py              # pydantic-settings (lee .env)
│   │   ├── db.py                  # engine async, sesión por request
│   │   ├── security.py            # hashing, JWT, dependencias current_user
│   │   ├── errors.py              # AppError → respuesta JSON uniforme
│   │   └── events.py              # bus de eventos en proceso
│   ├── integrations/              # puertos y adaptadores de proveedores externos
│   │   ├── llm/                   # port.py + claude.py                      (llega en la Fase 2)
│   │   ├── stt/                   # port.py + faster_whisper.py + deepgram.py (Fase 2)
│   │   ├── tts/                   # port.py + azure.py                       (Fase 2, ADR pendiente)
│   │   ├── pronunciation/         # port.py + azure.py                       (Fase 5)
│   │   └── storage/               # port.py + s3.py (SeaweedFS en local / R2) ✔
│   └── modules/
│       └── <módulo>/
│           ├── router.py          # HTTP: valida entrada, llama al servicio, devuelve schema
│           ├── schemas.py         # DTOs Pydantic (entrada/salida de la API)
│           ├── service.py         # casos de uso; única puerta pública del módulo
│           ├── repository.py      # consultas SQLAlchemy
│           ├── models.py          # tablas ORM
│           ├── jobs.py            # (opcional) tareas arq del módulo
│           └── prompts/           # (opcional) prompts versionados del módulo
└── tests/
    ├── unit/
    └── integration/               # contra Postgres real (docker) y proveedores falsos
```

Capas y dependencias permitidas: `router → service → repository → models`. `service` puede usar `integrations/*` solo a través de su `port.py`.

## 5. Frontend (`apps/web`)

```text
apps/web/src/
├── app/                          # rutas (App Router)
│   ├── (marketing)/              # landing pública
│   ├── (auth)/login, register
│   ├── (onboarding)/onboarding   # perfil + prueba de ubicación
│   └── (app)/                    # requiere sesión; layout con barra de streak/XP
│       ├── learn/                # mapa del camino
│       ├── lesson/[lessonId]/    # reproductor de lecciones (pantalla completa)
│       ├── practice/free-talk/   # grabador 15/30 min
│       ├── reports/[id]/         # reporte de Free Talk
│       ├── progress/             # horas, etapas, estadísticas
│       └── profile/
├── features/<módulo>/            # components/ hooks/ api/ store/ types.ts
│   └── lesson-player/
│       ├── player.tsx            # máquina de estados de la lección
│       └── exercises/            # un directorio por tipo de ejercicio
│           ├── registry.ts       # type → componente
│           ├── shadowing/
│           ├── dictation/
│           └── ...
├── components/
│   ├── ui/                       # shadcn/ui (generado con la CLI; no editar a mano)
│   └── shared/                   # piezas reutilizables propias (ProgressRing, XPBadge...)
├── lib/                          # api.ts (cliente tipado), motion.ts, form-errors.ts, utils
└── proxy.ts                      # protege las rutas de (app) (antes "middleware")
```

Los tokens de diseño (colores, radios, sombra "3D") viven en `src/app/globals.css` (`@theme`), donde los espera shadcn/ui.

### Sesión y llamadas al API

- El navegador solo habla con el origen de la web. `next.config.ts` reenvía `/api/v1/*` a FastAPI (`API_URL`), así las cookies son de primera parte.
- Cookies que pone el API: `ep_access` (JWT de 15 min, `httpOnly`, path `/`), `ep_refresh` (token rotativo, `httpOnly`, path `/api/v1/auth`) y `ep_session` (marcador sin secreto, path `/`).
- `src/proxy.ts` revisa `ep_session` para mandar al login a quien no tiene sesión; es una barrera optimista, la autoridad es el API.
- `packages/api-client` renueva la sesión y reintenta una vez cuando recibe 401; si no puede, la consulta falla con `ApiError` 401 y `AppShell` redirige a `/login?next=...`.
- Datos del servidor en componentes cliente con TanStack Query (hooks en `features/<m>/api/`).

### Motor de ejercicios

El corazón del producto. Cada tipo de ejercicio es un **plugin** con tres piezas:

1. **Esquema** (`content/schema` + `curriculum/schemas.py`): qué datos trae el ejercicio.
2. **Componente** (`features/lesson-player/exercises/<tipo>/`): cómo se ve y cómo captura la respuesta.
3. **Evaluador** (`learning/evaluators/<tipo>.py`): cómo se califica el intento en el servidor.

Agregar un tipo nuevo = agregar esas tres piezas y registrarlo; el reproductor no cambia.

## 6. Flujos clave

### 6.1 Intento de ejercicio hablado (corto)

1. El navegador graba (≤ 60 s) y pide `POST /speech/uploads` → recibe URL prefirmada.
2. Sube el audio directo al almacenamiento (SeaweedFS en local, R2 en producción).
3. `POST /learning/attempts` con `exercise_id`, `upload_id`, `client_attempt_id` (idempotencia).
4. El API transcribe en línea si el audio es corto (< 20 s) o encola el job; evalúa con el evaluador del tipo.
5. Responde (o emite por SSE) el resultado: transcripción, puntaje, correcciones breves.
6. Se publica `ExerciseAttemptRecorded` → se suman segundos hablados al día.

### 6.2 Free Talk (15/30 min)

1. `POST /speech/recordings` crea la grabación y una subida multiparte.
2. El navegador graba con `MediaRecorder` en trozos de 10 s, guarda cada trozo en IndexedDB y lo sube como parte.
3. `POST /speech/recordings/{id}/complete` cierra la subida y encola `transcribe_recording`.
4. Worker: transcribe (palabras con tiempos y confianza) → `compute_fluency_metrics` → `analyze_with_llm` (salida estructurada) → guarda `SessionReport`.
5. `FeedbackReady` → SSE al navegador; los errores pasan al banco de errores.

### 6.3 Streak

- Un **día activo** es una fecha local (zona horaria del usuario) en la que se completó al menos una lección **o** se hablaron ≥ 5 minutos.
- `daily_activity` acumula por `(user_id, local_date)`. La fecha local usa la zona horaria vigente en el momento de la práctica (un cambio de zona espera al siguiente día local).
- `gamification` escucha `ExerciseAttempted` y `LessonCompleted` de `learning`. Si un suscriptor falla, el error se registra en el log y la lección queda guardada igual.
- **Sin cron de medianoche:** el streak se actualiza cuando hay actividad y se evalúa al leerlo.
  - Al volver, los días perdidos se cubren con freezes si alcanzan; si no, el streak vuelve a 1.
  - Mientras tanto, el resumen muestra 0 cuando los freezes ya no alcanzan.
  - Las notificaciones de "streak en riesgo" (Fase 6) sí necesitarán un trabajo programado.
- **Freezes:** 1 al empezar y 1 más cada 7 días de streak, con un máximo de 2 guardados.
- **Felicitación por la meta:** la finalización que cruza la meta queda registrada (`daily_activity.goal_met_ref`, con el mismo formato `<lección>#<pasada>` del libro de XP). `POST /learning/lessons/{id}/complete` la devuelve como `daily_goal_reached`, así que reintentar la petición da la misma respuesta y repetir la lección ese día no vuelve a celebrar. La web solo muestra el aviso.
- **Meta diaria:** cada lección completada suma sus `estimated_minutes`, y el Free Talk sumará sus minutos reales. Las horas de etapa siguen usando los segundos medidos de habla y escucha.
- **XP:** una lección da su `xp_reward` la primera vez y la mitad (redondeada hacia arriba) en cada repetición. Cada ganancia queda en `xp_ledger`, sin duplicados.

Pipeline de voz en [ADR 0003](decisions/0003-speech-pipeline.md).

## 7. Convenciones transversales

- **API versionada** en `/api/v1`. Errores con forma `{ "error": { "code", "message", "details" } }`.
- **Tipos compartidos** solo por generación desde OpenAPI. Nadie escribe a mano tipos del API en el frontend.
- **Fechas** en UTC en la base; la fecha local solo para streak y metas.
- **Idioma**: interfaz de la app en inglés (inmersión); explicaciones del tutor y del feedback en inglés o español según la preferencia del usuario. Código y nombres en inglés. Documentación en español.
- **Configuración** solo por variables de entorno (`.env`, ver `.env.example`).
