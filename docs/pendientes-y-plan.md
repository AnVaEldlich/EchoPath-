# Pendientes y plan de mejora — EchoPath

> Revisión completa del repositorio hecha el 2026-12-14 sobre `main` (`2088db5`).
> Complementa [implementation-plan.md](implementation-plan.md): aquel dice **qué** construir por fases; este documento lista **lo que falta, lo que está roto y lo que conviene endurecer**, y propone el orden para hacerlo.

## 1. Estado actual en una página

**Lo que funciona hoy** (verificado al leer el código y correr las pruebas):

- Cuentas: registro, login, refresh rotativo con detección de reuso, logout, cambio de contraseña, foto de perfil.
- Onboarding, perfil editable, prueba de ubicación provisional (solo listening, [ADR 0009](decisions/0009-prueba-de-ubicacion-provisional.md)).
- Camino (mapa), reproductor con 5 tipos de ejercicio, progreso reanudable, XP, meta diaria, streak con freezes.
- Grabaciones guardadas en el perfil con retención, cuota y purga por el worker.
- Configuración de despliegue (Render + Vercel + R2) escrita, pero el despliegue aún no está en marcha.

**Salud técnica:**

| Chequeo | Resultado |
|---|---|
| `ruff check`, `mypy --strict` (API) | Sin errores |
| `pytest` (API) | 154 pruebas en verde (65 s) |
| `vitest`, `eslint`, `tsc` (web) | 43 pruebas en verde, sin errores |
| Contenido (`echopath content stats`) | **150 de 1,266 lecciones (12 %)**; Etapa 1: 6/102; **Etapa 2: 144/144**; etapas 3–7: 0 |

**Lo que más falta, en orden de impacto:**

1. **Contenido**: sin lecciones no hay producto. Con la ubicación, alguien que sale B2 cae en la Etapa 3, que está vacía.
2. **Voz real** (STT, TTS, análisis con Claude): hoy los ejercicios hablados se califican solo por "haber hablado X segundos", según lo que diga el navegador.
3. **Lo mínimo para abrir una beta con personas reales**: recuperar contraseña, borrar cuenta, política de privacidad, monitoreo de errores, pruebas E2E y el despliegue en sí.
4. **Varios bugs y huecos de seguridad pequeños**, listados abajo con su archivo.

Además, las secciones J y K proponen funciones nuevas que no estaban en el plan original (practicar con material propio, comparar la voz en el tiempo, analítica, cobro, entre otras).

---

## 2. Inventario de pendientes

✅ resuelto · 🔶 resuelto en el código, falta verificarlo en staging.

**Prioridad:** **P0** bloquea la beta o rompe datos · **P1** importante antes de crecer · **P2** mejora.
**Esfuerzo:** **S** ≤ 1 día · **M** 2–4 días · **L** 1–2 semanas · **XL** > 2 semanas.

### A. Bugs y errores de lógica

| ID | Prioridad | Esfuerzo | Problema | Dónde | Arreglo propuesto |
|---|---|---|---|---|---|
| A1 ✅ | P1 | S | Al repetir una lección, el resumen muestra el tiempo hablado/escuchado de **todas** las pasadas, no el de la actual. `lesson_seconds` no filtra por `run`. | `apps/api/src/echopath/modules/learning/repository.py` (`lesson_seconds`), `learning/service.py` (`_result`) | Filtrar por `ExerciseAttempt.run == progress.times_completed`. Prueba de integración con dos pasadas. |
| A2 ✅ | P1 | M | Las horas y el streak se pueden inflar: cada intento nuevo (otro `client_attempt_id`) del mismo ejercicio suma segundos a `stage_progress` y a `daily_activity`. Como los segundos hablados los reporta el cliente, repetir "Check" basta para llegar a los 5 min que activan el día. | `learning/service.py` (`record_attempt`, `_add_time`) | Tope de segundos por ejercicio **y por pasada** (no solo por intento), o contar solo el mejor intento. Al llegar la transcripción (E08), medir el tiempo en el servidor. |
| A3 ✅ | P1 | S | Dos intentos simultáneos en una etapa sin fila en `stage_progress` hacen que ambos la inserten; el `IntegrityError` se interpreta como "intento duplicado", no encuentra el intento y relanza → **500**. Además `+=` sin bloqueo pierde actualizaciones. | `learning/service.py` (`_add_time`, bloque `except IntegrityError`) | `INSERT … ON CONFLICT DO NOTHING` + `SELECT … FOR UPDATE` (igual que `gamification/repository.py: lock_day`), o un `UPDATE … SET x = x + :n`. |
| A4 ✅ | P2 | S | Mismo patrón al crear `lesson_progress` en el primer intento de una lección (`_advance`). | `learning/service.py` | Mismo arreglo que A3. |
| A5 ✅ | P2 | S | Respuestas simultáneas de la prueba de ubicación: `test.answers` (JSONB) se lee, se copia y se reescribe → se puede perder una respuesta. | `onboarding/placement.py` (`answer`) | `SELECT … FOR UPDATE` de la prueba antes de escribir, o `jsonb_set` atómico. |
| A6 ✅ | P2 | S | Registro con el mismo email en paralelo: se consulta y luego se inserta, así que el segundo da **500** (`IntegrityError`) en vez de 409 `email_taken`. | `identity/service.py` (`register`) | Capturar `IntegrityError` y devolver 409. |
| A7 ✅ | P1 | S | Una excepción no controlada devuelve el 500 de texto plano de Starlette, no el formato `{ "error": {...} }`; el cliente lo muestra como "unexpected_error" sin `request_id`. | `core/errors.py` | Manejador genérico de `Exception` que registre el error (con `request_id`) y responda `internal_error`. |
| A8 | P1 | M | Si un suscriptor del bus de eventos falla (BD caída un instante, deploy en mitad de la petición), el XP, la meta y el streak de esa lección **se pierden para siempre**: el error solo se registra. | `core/events.py`, `gamification/handlers.py` | Patrón *outbox*: guardar el evento en la misma transacción y procesarlo con un job de `arq` con reintentos (los handlers ya son idempotentes por `xp_ledger`). Ver C2. |
| A9 ✅ | P1 | S | Quien **salta** la prueba de ubicación no puede hacerla después (`already_placed`), y el resultado "provisional" no se puede repetir aunque el ADR 0009 lo promete. | `onboarding/placement.py` (`start`, `skip`) | Permitir `start` a usuarios activos con resultado `skipped` o provisional; al terminar, mover `start_stage` solo hacia arriba (nunca borrar progreso). |
| A10 ✅ | P2 | S | `purge_recordings` registra `extra={"count": …}`, pero el formateador JSON solo lee `extra["fields"]`: el conteo no aparece en los logs. | `speech/service.py` (`purge_expired`) | Usar `extra={"fields": {"count": …}}`. |
| A11 ✅ | P2 | S | `GET /me/avatar` declara 307 en el OpenAPI pero responde 302. | `identity/router.py` | Alinear `status_code`. |
| A12 ✅ | P2 | S | Sin almacenamiento configurado, el job horario `purge_recordings` falla cada hora (`get_storage` lanza `AppError`). | `worker.py` | Saltar el job con un aviso en el log si no hay almacenamiento. |
| A13 ✅ | P2 | S | El puntero de reanudación (`current_exercise_index`) puede retroceder si llega un intento de un ejercicio anterior. | `learning/service.py` (`_advance`) | `max(actual, position)` mientras la pasada no termine. |

### B. Seguridad y privacidad

| ID | Prioridad | Esfuerzo | Problema | Arreglo propuesto |
|---|---|---|---|---|
| B1 🔶 | **P0** | S | El límite de intentos de login usa `email + IP`, pero en producción la IP que ve el API es la del proxy (Vercel reescribe `/api/v1` hacia Render, y `fastapi run` no confía en `X-Forwarded-For` de otros hosts). En la práctica el límite queda **por email**: cualquiera puede bloquear la cuenta de otra persona con 10 intentos fallidos. **Verificar en staging.** | Leer la IP real de `X-Forwarded-For` solo desde proxies de confianza (`--forwarded-allow-ips` / middleware); agregar un límite por IP aparte del límite por email, y que el de email sea más alto. |
| B2 | **P0** | L | No hay "olvidé mi contraseña" (ni siquiera está en el plan). Quien la olvida pierde la cuenta. | ADR de proveedor de correo (lo pide también la Fase 6) → `POST /auth/password-reset` + `POST /auth/password-reset/confirm` con token de un solo uso, 30 min, con hash en BD; cierra todas las sesiones. |
| B3 ✅ | **P0** | M | No se puede **borrar ni exportar la cuenta**. `SpeechService.delete_all_for_user` existe pero ningún endpoint lo usa; la foto tampoco se borraría. La voz es dato personal (Ley 1581 en Colombia, GDPR si hay usuarios en la UE). | `DELETE /me` (pide contraseña): borra grabaciones y foto en S3, anonimiza o borra filas, revoca tokens; `GET /me/export` con JSON de perfil, progreso y lista de grabaciones. Era Fase 7: se adelanta a la beta. |
| B4 | **P0** | M | No hay política de privacidad, términos ni consentimiento explícito para grabar y guardar la voz. | Páginas `/privacy` y `/terms`, casilla en el registro, aviso antes de la primera grabación, versión del consentimiento guardada en `users`. |
| B5 ✅ | P1 | M | Dos pestañas que renuevan la sesión al mismo tiempo: la segunda presenta un refresh ya rotado, el API lo trata como robo y **cierra toda la familia** → el usuario queda deslogueado sin motivo. El cliente solo deduplica dentro de una pestaña. | Ventana de gracia de ~30 s para el token recién rotado (devolver el mismo par nuevo), o coordinar entre pestañas con Web Locks / `BroadcastChannel` en `packages/api-client`. |
| B6 ✅ | P1 | S | Sin límites de uso en registro, intentos, subidas ni prueba de ubicación (la regla de seguridad los pide en login, tutor y Free Talk; hoy solo existe en login y contraseña). | Generalizar `core/rate_limit.py` a un limitador de ventana deslizante por usuario/IP y aplicarlo por endpoint. |
| B7 ✅ | P1 | S | La web no envía cabeceras de seguridad: CSP, HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy: microphone=(self)`, `frame-ancestors`. | `headers()` en `apps/web/next.config.ts`; CSP que permita el origen de R2 para audio e imágenes. |
| B8 ✅ | P2 | S | `/api/v1/docs` y el OpenAPI quedan públicos en producción. | Desactivar `docs_url` cuando `APP_ENV=production` (el cliente se genera en CI, no lo necesita). |
| B9 🔶 | P2 | S | Los refresh tokens vencidos o revocados nunca se borran; las fotos subidas y no confirmadas quedan huérfanas en S3. | Job diario en el worker para ambos. Regla de ciclo de vida en el bucket para `users/*/avatar/*` sin confirmar. |
| B10 | P2 | S | El access token sigue sirviendo hasta 15 min tras cambiar la contraseña o cerrar sesión (JWT sin estado). | Aceptable; documentarlo o agregar `token_version` en `users` y en el JWT. |
| B11 ✅ | P2 | S | `x-request-id` del cliente se acepta tal cual en los logs (longitud y caracteres libres). | Validar formato y longitud; si no cumple, generar uno. |
| B12 | P1 | S | Sin escaneo de dependencias. | Dependabot (pip + npm + Actions) y `pip-audit` / `pnpm audit` en CI. |

### C. Robustez, datos y rendimiento

| ID | Prioridad | Esfuerzo | Problema | Arreglo propuesto |
|---|---|---|---|---|
| C1 | P1 | M | `CurriculumService.path()` carga **todas** las lecciones y unidades de todas las áreas en cada petición, y `LearningService._state()` se calcula 1–3 veces por petición (`complete_lesson` lo hace dos veces). Con 720 lecciones por área y varias áreas, cada clic recorre miles de filas. | Caché en memoria del árbol del currículo, invalidada por un `content_version` global que escribe `content sync`; o una sola consulta con `JOIN` filtrada por área. Pasar el `_PathState` ya calculado en vez de recalcularlo. |
| C2 | P1 | M | Bus de eventos en proceso, sin persistencia ni reintentos (ver A8). En la Fase 2 los eventos `RecordingTranscribed` / `FeedbackReady` vendrán del worker, que es otro proceso: el bus actual no los entrega. | Tabla `outbox` + job de `arq`; el bus en proceso queda solo para efectos no críticos. Decidirlo con un ADR antes de la Fase 2. |
| C3 ✅ | P1 | S | `content sync` no se ejecuta en el despliegue: el código puede llegar con un tipo de ejercicio nuevo y la BD con el contenido viejo, o al revés. | Agregarlo al `preDeployCommand` de `render.yaml` después de `alembic upgrade head` (es idempotente). |
| C4 | P2 | S | El health check responde 200 aunque la BD o Redis estén caídos (`status: degraded`), así que Render nunca reinicia el servicio. | Separar `/health/live` (proceso vivo) y `/health/ready` (BD + Redis, 503 si fallan). |
| C5 ✅ | P2 | S | El worker no cierra el engine al apagarse; `purge_expired` carga todas las filas vencidas de una vez. | `on_shutdown`; borrar por lotes de 500. |
| C6 | P2 | S | Pool de conexiones con valores por defecto; Postgres `basic-256mb` admite pocas conexiones y API + worker comparten. | `pool_size` / `max_overflow` por configuración. |
| C7 | P2 | S | La cuota de audio cuenta subidas aún no confirmadas y no bloquea (dos subidas en paralelo pueden pasarse del tope). | Aceptable en beta; contar solo `uploaded` + subidas de la última hora, con bloqueo por usuario. |

### D. Funcionalidad del producto que falta

Agrupada por la fase del [plan](implementation-plan.md). Las fases 2–8 ya están descritas allí; aquí se listan las piezas concretas que faltan en el código y algunas que el plan no menciona.

**Cierre de la Fase 1**

| ID | Prioridad | Esfuerzo | Pendiente |
|---|---|---|---|
| D1 | P0 | XL | Contenido de la Etapa 1: 30 lecciones más para llegar a las 36 del hito A (ver sección E). |
| D2 | P1 | S | Verificar el "hecho cuando" de la Fase 1 en un celular real (shadowing, cerrar pestaña, volver) y marcarlo en el plan. |
| D3 | P1 | S | La preferencia `explanation_language` (EN/ES) se guarda pero **nada la usa**: todo el feedback sale en inglés. Usarla al menos en los mensajes de los evaluadores; del todo, con el feedback de Claude (Fase 2). |
| D4 | P2 | S | Las celebraciones (meta diaria, streak múltiplo de 7, etapa nueva) que pide `design-ux.mdc`: hoy solo existe la de la meta diaria y sin Lottie. |

**Fase 2 — Voz real y Free Talk** (la más grande en código)

| ID | Prioridad | Esfuerzo | Pendiente |
|---|---|---|---|
| D5 | P0 | S | ADR de TTS: la carpeta sin versionar `voice-compare/` compara Azure con **ElevenLabs**, que no está en el stack. Decidir proveedor y voces, y versionar o borrar esa carpeta. |
| D6 | P0 | L | `integrations/tts/` (puerto + adaptador + fake) y el comando `echopath content tts`: genera los MP3, los sube a S3, guarda `media.audio_url` y las marcas de tiempo por palabra. Con eso el dictado deja de mandar su texto al cliente ([ADR 0008](decisions/0008-audio-del-mvp.md)). |
| D7 | P0 | L | `integrations/stt/` (puerto, adaptadores Deepgram y faster-whisper, fake), tabla `transcripts`, job de transcripción y columna `exercise_attempts.recording_id` para unir intento y audio. |
| D8 | P0 | L | Evaluadores hablados con transcripción: `listen_and_repeat` y `shadowing` por similitud palabra a palabra (reusar el diff del dictado), `speak_prompt` y `listen_and_answer` hablado con Claude. Se va `pending_transcription`. |
| D9 | P0 | M | `integrations/llm/` con el SDK `anthropic`: puerto `LanguageModel`, adaptador Claude, salida estructurada con Pydantic, manejo de `stop_reason`, registro de tokens por llamada, prompts versionados en `modules/<m>/prompts/` ([ai-integrations.mdc](../.cursor/rules/ai-integrations.mdc)). |
| D10 | P0 | L | Grabador largo: subida multiparte con URLs prefirmadas por parte, respaldo en IndexedDB y reanudación. |
| D11 | P0 | L | Módulo `feedback`: métricas de fluidez (WPM, pausas, muletillas, MTLD), análisis con Claude, tabla `session_reports`, pantalla `/reports/[id]`. |
| D12 | P1 | M | Módulo `notifications`: SSE `GET /events` con respaldo de sondeo; aviso de "reporte listo". |
| D13 | P1 | M | Puntuar las tareas habladas de la prueba de ubicación con la rúbrica y combinar con el listening; quitar `provisional` ([ADR 0009](decisions/0009-prueba-de-ubicacion-provisional.md)). |
| D14 | P1 | S | Minutos reales del Free Talk en la meta diaria y en las horas de la etapa. |

**Fases 3–8** (sin cambios respecto al plan; se resumen para el inventario)

- **Fase 3:** tutor Echo (módulo `tutor`, SSE, límites, uso de tokens).
- **Fase 4:** 7 tipos de ejercicio nuevos, packs por área, generación de lecciones con revisión, recomendador.
- **Fase 5:** pronunciación (Azure), banco de errores con FSRS, **checkpoints y avance entre etapas**. Las horas de la etapa ya se exigen desde el [ADR 0013](decisions/0013-horas-y-habla-obligatorias.md), en la parte que el contenido publicado puede dar ([ADR 0014](decisions/0014-horas-segun-contenido.md), [plan](plan-horas-alcanzables.md)); falta el checkpoint y activar el 40 % de Free Talk cuando exista.
- **Fase 6:** PWA, Web Push y hora del recordatorio (la columna `reminder_time` del modelo de dominio **no existe** todavía), logros, login con Google, verificación y cambio de email. El ítem "foto de perfil" de esta fase ya está hecho.
- **Fase 7:** ver secciones B, G y H.
- **Fase 8:** ruta C2.

### E. Contenido

| ID | Prioridad | Esfuerzo | Pendiente |
|---|---|---|---|
| E1 | P0 | XL | Etapa 1 de IT: unidades 2–6 (≈30 lecciones) para el hito A. Hoy hay una sola unidad (stand-up). Escenarios del pack sin lecciones: code review, incidente, entrevista técnica, demo, retrospectiva. |
| E2 | P0 | M | Mientras falte contenido, la ubicación lleva a etapas vacías y el camino "presta" lecciones de etapas anteriores. Para la beta: limitar la etapa de inicio a la última etapa con lecciones, o mostrar un aviso claro. |
| E3 | P1 | M | Guía de estilo de contenido y plantilla de lección (tipos por posición, duración, vocabulario del pack), para que escribir y luego generar (Fase 4) sea repetible. |
| E4 | P1 | S | Revisar el banco de la prueba de ubicación: la metodología pide 8 ítems de listening y hoy hay 9; con 1–2 ítems por banda un solo error cambia el nivel. |
| E5 | P1 | S | Validaciones extra en `content validate`: textos de audio demasiado largos para el tipo, lecciones sin ejercicio hablado (regla de producto), `estimated_minutes` coherente con los ejercicios. |

### F. Frontend, UX y accesibilidad

| ID | Prioridad | Esfuerzo | Pendiente |
|---|---|---|---|
| F1 ✅ | P1 | S | No existen `error.tsx`, `global-error.tsx` ni `not-found.tsx`: un error de renderizado o una URL mala muestran la pantalla por defecto de Next. |
| F2 ✅ | P1 | S | La landing promete role-plays, Free Talk de 15–30 min, transcripciones y tutor, que todavía no existen. Ajustar el texto para la beta. |
| F3 | P1 | M | Probar grabación y reproducción en Safari iOS y Firefox: `MediaRecorder` sin `mimeType` elegido, `AudioContext` sin `resume()`, y `speechSynthesis` con eventos `boundary` limitados en algunos navegadores (resaltado del shadowing). |
| F4 | P2 | S | El `matcher` de `proxy.ts` protege `/practice`, `/reports` y `/progress`, que aún no existen. Crear la página `/progress` (horas por etapa, mapa de días practicados, mejores puntajes) o quitarla hasta su fase. |
| F5 | P2 | S | PWA: `manifest`, íconos, imagen OG, `robots.txt` (no hay carpeta `public/`). |
| F6 | P2 | S | Confirmación al salir de una lección mientras se graba. |
| F7 | P2 | M | Auditoría de accesibilidad automatizada (axe en Playwright) y revisión de contraste AA de los tokens. |
| F8 | P2 | S | Decidir y documentar las librerías del stack que no se instalaron: Zustand (el reproductor usa `useReducer`), wavesurfer.js y Lottie. Actualizar el ADR 0001 o instalarlas cuando hagan falta. |
| F9 | P2 | S | Modo oscuro: `next-themes` ya está instalado; falta la variante oscura de los tokens de `globals.css` y un selector en `/profile`. |
| F10 | P2 | S | Si llegan las ligas (Fase 6), que se puedan desactivar desde el perfil, para no presionar a quien aprende a su ritmo. |

### G. Infraestructura, despliegue y observabilidad

| ID | Prioridad | Esfuerzo | Pendiente |
|---|---|---|---|
| G1 | **P0** | M | Hacer el primer despliegue real (staging): Render + Vercel + R2 según [deployment.md](deployment.md), con dominio, CORS de R2 y prueba completa. Sin esto no se detectan problemas como B1. |
| G2 | **P0** | S | Backups de Postgres activados y **una restauración probada**. |
| G3 | P1 | M | Sentry en API, worker y web (`SENTRY_DSN` ya está en las variables, pero no hay integración en el código). |
| G4 | P1 | S | Un entorno de staging separado de producción (otra base y otro bucket) para probar migraciones. |
| G5 | P1 | S | Fijar versiones: `chrislusf/seaweedfs:latest` en docker-compose; imagen de Python por digest. |
| G6 | P2 | M | Métricas básicas: latencia por endpoint, cola de `arq`, jobs fallidos; alerta si el worker no corre. |
| G7 | P2 | S | `.claude/launch.json` no incluye el worker; agregarlo para pruebas locales de jobs. |

### H. Calidad: pruebas y CI

| ID | Prioridad | Esfuerzo | Pendiente |
|---|---|---|---|
| H1 | **P0** | L | Playwright E2E de los flujos críticos (registro → onboarding → ubicación → lección completa → perfil), como pide `testing.mdc`. No existe `apps/web/e2e/`. Correr en CI contra API + Postgres de servicio. |
| H2 | P1 | S | Pruebas que reproduzcan A1, A2 y A3 antes de arreglarlos (concurrencia con `asyncio.gather`). |
| H3 | P1 | S | Build de la imagen Docker del API en CI (hoy solo se construye al desplegar). |
| H4 | P2 | S | Cobertura (pytest-cov, vitest coverage) publicada en el PR, sin umbral bloqueante al inicio. |
| H5 | P2 | S | Prueba de que cada migración baja (`alembic downgrade -1`) en CI. |
| H6 | P2 | S | Vitest: crear jsdom una vez por worker (el propio reporte lo sugiere; 30 % del tiempo es entorno). |

### I. Documentación y proceso

| ID | Prioridad | Esfuerzo | Pendiente |
|---|---|---|---|
| I1 ✅ | P1 | S | `README.md` dice que siguen "el reproductor de lecciones y el streak": ya están hechos. |
| I2 ✅ | P1 | S | `implementation-plan.md`: la prueba de ubicación sigue sin marcar (está hecha, provisional); "Cómo seguir" todavía apunta a la rama de la Fase 1. |
| I3 ✅ | P1 | S | `api.md` lista `GET /onboarding/placement/{id}`, pero el API expone `GET /onboarding/placement` y además `…/complete` y `…/skip`, que no aparecen. |
| I4 ✅ | P2 | S | `architecture.md` muestra `integrations/llm`, `stt`, `tts` y `pronunciation` como si existieran; marcarlos como "llega en la Fase N". |
| I5 | P2 | S | Crear issues en GitHub con las etiquetas del plan (`E02`, `fase-1`, `hito-A`) a partir de este inventario. |

### J. Funciones nuevas de aprendizaje (ideas fuera del plan original)

Propuestas el 2026-12-14. Ninguna está en [implementation-plan.md](implementation-plan.md); al aprobar cada una, se suma a su fase allí y, si trae un tipo de ejercicio nuevo, a la lista de [learning-methodology.md §6](learning-methodology.md#6-técnicas-tipos-de-ejercicio) (regla de `exercises.mdc`).

| ID | Prioridad | Esfuerzo | Idea | Por qué | Depende de | Ola |
|---|---|---|---|---|---|---|
| J1 | P1 | L | **Practica con tu propio material.** El usuario pega el texto de su próxima reunión, demo o entrevista, y la app arma un shadowing y preguntas habladas con ese texto. | Es lo que más diferencia el producto para profesionales: se practica lo que se va a decir mañana. Reusa `shadowing` y `speak_prompt`. | D6 (TTS), D9 (Claude). **ADR:** hoy el plan solo genera contenido "en tiempo de contenido, nunca en cada visita"; esto genera por usuario, así que cada lección debe pasar el mismo validador de esquema, con límite diario y costo registrado. | 3.5 |
| J2 | P1 | M | **Tu voz antes y después.** Cada mes se graba la misma consigna y se comparan, lado a lado, palabras por minuto, muletillas, riqueza de vocabulario y el audio de hace 3 meses. | En speaking el progreso casi no se nota sin compararlo; motiva más que el XP. | D11 (métricas de fluidez). La retención de esas grabaciones debe ser aparte de `AUDIO_RETENTION_DAYS` y con consentimiento explícito (B4). | 3.5 |
| J3 | P1 | L | **Errores típicos del hispanohablante.** Diagnóstico de pronunciación: /ɪ/ vs /iː/, consonantes finales, la "e" de más en "estack", th, v/b; luego práctica dirigida a lo que falle. | El público es hispanohablante y sus errores son predecibles; es más útil que un puntaje general. | Fase 5 (pronunciación con Azure) y `minimal_pairs` (Fase 4). | 4+ (Fase 5) |
| J4 | P1 | M | **Vocabulario personal desde el listening.** En la transcripción se toca una palabra que no se entendió, se guarda con su audio y vuelve en repasos espaciados. | Complementa el banco de errores (lo que el usuario dijo mal) con lo que no entendió. | Marcas de tiempo por palabra (D6) y el repaso FSRS del banco de errores (Fase 5); vive en el módulo `feedback`. | 4+ (Fase 5) |
| J5 | P2 | M | **Acentos y velocidad desde el inicio.** Inglés de India, Reino Unido o Australia y velocidades de 0.8x a 1.2x antes del tramo C2. | En IT los equipos son internacionales; hoy los acentos solo aparecen en las etapas C2. | D5/D6 (voces del proveedor de TTS) y contenido (E3). La velocidad ya existe en `AudioSpec`. | 3.5 |
| J6 | P2 | L | **Simulacros completos.** Una entrevista técnica o un stand-up de 10 minutos con varios personajes, con reporte final y nota por rúbrica. | Le da a la práctica una meta concreta ("aprobé mi simulacro"). | `roleplay_ai` (Fase 4) y el reporte de D11. | 4+ (Fase 4) |
| J7 | P2 | M | **Modo manos libres.** Lecciones de solo audio (escuchar y responder hablando) para el transporte o el gimnasio. | Facilita el hábito diario, la métrica clave del producto. | D8 (evaluación con transcripción) y un modo de solo audio en el reproductor; probar la reproducción con la pantalla bloqueada en iOS. | 4+ (Fase 6) |
| J8 | P2 | M | **Calentamiento antes de la reunión.** Con el calendario conectado, si hay un stand-up a las 9:00, la app propone 5 minutos de práctica a las 8:50. | Lleva la práctica al momento en que se necesita. | **ADR:** OAuth con Google/Microsoft (permiso de solo lectura de horarios, sin guardar títulos ni asistentes) y Web Push (Fase 6). | 4+ (Fase 6) |

### K. Producto y negocio

| ID | Prioridad | Esfuerzo | Idea | Por qué | Depende de | Ola |
|---|---|---|---|---|---|---|
| K1 | **P0** | M | **Analítica de producto:** embudo registro → onboarding → primera lección, retención al día 1, 7 y 30, uso por tipo de ejercicio. | Sin esto la beta no deja aprendizajes medibles ni sirve para calibrar `target_hours`. Hoy solo hay monitoreo técnico (Sentry). | **ADR** (herramienta externa o tabla propia de eventos; sin datos personales ni audio en los eventos, y aceptado en el consentimiento B4). | 1 |
| K2 | **P0** | S | **"Reportar un problema" en cada ejercicio** (audio malo, respuesta correcta marcada como incorrecta, texto raro), con el ID y la versión del contenido. | Es la forma más barata de controlar la calidad del contenido, sobre todo cuando llegue el generado. | — | 1 |
| K3 | P1 | XL | **Monetización:** plan gratis y de pago, periodo de prueba, pagos y límites de uso de IA por plan. | Define los límites del tutor y del Free Talk y el costo por usuario de [sizing.md §3](sizing.md#3-consumo-de-ia-por-estudiante). | **ADR** de modelo de negocio y proveedor de pagos antes de la beta pública; el cobro en sí, después de la beta cerrada. | ADR en 3, código en 3.5 |
| K4 | P1 | L | **Herramienta interna de contenido:** vista previa de una lección antes de publicarla y cola para aprobar las lecciones que genere Claude. | La Fase 4 genera ~500 lecciones con revisión humana; revisar YAML a mano no escala. | Rol de administrador en `identity` (hoy no existen roles). | 4+ (Fase 4) |
| K5 | P2 | XL | **Versión para empresas:** una empresa paga el inglés de su equipo y ve el avance agregado (sin grabaciones ni transcripciones individuales). | Fuente de ingresos natural para un producto enfocado en IT. | K3, organizaciones y roles en `identity`, ADR de privacidad. | Después del hito B |
| K6 | P2 | M | **Compartir una grabación con un mentor** para que deje comentarios. | Más simple y seguro que una comunidad abierta, que necesitaría moderación. | **ADR:** el [ADR 0010](decisions/0010-grabaciones-y-foto-de-perfil.md) prohíbe los enlaces públicos; haría falta un enlace con vencimiento, revocable y con registro de accesos. | 4+ |

---

## 3. Plan de implementación

El orden sigue los hitos del plan (A beta → B ruta C1 → C ruta C2) y adelanta lo que bloquea abrir la beta a personas reales. El **contenido** corre en paralelo durante todas las olas.

```text
Ola 0  Estabilizar          ~1 semana     bugs, seguridad rápida, docs al día
Ola 1  Listo para usuarios  ~2–3 semanas  privacidad, recuperar cuenta, staging, E2E, Sentry
Ola 2  Voz real (Fase 2)    ~4–5 semanas  TTS, STT, Claude, Free Talk y reportes
Ola 3  Tutor + beta         ~2 semanas    Fase 3 y apertura del hito A
Ola 3.5 Diferenciales       ~3–4 semanas  tu propio material, tu voz antes y después, acentos, cobro
Ola 4+ Hito B y C           fases 4, 5, 6 y 8 del plan, con las ideas J y K que les tocan
Contenido (paralelo)        Etapa 1 completa para el hito A; etapas 1–5 para el hito B
```

### Ola 0 — Estabilizar (≈1 semana)

**Objetivo:** que lo que ya existe sea correcto y que la documentación diga la verdad.

1. Rama `fix/estabilizacion`. Primero las pruebas que fallan (H2), luego los arreglos:
   - A1 (tiempo por pasada), A3 + A4 (inserciones concurrentes), A6 (registro duplicado), A7 (manejador genérico de 500), A10–A13.
   - A2 (inflado de horas): tope por ejercicio y pasada.
2. Rama `fix/seguridad-rapida`: B1 (IP real y límite por IP), B7 (cabeceras), B8 (docs en producción), B11 (`x-request-id`).
3. C3: `content sync` en el `preDeployCommand`.
4. Rama `docs/al-dia`: I1–I4 y decidir qué hacer con `voice-compare/` (ver D5).

**Avance (2026-12-14, rama `fix/estabilizacion`):** hechos A1–A7, A10–A13, B7, B8, B11, C3 e I1–I4, con 24 pruebas nuevas (178 en el API). B1 queda en el código con `TRUSTED_PROXY_HOPS`; falta comprobar el valor en staging (ver [deployment.md](deployment.md)). De C5 se hizo el cierre del engine; falta purgar por lotes. A8 y A9 pasan a la Ola 1, como estaba previsto. Sigue pendiente decidir qué hacer con `voice-compare/` (D5).

**Hecho cuando:** CI en verde con las pruebas nuevas; un intento duplicado en paralelo nunca da 500; el resumen de una repetición muestra solo esa pasada; la documentación coincide con el código.

### Ola 1 — Listo para usuarios reales (≈2–3 semanas)

**Objetivo:** poder abrir el producto a un grupo pequeño sin riesgos legales ni operativos.

1. **ADR de correo** (proveedor transaccional) → B2 recuperar contraseña. Deja lista la base para verificar email (Fase 6).
2. B3 borrar y exportar cuenta; B4 privacidad, términos y consentimiento de voz.
3. A8 + C2: **ADR de outbox** y su implementación con `arq` (lo necesita la Fase 2).
4. A9: repetir o hacer la ubicación después de saltarla. E2: no ubicar en etapas vacías.
5. B5 refresh entre pestañas; B6 límites de uso; B9 limpieza de tokens y fotos huérfanas.
6. F1 páginas de error; F2 texto de la landing; F3 pruebas en Safari iOS y Firefox.
7. G1 + G2 + G4: staging en Render/Vercel/R2 con backups y restauración probada. G3 Sentry. B12 Dependabot y auditoría.
8. H1 Playwright con el flujo completo; H3 build de Docker en CI.
9. K1 analítica de producto (con su ADR) y K2 botón de reportar un ejercicio, para que la beta deje datos.

**Hecho cuando:** en staging, una persona nueva se registra desde el celular, acepta el consentimiento, hace la ubicación, completa una lección, recupera su contraseña por correo y borra su cuenta (sus audios desaparecen del bucket). Sentry recibe un error de prueba. E2E en verde en CI.

**Avance (2026-12-15, rama `feature/ola-1-cuenta`):** hechos B3 (borrar y exportar la cuenta), A9 (repetir la ubicación), B5 (Web Lock entre pestañas), B6 (límites por hora), C5 (purga por lotes), F1 (páginas de error) y F2 (texto de la landing). De B9 se hizo el borrado diario de sesiones vencidas y de archivos de cuentas borradas; faltan las fotos subidas y no confirmadas de cuentas que siguen activas (regla de ciclo de vida del bucket). E2 ya tiene el aviso de lecciones "prestadas" en el camino; falta decidir si además se limita la etapa de inicio. Lo que sigue en esta ola necesita decisiones o cuentas externas: ADR de correo (B2), textos legales (B4), ADR de outbox (A8), staging (G1–G4), Sentry (G3) y E2E (H1).

### Ola 2 — Voz real: Fase 2 (≈4–5 semanas)

**Objetivo:** que hablar tenga feedback de verdad, y la función estrella (Free Talk).

1. ADR de TTS (D5) → D6 `integrations/tts` + `echopath content tts`; el dictado deja de enviar su texto.
2. D9 `integrations/llm` (Claude con salida estructurada y registro de tokens).
3. D7 `integrations/stt` + `transcripts` + `recording_id` en los intentos.
4. D8 evaluadores con transcripción y D3 feedback en el idioma elegido.
5. D13 parte hablada de la ubicación.
6. D10 grabador largo multiparte con IndexedDB; D11 módulo `feedback` y reporte; D12 SSE; D14 minutos del Free Talk.
7. C1 caché del currículo (antes de que crezca el contenido).

**Hecho cuando:** el del plan: una grabación de 30 minutos produce un reporte en menos de 3 minutos y nunca se pierde audio al recargar. Además, un `listen_and_repeat` dicho mal recibe una corrección concreta y no solo "keep that rhythm".

### Ola 3 — Tutor y apertura de la beta (≈2 semanas)

1. Fase 3 completa (tutor Echo) según [ADR 0004](decisions/0004-ai-tutor.md), con límite diario y costo por usuario.
2. G6 métricas y alertas; panel de costo de IA por usuario comparado con [sizing.md §3](sizing.md#3-consumo-de-ia-por-estudiante).
3. Despliegue a producción, invitaciones a la beta cerrada y recolección de datos para calibrar `target_hours`.
4. ADR de monetización y pagos (K3), con lo aprendido del costo de IA por usuario.

**Hecho cuando:** hito A cerrado (onboarding, lecciones diarias, streak, Free Talk con reporte, tutor y perfil) con 36 lecciones de la Etapa 1 en producción.

### Ola 3.5 — Diferenciales de la beta (≈3–4 semanas)

**Objetivo:** las funciones que hacen que alguien elija EchoPath y se quede, antes de abrir la beta pública.

1. ADR de lecciones generadas por usuario → J1 "practica con tu propio material".
2. J2 "tu voz antes y después" (grabación base al terminar el onboarding y luego una vez al mes).
3. J5 acentos y velocidades en el contenido de la Etapa 1 y siguientes.
4. K3 cobro según el ADR de la Ola 3; los límites de uso pasan a depender del plan.

**Hecho cuando:** un usuario pega las notas de su stand-up y en menos de un minuto practica un shadowing con ellas; al mes ve su grabación base al lado de la nueva con las métricas comparadas; puede pasar al plan de pago.

### Ola 4 en adelante — Hitos B y C

Siguen el plan de implementación sin cambios de orden: **Fase 4** (personalización, 7 ejercicios nuevos, generación de contenido con revisión; más J6 simulacros y K4 herramienta de contenido) → **Fase 5** (pronunciación, banco de errores, checkpoints y **avance real entre etapas**; más J3 errores del hispanohablante y J4 vocabulario personal) → **Fase 6** (PWA, recordatorios con `reminder_time`, logros, Google, verificación de email; más J7 manos libres, J8 calentamiento con calendario y F10) → **Fase 8** (ruta C2). K5 (empresas) y K6 (compartir con mentor) quedan para después del hito B. La Fase 7 (producción) ya quedó cubierta en las olas 0–3 y sigue como trabajo continuo.

### Pista de contenido (en paralelo)

| Momento | Meta | Cómo |
|---|---|---|
| Durante las olas 0–1 | E3 plantilla y guía de estilo; E4 banco de ubicación revisado; E5 validaciones | A mano |
| Antes de cerrar la ola 3 | E1: Etapa 1 con 36 lecciones (unidades 1–6) | A mano, ~5 lecciones por semana |
| Hito B | Etapas 1–5 de IT (~804 lecciones) | Generación con Claude en tiempo de contenido + revisión (Fase 4) |
| Hito C | Etapas 6–7 (~462 lecciones) | Igual, con audio de varias voces y acentos |

### Reglas para ejecutar el plan

- Cada ítem de este documento se vuelve un issue con su ID (`A3`, `B2`…), su épica y su ola.
- Una dependencia o proveedor nuevo (correo, ElevenLabs u otro TTS fuera del ADR 0001, outbox) entra con su ADR antes del código. Sentry y Playwright ya están en el [ADR 0001](decisions/0001-stack.md).
- Cada arreglo de bug empieza por la prueba que lo reproduce.
- Al cerrar una ola se actualizan este documento, `implementation-plan.md` y `CHANGELOG.md`.
