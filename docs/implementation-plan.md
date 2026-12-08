# Plan de implementación — EchoPath

> **EchoPath**: un camino diario (estilo Duolingo/Brilliant) para pasar de **B1/B2 a C1 en speaking y listening**.
> El nombre viene de las dos ideas centrales: *echo* (escuchar e imitar: shadowing) y *path* (un mapa de etapas que se recorre todos los días).

Documentos relacionados:

- [architecture.md](architecture.md): sistemas, módulos, flujo de datos.
- [learning-methodology.md](learning-methodology.md): técnicas, etapas, horas, personalización.
- [domain-model.md](domain-model.md): entidades y tablas.
- [api.md](api.md): contratos HTTP.
- [decisions/](decisions/): ADRs (stack, monorepo, pipeline de voz, tutor IA).

---

## 1. Visión del producto

| Principio | Qué significa en la práctica |
|---|---|
| **Hablar > estudiar gramática** | Cada lección obliga a usar la voz. No hay lecciones de solo lectura. La gramática aparece solo como corrección de lo que el usuario dijo. |
| **Rutina, no examen** | Meta diaria en minutos hablados, streak, lecciones cortas (5–10 min) y una sesión larga opcional (Free Talk de 15/30 min). Sin "vidas" que castiguen el error. |
| **Solo B1–B2 → C1** | Onboarding con prueba de ubicación. Si el resultado es A2 o menor, la plataforma no admite al usuario (le recomienda volver al llegar a B1). |
| **Personalizado por área** | Un desarrollador practica daily stand-ups, code reviews y entrevistas técnicas; una enfermera, handoffs y conversaciones con pacientes. Las técnicas son las mismas; el contenido cambia. |
| **Feedback inmediato y concreto** | Transcripción + correcciones ("you said → better") + métricas de fluidez (palabras por minuto, pausas, muletillas). |
| **Ayuda a un clic** | Un mini tutor ("Echo") en el costado de cada lección, como en Brilliant. |

### Público objetivo

Adultos hispanohablantes en B1/B2 con una meta profesional concreta (IT al inicio, luego más áreas).

### Métrica norte

**Horas de speaking + listening efectivas acumuladas** (tiempo con micrófono activo o audio reproducido dentro de un ejercicio, no tiempo con la app abierta). Cada etapa del camino tiene una meta de horas; ver [learning-methodology.md](learning-methodology.md#4-horas-y-etapas).

---

## 2. Stack elegido (resumen)

Detalle y alternativas descartadas en [ADR 0001](decisions/0001-stack.md).

| Capa                   | Tecnología                                                                                                                |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Frontend               | **Next.js 16 (App Router) + React 19 + TypeScript estricto**                                                              |
| UI                     | **Tailwind CSS v4 + shadcn/ui (Radix)**, **Motion** (animaciones), **Lottie** (celebraciones), **lucide-react** (íconos)  |
| Estado                 | **TanStack Query** (estado del servidor) + **Zustand** (estado local del reproductor de lecciones)                        |
| Formularios            | React Hook Form + Zod                                                                                                     |
| Audio en navegador     | MediaRecorder (Opus/WebM), **wavesurfer.js** (ondas y comparación en shadowing), IndexedDB (buffer de grabaciones largas) |
| Backend                | **Python 3.12 + FastAPI**, Pydantic v2, **SQLAlchemy 2 (async) + Alembic**                                                |
| Base de datos          | **PostgreSQL 16**                                                                                                         |
| Cola / caché           | **Redis 7 + arq** (jobs asíncronos y cron)                                                                                |
| Archivos de audio      | Almacenamiento S3: **SeaweedFS** en local, **Cloudflare R2** en producción                                                |
| Speech-to-text         | Puerto `SpeechToText`: **faster-whisper** (local/MVP) y **Deepgram** (producción)                                         |
| Text-to-speech         | **Azure Neural TTS** (voces y acentos variados + marcas de tiempo por palabra para el shadowing tipo karaoke)             |
| Pronunciación          | **Azure Pronunciation Assessment** (fase 5)                                                                               |
| LLM (feedback y tutor) | **Claude (**`claude-opus-5-5`**) con el SDK oficial** `anthropic`                                                         |
| Monorepo               | **pnpm workspaces + Turborepo** (JS) y **uv** (Python)                                                                    |
| Pruebas                | Vitest + Testing Library + Playwright (web); pytest + httpx (api)                                                         |
| Despliegue             | Vercel (web) + Render (api, worker, Postgres, Redis) + Cloudflare R2                                                      |
| Observabilidad         | Sentry (web y api), logs JSON estructurados                                                                               |

---

## 3. Fases

Cada fase termina con algo usable. Estimaciones pensadas para una persona a medio tiempo.

### Fase 0 — Fundaciones (1–2 semanas) ✅

**Objetivo:** el repo corre de punta a punta en local con un solo comando y CI verde.

- [x] Instalar `uv` y `pnpm` (ver [development.md](development.md)).
- [x] `apps/api`: proyecto FastAPI con la estructura de [architecture.md](architecture.md#4-backend-appsapi), `GET /health`, configuración con `pydantic-settings`, logging JSON con `request_id`.
- [x] Alembic con la primera migración (`users`, `refresh_tokens`).
- [x] `apps/web`: Next.js 16 con Tailwind v4, shadcn/ui, tokens de marca, landing y página `/health` que consulta el API.
- [x] `packages/api-client`: tipos generados desde el OpenAPI de FastAPI (`openapi-typescript` + `openapi-fetch`) con renovación automática de la sesión.
- [x] `infra/docker-compose.yml` (Postgres, Redis, SeaweedFS) funcionando.
- [x] Turborepo: `pnpm dev` levanta web + api + worker.
- [x] CI en GitHub Actions: lint, typecheck, pruebas y build de web y api; migraciones contra los modelos; verificación de que el cliente generado esté al día.
- [x] Autenticación: registro/login con email + contraseña (argon2), JWT de acceso (15 min) y refresh rotativo con detección de reuso, en cookies `httpOnly`; límite de intentos fallidos de login. Google OAuth queda para la fase 6.

**Hecho cuando:** un usuario se registra, inicia sesión y ve una pantalla vacía de "Path" autenticada; CI verde. Verificado en el navegador (escritorio y móvil) el 2026-12-07; la CI corre al subir la rama.

### Fase 1 — MVP del camino (3–4 semanas)

**Objetivo:** el ciclo diario básico: abrir la app → hacer una lección → ganar XP → mantener el streak.

- [ ] **Onboarding**: área profesional (IT en el MVP), objetivo, minutos diarios, zona horaria, preferencia de idioma para explicaciones (EN/ES).
- [ ] **Prueba de ubicación** (ver [learning-methodology.md](learning-methodology.md#2-prueba-de-ubicación)): bloque de listening + 2 respuestas habladas cortas. Resultado: B1, B1+, B2, B2+ o "no admitido".
- [ ] **Contenido como código**: esquema YAML del currículo en `content/`, validado con Pydantic, y comando `echopath content sync` que lo carga en la base de datos.
- [ ] **Mapa del camino** (estilo Duolingo): etapas → unidades → lecciones, con estados bloqueada / disponible / en curso / completada.
- [ ] **Reproductor de lecciones** con registro de ejercicios y 5 tipos:
  `listen_and_repeat`, `shadowing`, `dictation`, `listen_and_answer`, `speak_prompt` (respuesta hablada corta con transcripción).
- [ ] **Guardado de progreso** por intento de ejercicio (idempotente y reanudable a mitad de lección).
- [ ] **Gamificación v1**: XP, meta diaria, **streak** con zona horaria del usuario y **streak freeze**.
- [ ] Contenido inicial: Etapa 1 completa para el área IT (≈ 6 unidades × 5 lecciones).

**Hecho cuando:** el usuario completa una lección de shadowing en el celular, cierra la pestaña, vuelve y ve su XP, streak y la siguiente lección desbloqueada.

### Fase 2 — Free Talk: grabarse 15/30 minutos (2–3 semanas)

**Objetivo:** la función estrella: hablar mucho tiempo y recibir un reporte.

- [ ] Grabador largo con subida en trozos (multipart S3 con URLs prefirmadas) y respaldo en IndexedDB para no perder audio si se recarga la página.
- [ ] Temas sugeridos según el área y la etapa, o tema libre; guías opcionales ("talk about your last sprint").
- [ ] Pipeline asíncrono (worker arq): `transcribir → métricas de fluidez → análisis con Claude → reporte`.
- [ ] **Reporte de sesión**: transcripción con errores resaltados, lista "dijiste → mejor así", mejoras de vocabulario hacia C1, métricas (WPM, pausas > 2 s, muletillas, riqueza léxica), puntaje por rúbrica y 3 focos para la próxima sesión.
- [ ] Notificación en la app cuando el reporte está listo (SSE con respaldo de sondeo).
- [ ] Las horas habladas suman a la meta de la etapa.

**Hecho cuando:** una grabación de 30 minutos produce un reporte en menos de 3 minutos y nunca se pierde audio al recargar.

### Fase 3 — Tutor "Echo" (1–2 semanas)

**Objetivo:** resolver dudas al instante sin salir de la lección.

- [ ] Panel lateral (o hoja inferior en móvil) disponible en todo el reproductor y en los reportes.
- [ ] Contexto automático: ejercicio actual, nivel, área y errores recientes del usuario.
- [ ] Respuestas en streaming (SSE). Entrada por texto o voz (mantener presionado para hablar).
- [ ] Acciones rápidas: "Explain this", "Give me another example", "How do I say…?", "Was my answer correct?".
- [ ] Límite diario de mensajes y registro de uso de tokens por usuario.

Diseño en [ADR 0004](decisions/0004-ai-tutor.md).

### Fase 4 — Motor de personalización y más técnicas (3–4 semanas)

- [ ] **Packs por área** (IT primero; luego salud, negocios, ventas, academia): escenarios, vocabulario y temas.
- [ ] Generación de variantes de lección por área con Claude **en tiempo de contenido** (no en cada visita), revisadas y guardadas en caché por `(plantilla, área, etapa)`.
- [ ] Nuevos ejercicios: `four_three_two` (técnica 4/3/2), `roleplay_ai` (conversación con un personaje: entrevista, stand-up, cliente), `retell` (escuchar y resumir), `explain_concept` (explicar un concepto de tu área), `debate`, `rapid_fire` (respuestas rápidas), `minimal_pairs`.
- [ ] Recomendador de la próxima lección según debilidades detectadas.

### Fase 5 — Pronunciación, banco de errores y evaluaciones (3 semanas)

- [ ] Evaluación de pronunciación (Azure) en ejercicios cortos: puntaje por palabra y fonema.
- [ ] **Banco de errores**: cada error detectado en Free Talk o lecciones se guarda y vuelve en lecciones de repaso con repetición espaciada (FSRS).
- [ ] **Checkpoints de etapa**: tarea hablada evaluada con rúbrica C1 (fluidez, coherencia, rango léxico, precisión gramatical, pronunciación). Pasar el checkpoint + cumplir horas = siguiente etapa.

### Fase 6 — Hábito y retención (2 semanas)

- [ ] PWA instalable y recordatorios con Web Push (a la hora elegida, sin spam).
- [ ] Logros, reporte semanal, ligas opcionales.
- [ ] Login con Google.

### Fase 7 — Producción y endurecimiento (continuo)

- [ ] Despliegue (Vercel + Render + R2), dominios, backups de Postgres.
- [ ] Sentry, panel de costos de IA por usuario, alertas.
- [ ] Privacidad: retención de audio configurable (por defecto 30 días; las transcripciones se conservan), exportar y borrar cuenta.
- [ ] Pruebas E2E de los flujos críticos (onboarding, lección, Free Talk).

---

## 4. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Costo de IA por usuario (transcripción + LLM) | Caché del contenido generado por área, *prompt caching* en los prompts de sistema, límites diarios, faster-whisper propio en el MVP, métricas de costo por usuario desde la fase 2. |
| Grabaciones largas que fallan en móvil | Subida en trozos de 10 s, buffer en IndexedDB, reanudación de la subida, pruebas en Safari iOS. |
| Errores de transcripción tomados como errores del usuario | Usar la confianza por palabra: con confianza baja se marca "posible pronunciación", no "error de gramática". |
| Contenido generado de baja calidad | Generación en tiempo de contenido con revisión y validación de esquema, nunca directo al usuario sin pasar por el validador. |
| Alcance demasiado grande | Fases cortas con un "hecho cuando" verificable; nada de la fase N+1 entra antes de cerrar la N. |

---

## 5. Cómo seguir

1. Leer [architecture.md](architecture.md) y las reglas en `.cursor/rules/` (o [CLAUDE.md](../CLAUDE.md)).
2. Empezar la **Fase 0** en una rama `feature/fase-0-fundaciones`.
3. Cada cambio de stack nuevo necesita un ADR en `docs/decisions/` antes de instalar dependencias.
