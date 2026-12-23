# Contratos de la API — EchoPath

Base: `/api/v1`. JSON en `snake_case`. Autenticación por cookies `httpOnly`: `ep_access` (JWT, 15 min), `ep_refresh` (rotativo, solo en `/api/v1/auth`) y `ep_session` (marcador para el proxy de la web). También se acepta `Authorization: Bearer <access>` para clientes que no son navegador. La fuente de verdad es el OpenAPI que genera FastAPI (`/api/v1/openapi.json`); esta tabla es el mapa de alto nivel por fase.

## Errores

```json
{ "error": { "code": "lesson_locked", "message": "Complete the previous lesson first.", "details": {} } }
```

Códigos HTTP: 400 validación de negocio, 401 sin sesión, 403 sin permiso, 404, 409 conflicto/idempotencia, 422 validación de esquema, 429 límite, 500 `internal_error` (con `details.request_id` para buscarlo en los logs).

Las acciones de escritura tienen un límite por hora (`core/rate_limit.py`, `REQUESTS_PER_HOUR`): registrarse por IP; intentos, finalizar lecciones, subidas, prueba de ubicación y exportar los datos por usuario. Pasado el límite responden 429 `rate_limited` con `details.retry_after_seconds`.

Cada respuesta lleva `x-request-id`. Si el cliente manda uno (hasta 64 caracteres `A-Z a-z 0-9 . _ -`), se reutiliza.

En producción no se publican `/docs` ni `/openapi.json`; el cliente TypeScript se genera desde el código (`echopath openapi`).

## Endpoints

| Fase | Método y ruta | Módulo | Descripción |
|---|---|---|---|
| 0 | `GET /health` | core | Estado del API, DB y Redis. |
| 0 | `POST /auth/register` | identity | Crea usuario (`pending_placement`). |
| 0 | `POST /auth/login` · `POST /auth/refresh` · `POST /auth/logout` | identity | Sesión con cookies. |
| 0 | `GET /me` | identity | Usuario + perfil + resumen de gamificación. Incluye `role` (`learner` \| `admin`, [ADR 0015](decisions/0015-rol-admin.md)). |
| 1 | `PATCH /me` | identity | Editar nombre visible, zona horaria (aplica desde el siguiente día local) e idioma de las explicaciones. |
| 1 | `POST /auth/change-password` | identity | Contraseña actual + nueva; cierra las demás sesiones. |
| 1 | `GET /onboarding/options` | onboarding | Áreas con subáreas, metas de nivel y metas diarias con los meses estimados hasta C1 y C2. |
| 1 | `PUT /onboarding/profile` | onboarding | Crear el perfil en el onboarding: área, subárea, objetivo, meta de nivel (C1/C2), meta diaria. |
| 1 | `GET /onboarding/profile` · `PATCH /onboarding/profile` | onboarding | Leer (404 `profile_not_found` antes del onboarding) y editar el perfil desde `/profile`. Devuelve la estimación de horas y meses hasta la meta. |
| 1 | `POST /onboarding/placement` · `GET /onboarding/placement` | onboarding | Iniciar (o retomar) la prueba de ubicación y consultar la última. Quien la saltó puede hacerla cuando quiera; quien tiene resultado, 30 días después (`can_start_new`, `new_test_from`). Repetirla solo sube la etapa de inicio, nunca la baja ni cambia el estado de la cuenta. 409 `retake_not_yet` o `placement_unavailable`. |
| 1 | `POST /onboarding/placement/{id}/answers` | onboarding | Enviar una respuesta (listening o grabación); cuenta la primera. Devuelve `listening_done`. |
| 1 | `POST /onboarding/placement/{id}/complete` · `POST /onboarding/placement/skip` | onboarding | Terminar la prueba (nivel, etapa de inicio y admisión) o saltarla y empezar en la Etapa 1. [ADR 0009](decisions/0009-prueba-de-ubicacion-provisional.md). |
| 1 | `GET /learning/path` | learning | Mapa: etapas, unidades, lecciones con estado. Cada etapa trae `practice_hours`, `target_hours` (la meta), `unlock_hours` (lo que se exige para abrir la siguiente, según el contenido publicado: [ADR 0014](decisions/0014-horas-segun-contenido.md)), `hours_met` y `locked_by_hours`. Con `unlocked_all` (cuentas admin, [ADR 0015](decisions/0015-rol-admin.md)) todas las etapas y lecciones están abiertas. `goal` trae la meta del alumno: nivel elegido, horas desde su etapa de ubicación, horas hechas y cuántas fueron hablando. Con `practice_more`, `current_lesson_id` es una lección para repetir. [ADR 0013](decisions/0013-horas-y-habla-obligatorias.md). |
| 1 | `POST /learning/stages/{id}/reset` | learning | Empieza de nuevo la etapa actual: borra sus lecciones, respuestas y horas (204). XP, racha, actividad diaria y grabaciones se quedan. 409 `stage_not_current` si no es la etapa actual. Límite: 10 por hora. |
| 1 | `GET /learning/lessons/{id}` | learning | Lección con ejercicios sin las respuestas, el punto donde retomar, `min_speaking_seconds` y `spoken_seconds` (lo hablado en la pasada actual). 403 `lesson_locked`. |
| 1 | `POST /learning/attempts` | learning | Registrar intento (idempotente con `client_attempt_id`). |
| 1 | `POST /learning/lessons/{id}/complete` | learning | Cierra la lección; devuelve puntaje, XP, tiempo practicado, la siguiente lección y `daily_goal_reached` (true solo en la finalización que cumplió la meta del día, también si se reintenta la petición). 400 `lesson_incomplete` o `not_enough_speaking` (con `required_seconds` y `spoken_seconds`). |
| 1 | `GET /gamification/summary` | gamification | XP total, meta del día, streak (actual, récord, freezes, en riesgo), los últimos 7 días y horas de práctica. |
| 1 | `DELETE /me` | identity | Borra la cuenta para siempre (pide `password`): primero todos los archivos bajo `users/{id}/` en el almacenamiento, después el usuario y, en cascada, todo lo demás. Cierra la sesión. 400 `wrong_password` (con límite de intentos). |
| 1 | `GET /me/export` | privacy | Copia en JSON de todo lo guardado del usuario, una sección por módulo; el audio va como enlaces que duran ≤ 15 min. `Cache-Control: no-store`. |
| 1 | `POST /me/avatar/uploads` · `PUT /me/avatar` · `DELETE /me/avatar` | identity | Foto de perfil: URL prefirmada de subida, confirmación (el API verifica tipo y tamaño) y borrado. `UserOut.avatar_url` apunta a `GET /me/avatar`, que responde 302 a una URL prefirmada. [ADR 0010](decisions/0010-grabaciones-y-foto-de-perfil.md). |
| 1 | `POST /speech/uploads` | speech | Anuncia una grabación corta y devuelve la URL prefirmada de subida (cuota, tipo, tamaño y duración validados). |
| 1 | `POST /speech/recordings/{id}/complete` | speech | Confirma la subida (el API compara con lo anunciado) y fija `retain_until`. En la Fase 2 también cierra las grabaciones largas. |
| 1 | `GET /speech/recordings` | speech | Grabaciones guardadas del usuario, de la más nueva a la más vieja (`limit`, `cursor`). |
| 1 | `GET /speech/recordings/{id}/url?download=` | speech | URL prefirmada (≤ 15 min) para escuchar o descargar. 404 si es de otro usuario. |
| 1 | `DELETE /speech/recordings/{id}` | speech | Borra el audio y el registro. |
| 2 | `POST /speech/recordings` | speech | Crea grabación larga + subida multiparte. |
| 2 | `POST /speech/recordings/{id}/parts` | speech | URL prefirmada para la parte N. |
| 2 | `POST /speech/recordings/{id}/complete` | speech | Cierra la subida y encola el análisis. |
| 2 | `GET /feedback/reports` · `GET /feedback/reports/{id}` | feedback | Reportes de Free Talk. |
| 2 | `GET /events` | notifications | Stream SSE (`feedback.ready`, `streak.updated`, …). |
| 3 | `POST /tutor/conversations` | tutor | Nueva conversación con contexto. |
| 3 | `POST /tutor/conversations/{id}/messages` | tutor | Mensaje; respuesta en SSE. |
| 5 | `GET /feedback/mistakes/due` | feedback | Errores para repasar hoy. |
