# Plan de implementación — EchoPath

> **EchoPath**: un camino diario (estilo Duolingo/Brilliant) para pasar de **B1/B2 a C1 en speaking y listening, y desde ahí, si el usuario quiere, a C2**.
> El nombre viene de las dos ideas centrales: *echo* (escuchar e imitar: shadowing) y *path* (un mapa de etapas que se recorre todos los días).

Documentos relacionados:

- [architecture.md](architecture.md): sistemas, módulos, flujo de datos.
- [learning-methodology.md](learning-methodology.md): técnicas, etapas, horas, personalización.
- [sizing.md](sizing.md): tamaño del plan en horas del estudiante, contenido, consumo de IA y semanas de desarrollo.
- [domain-model.md](domain-model.md): entidades y tablas.
- [api.md](api.md): contratos HTTP.
- [decisions/](decisions/): ADRs (stack, monorepo, pipeline de voz, tutor IA, almacenamiento local, ruta C2).
- [pendientes-y-plan.md](pendientes-y-plan.md): inventario de bugs, huecos y mejoras (revisión del 2026-12-14) y el orden propuesto para resolverlos.

---

## 1. Visión del producto

| Principio | Qué significa en la práctica |
|---|---|
| **Hablar > estudiar gramática** | Cada lección obliga a usar la voz. No hay lecciones de solo lectura. La gramática aparece solo como corrección de lo que el usuario dijo. |
| **Rutina, no examen** | Meta diaria en minutos hablados, streak, lecciones cortas (5–10 min) y una sesión larga opcional (Free Talk de 15/30 min). Sin "vidas" que castiguen el error. |
| **Entrada B1–B2, meta C1 o C2** | Prueba de ubicación en el onboarding. A2 o menor no se admite (se le recomienda volver al llegar a B1). El camino tiene un tramo C1 (etapas 1–5, 220 h) y un tramo C2 (etapas 6–7, +150 h); el usuario elige su meta y puede cambiarla. Ver [ADR 0006](decisions/0006-ruta-c2.md). |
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

## 3. Cómo se organiza el trabajo

El plan se organiza en tres niveles:

```text
Hito (algo que un usuario real puede usar)  →  Fase (2–4 semanas)  →  Épica (área de producto)  →  Tarea (checkbox)
```

- Cada tarea de la sección 4 lleva la etiqueta de su épica, por ejemplo `[E02]`, para ver de un vistazo qué parte del producto avanza.
- El **contenido** es una pista paralela al código. Es la parte más grande del plan: ~1,266 lecciones por área para el camino completo (ver [sizing.md](sizing.md#2-contenido-por-área)).
- Si se crean issues en GitHub, se usan las mismas etiquetas (`E02`, `fase-1`, `hito-A`).

### Hitos

| Hito | Fases | Qué puede hacer el usuario | Contenido | Semanas (medio tiempo) |
|---|---|---|---|---|
| ✅ **0. Fundaciones** | 0 | Registrarse e iniciar sesión. | — | 1–2 |
| **A. Beta cerrada** | 1, 2, 3 y primer despliegue | Onboarding, lecciones diarias, streak, Free Talk con reporte, tutor y editar su perfil. | IT, Etapa 1, unidades 1–6 (~36 lecciones), a mano | 7–10 |
| **B. Ruta C1** | 4, 5, 6 | Ir de B1 a C1 de punta a punta, con checkpoints, banco de errores y recordatorios. | IT, etapas 1–5 (~804 lecciones), con generación y revisión | 8–9 |
| **C. Ruta C2** | 8 | Seguir de C1 a C2 con ejercicios avanzados. | IT, etapas 6–7 (~462 lecciones) | 2–3 |
| Producción | 7 | — | — | Continuo |

### Épicas

| ID | Épica | Módulos | Fases |
|---|---|---|---|
| E01 | Cuenta y sesión | identity | 0 ✅, 1 (cambiar contraseña), 6 (Google, verificar y cambiar email), 7 (exportar y borrar cuenta) |
| E02 | **Perfil y ajustes** | identity, onboarding, speech | 1 (editar perfil, foto y grabaciones), 6 (recordatorios) |
| E03 | Onboarding y prueba de ubicación | onboarding | 1, 8 (colocación en el tramo C2) |
| E04 | Currículo como código | curriculum | 1, 4, 8 |
| E05 | Camino y reproductor de lecciones | learning | 1 |
| E06 | Motor de ejercicios | learning | 1 (5 tipos), 4 (7 tipos), 8 (5 tipos C2) |
| E07 | Gamificación | gamification | 1, 6 |
| E08 | Voz: grabación y transcripción | speech | 1, 2 |
| E09 | Free Talk y reportes | feedback | 2, 8 |
| E10 | Tutor Echo | tutor | 3 |
| E11 | Personalización por área | curriculum, learning | 4 |
| E12 | Pronunciación, banco de errores y checkpoints | feedback, learning | 5 |
| E13 | Hábito y notificaciones | notifications | 6 |
| E14 | Ruta C2 | todos | 8 |
| E15 | Plataforma: despliegue, observabilidad y privacidad | infra | 7 |

## 4. Fases

Cada fase termina con algo usable. Las estimaciones son para una persona a medio tiempo. Las fases se numeran por orden de diseño; el orden de ejecución lo dan los hitos. La Fase 7 corre en paralelo desde el hito A, y la Fase 8 va después de la 6.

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

**Avance (2026-12-14):**

- Listos: E04 (currículo), E03 con la prueba de ubicación provisional ([ADR 0009](decisions/0009-prueba-de-ubicacion-provisional.md)), E02, el cambio de contraseña, E05/E06 (camino, reproductor y los 5 ejercicios) y E07 (XP, meta diaria, streak y freezes).
- El audio usa por ahora la voz del navegador ([ADR 0008](decisions/0008-audio-del-mvp.md)); la grabación ya se sube y se guarda en el perfil ([ADR 0010](decisions/0010-grabaciones-y-foto-de-perfil.md)), pero no se transcribe hasta E08.
- Siguen: el resto del contenido de la Etapa 1 (6 de ~36 lecciones escritas) y la Ola 0 de [pendientes-y-plan.md](pendientes-y-plan.md).

- [x] [E03] **Onboarding**: área profesional (IT en el MVP), subárea, **meta de nivel (C1 o C2)**, minutos diarios (10/20/30/45/60) con el tiempo estimado hasta la meta (fórmula de [sizing.md](sizing.md#1-tiempo-del-estudiante)), zona horaria e idioma de las explicaciones (EN/ES).
- [x] [E03] **Prueba de ubicación**, provisional hasta E08/E09: el nivel sale solo del listening y las tareas habladas se graban sin puntuar ([ADR 0009](decisions/0009-prueba-de-ubicacion-provisional.md)). Diseño completo en [learning-methodology.md](learning-methodology.md#2-prueba-de-ubicación)): bloque de listening + 2 respuestas habladas cortas. Resultado: B1, B1+, B2, B2+, C1 o "no admitido". Con C1, el usuario queda listo para el tramo C2, que se abre en la Fase 8; mientras tanto practica en la Etapa 5.
- [x] [E02] **Perfil y ajustes** (página `/profile`):
  - Cuenta: nombre visible; el email se muestra pero no se edita todavía (cambiarlo necesita verificación por correo, Fase 6).
  - Aprendizaje: área y subárea, meta de nivel (C1/C2) y meta diaria.
  - Preferencias: zona horaria e idioma de las explicaciones.
  - Resumen de solo lectura: etapa actual, horas acumuladas, XP y streak.
  - API: `PATCH /me` (identity) y `GET`/`PATCH /onboarding/profile` (onboarding).
  - Reglas que viven en el API:
    - Un cambio de zona horaria aplica desde el siguiente día local, para no romper ni regalar el streak.
    - Cambiar de área no borra horas ni etapa: las lecciones siguientes salen del nuevo pack.
- [x] [E02] **Foto de perfil y grabaciones en el perfil** (adelantado por pedido del usuario; [ADR 0010](decisions/0010-grabaciones-y-foto-de-perfil.md)):
  - Foto: el navegador recorta un cuadrado de 256 px y lo sube con URL prefirmada; se puede cambiar y quitar.
  - Grabaciones: la toma final de cada ejercicio hablado se guarda al comprobar la respuesta. En `/profile` se pueden escuchar, descargar, compartir (Web Share con el archivo) y borrar.
  - Retención `AUDIO_RETENTION_DAYS`, cuota por usuario y aislamiento por `user_id`. Sin enlaces públicos.
  - Esto adelanta solo la subida simple de E08; la subida multiparte, la transcripción y el respaldo en IndexedDB siguen en la Fase 2.
- [x] [E01] **Cambiar contraseña** (`POST /auth/change-password`): pide la contraseña actual y cierra las demás sesiones, pero mantiene la actual.
- [x] [E04] **Contenido como código**: esquema YAML del currículo en `content/`, validado con Pydantic; `echopath content sync` lo carga en la base de datos y `echopath content stats` compara lo escrito contra las metas de [sizing.md](sizing.md#2-contenido-por-área).
- [x] [E05] **Mapa del camino** (estilo Duolingo): etapas → unidades → lecciones, con estados bloqueada / disponible / en curso / completada. Las etapas del tramo C2 se muestran como "próximamente" hasta la Fase 8.
- [x] [E05, E06] **Reproductor de lecciones** con registro de ejercicios y 5 tipos:
  `listen_and_repeat`, `shadowing`, `dictation`, `listen_and_answer`, `speak_prompt` (respuesta hablada corta con transcripción).
  - Los ejercicios hablados se califican por participación hasta que llegue la transcripción (E08).
- [x] [E05] **Guardado de progreso** por intento de ejercicio (idempotente y reanudable a mitad de lección).
- [x] [E07] **Gamificación v1**: XP, meta diaria, **streak** con zona horaria del usuario y **streak freeze**. Reglas en [architecture.md §6.3](architecture.md#63-streak). Al cumplir la meta del día, el resumen de la lección felicita al usuario (solo en la lección que la cruza).
- [ ] [Contenido] Etapa 1 de IT, unidades 1–6 (≈ 36 lecciones, escritas a mano). La etapa completa necesita ~75 lecciones; el resto llega con la generación de la Fase 4.

**Hecho cuando:**

- El usuario completa una lección de shadowing en el celular, cierra la pestaña, vuelve y ve su XP, su streak y la siguiente lección desbloqueada.
- El usuario cambia su meta diaria y su zona horaria en `/profile`, y el streak sigue correcto.

### Fase 2 — Free Talk: grabarse 15/30 minutos (2–3 semanas)

**Objetivo:** la función estrella: hablar mucho tiempo y recibir un reporte.

- [ ] [E08] Grabador largo con subida en trozos (multipart S3 con URLs prefirmadas) y respaldo en IndexedDB para no perder audio si se recarga la página.
- [ ] [E09] Temas sugeridos según el área y la etapa, o tema libre; guías opcionales ("talk about your last sprint").
- [ ] [E09] Pipeline asíncrono (worker arq): `transcribir → métricas de fluidez → análisis con Claude → reporte`.
- [ ] [E09] **Reporte de sesión**: transcripción con errores resaltados, lista "dijiste → mejor así", mejoras de vocabulario hacia el siguiente nivel, métricas (WPM, pausas > 2 s, muletillas, riqueza léxica), puntaje por rúbrica y 3 focos para la próxima sesión.
- [ ] [E09] Notificación en la app cuando el reporte está listo (SSE con respaldo de sondeo).
- [ ] [E09] Las horas habladas suman a la meta de la etapa.

**Hecho cuando:** una grabación de 30 minutos produce un reporte en menos de 3 minutos y nunca se pierde audio al recargar.

### Fase 3 — Tutor "Echo" (1–2 semanas)

**Objetivo:** resolver dudas al instante sin salir de la lección.

- [ ] [E10] Panel lateral (o hoja inferior en móvil) disponible en todo el reproductor y en los reportes.
- [ ] [E10] Contexto automático: ejercicio actual, nivel, área y errores recientes del usuario.
- [ ] [E10] Respuestas en streaming (SSE). Entrada por texto o voz (mantener presionado para hablar).
- [ ] [E10] Acciones rápidas: "Explain this", "Give me another example", "How do I say…?", "Was my answer correct?".
- [ ] [E10] Límite diario de mensajes y registro de uso de tokens por usuario.

Diseño en [ADR 0004](decisions/0004-ai-tutor.md).

### Fase 4 — Motor de personalización y más técnicas (3–4 semanas)

- [ ] [E11] **Packs por área** (IT primero; luego salud, negocios, ventas, academia): escenarios, vocabulario y temas.
- [ ] [E04, E11] Generación de variantes de lección por área con Claude **en tiempo de contenido** (no en cada visita), revisadas y guardadas en caché por `(plantilla, área, etapa)`.
- [ ] [E06] Nuevos ejercicios: `four_three_two` (técnica 4/3/2), `roleplay_ai` (conversación con un personaje: entrevista, stand-up, cliente), `retell` (escuchar y resumir), `explain_concept` (explicar un concepto de tu área), `debate`, `rapid_fire` (respuestas rápidas), `minimal_pairs`.
- [ ] [E11] Recomendador de la próxima lección según debilidades detectadas.
- [ ] [Contenido] Etapas 1–5 de IT completas (~804 lecciones) con plantilla → generación → validación → revisión.

### Fase 5 — Pronunciación, banco de errores y evaluaciones (3 semanas)

- [ ] [E12] Evaluación de pronunciación (Azure) en ejercicios cortos: puntaje por palabra y fonema.
- [ ] [E12] **Banco de errores**: cada error detectado en Free Talk o lecciones se guarda y vuelve en lecciones de repaso con repetición espaciada (FSRS).
- [ ] [E12] **Checkpoints de etapa**: tarea hablada evaluada con la rúbrica (fluidez, coherencia, rango léxico, precisión gramatical, pronunciación) contra el `checkpoint_min_score` de cada etapa. Pasar el checkpoint y cumplir las horas lleva a la siguiente etapa.
- [ ] [E12] **Saltar etapa**: quien ya domina una etapa puede presentar su checkpoint sin cumplir las horas; si lo aprueba, avanza.

### Fase 6 — Hábito y retención (2 semanas)

- [ ] [E13] PWA instalable y recordatorios con Web Push (a la hora elegida, sin spam).
- [ ] [E07] Logros, reporte semanal, ligas opcionales.
- [ ] [E01] Login con Google.
- [ ] [E01, E02] Verificación de email y cambio de email. Necesita un proveedor de correo, así que antes va un ADR.
- [ ] [E02] Foto de perfil (subida a S3) y hora del recordatorio en `/profile`.

### Fase 7 — Producción y endurecimiento (continuo, desde el hito A)

- [ ] [E15] Despliegue (Vercel + Render + R2), dominios, backups de Postgres. El primer despliegue cierra el hito A.
- [ ] [E15] Sentry, panel de costos de IA por usuario (compara con [sizing.md §3](sizing.md#3-consumo-de-ia-por-estudiante)), alertas.
- [ ] [E01, E15] Privacidad: retención de audio configurable (por defecto 30 días; las transcripciones se conservan), exportar y borrar cuenta.
- [ ] [E15] Pruebas E2E de los flujos críticos (onboarding, lección, Free Talk, perfil).

### Fase 8 — Ruta C2 (2–3 semanas de código + contenido)

**Objetivo:** quien llega a C1 sigue hasta C2 sin cambiar de producto ([ADR 0006](decisions/0006-ruta-c2.md)).

- [ ] [E14] Abrir las etapas 6 (Advanced Command, C1+) y 7 (Mastery, C2) en el mapa. Con meta C1, al aprobar la Etapa 5 se celebra y se ofrece continuar; con meta C2, el camino sigue.
- [ ] [E03, E14] Colocación: un resultado C1 en la prueba de ubicación entra en la Etapa 6.
- [ ] [E06, E14] Ejercicios C2: `impromptu`, `register_shift`, `mediation`, `implicit_meaning`, `qa_defense` (ver [learning-methodology.md §6](learning-methodology.md#6-técnicas-tipos-de-ejercicio)).
- [ ] [E09, E14] Reportes y feedback calibrados para C2: matiz, registro y precisión en lugar de errores básicos.
- [ ] [Contenido] Etapas 6–7 de IT (~462 lecciones), con audio de varias voces, acentos y velocidad real.

**Hecho cuando:** un usuario en la Etapa 5 aprueba su checkpoint, elige seguir a C2 y completa una lección de `mediation` con feedback de nivel C2.

---

## 5. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Costo de IA por usuario (transcripción + LLM) | Caché del contenido generado por área, *prompt caching* en los prompts de sistema, límites diarios, faster-whisper propio en el MVP, métricas de costo por usuario desde la fase 2. |
| Grabaciones largas que fallan en móvil | Subida en trozos de 10 s, buffer en IndexedDB, reanudación de la subida, pruebas en Safari iOS. |
| Errores de transcripción tomados como errores del usuario | Usar la confianza por palabra: con confianza baja se marca "posible pronunciación", no "error de gramática". |
| Contenido generado de baja calidad | Generación en tiempo de contenido con revisión y validación de esquema, nunca directo al usuario sin pasar por el validador. |
| Alcance demasiado grande | Fases cortas con un "hecho cuando" verificable; nada de la fase N+1 entra antes de cerrar la N. Los hitos A, B y C se pueden lanzar por separado. |
| Producir el contenido (~1,266 lecciones por área) | Pista paralela con metas medidas por `echopath content stats`; generación con revisión desde la Fase 4; las plantillas se reutilizan entre áreas. |
| Listening C2 poco natural con TTS | Diálogos con varias voces, estilos y acentos; velocidad real; evaluar audio auténtico con licencia antes de la Fase 8. |
| Metas de horas mal calibradas | El checkpoint decide el avance, no solo las horas; ajustar `target_hours` con datos de la beta. |

---

## 6. Cómo seguir

1. Leer [architecture.md](architecture.md) y las reglas en `.cursor/rules/` (o [CLAUDE.md](../CLAUDE.md)).
2. Siguiente: las olas de [pendientes-y-plan.md](pendientes-y-plan.md#3-plan-de-implementación): estabilizar (Ola 0), dejar todo listo para usuarios reales (Ola 1) y luego la **Fase 2**. El contenido de la Etapa 1 avanza en paralelo.
3. Cada cambio de stack nuevo necesita un ADR en `docs/decisions/` antes de instalar dependencias.
