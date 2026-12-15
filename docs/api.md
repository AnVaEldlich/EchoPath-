# Contratos de la API — EchoPath

Base: `/api/v1`. JSON en `snake_case`. Autenticación por cookies `httpOnly`: `ep_access` (JWT, 15 min), `ep_refresh` (rotativo, solo en `/api/v1/auth`) y `ep_session` (marcador para el proxy de la web). También se acepta `Authorization: Bearer <access>` para clientes que no son navegador. La fuente de verdad es el OpenAPI que genera FastAPI (`/api/v1/openapi.json`); esta tabla es el mapa de alto nivel por fase.

## Errores

```json
{ "error": { "code": "lesson_locked", "message": "Complete the previous lesson first.", "details": {} } }
```

Códigos HTTP: 400 validación de negocio, 401 sin sesión, 403 sin permiso, 404, 409 conflicto/idempotencia, 422 validación de esquema, 429 límite.

## Endpoints

| Fase | Método y ruta | Módulo | Descripción |
|---|---|---|---|
| 0 | `GET /health` | core | Estado del API, DB y Redis. |
| 0 | `POST /auth/register` | identity | Crea usuario (`pending_placement`). |
| 0 | `POST /auth/login` · `POST /auth/refresh` · `POST /auth/logout` | identity | Sesión con cookies. |
| 0 | `GET /me` | identity | Usuario + perfil + resumen de gamificación. |
| 1 | `PATCH /me` | identity | Editar nombre visible, zona horaria (aplica desde el siguiente día local) e idioma de las explicaciones. |
| 1 | `POST /auth/change-password` | identity | Contraseña actual + nueva; cierra las demás sesiones. |
| 1 | `GET /onboarding/options` | onboarding | Áreas con subáreas, metas de nivel y metas diarias con los meses estimados hasta C1 y C2. |
| 1 | `PUT /onboarding/profile` | onboarding | Crear el perfil en el onboarding: área, subárea, objetivo, meta de nivel (C1/C2), meta diaria. |
| 1 | `GET /onboarding/profile` · `PATCH /onboarding/profile` | onboarding | Leer (404 `profile_not_found` antes del onboarding) y editar el perfil desde `/profile`. Devuelve la estimación de horas y meses hasta la meta. |
| 1 | `POST /onboarding/placement` · `GET /onboarding/placement/{id}` | onboarding | Iniciar y consultar la prueba de ubicación. |
| 1 | `POST /onboarding/placement/{id}/answers` | onboarding | Enviar respuesta (listening o grabación). |
| 1 | `GET /learning/path` | learning | Mapa: etapas, unidades, lecciones con estado. |
| 1 | `GET /learning/lessons/{id}` | learning | Lección con ejercicios sin las respuestas y el punto donde retomar. 403 `lesson_locked`. |
| 1 | `POST /learning/attempts` | learning | Registrar intento (idempotente con `client_attempt_id`). |
| 1 | `POST /learning/lessons/{id}/complete` | learning | Cierra la lección; devuelve puntaje, XP, tiempo practicado y la siguiente lección. 400 `lesson_incomplete`. |
| 1 | `GET /gamification/summary` | gamification | XP total, meta del día, streak (actual, récord, freezes, en riesgo), los últimos 7 días y horas de práctica. |
| 1 | `POST /speech/uploads` | speech | URL prefirmada para audio corto. |
| 2 | `POST /speech/recordings` | speech | Crea grabación larga + subida multiparte. |
| 2 | `POST /speech/recordings/{id}/parts` | speech | URL prefirmada para la parte N. |
| 2 | `POST /speech/recordings/{id}/complete` | speech | Cierra la subida y encola el análisis. |
| 2 | `GET /feedback/reports` · `GET /feedback/reports/{id}` | feedback | Reportes de Free Talk. |
| 2 | `GET /events` | notifications | Stream SSE (`feedback.ready`, `streak.updated`, …). |
| 3 | `POST /tutor/conversations` | tutor | Nueva conversación con contexto. |
| 3 | `POST /tutor/conversations/{id}/messages` | tutor | Mensaje; respuesta en SSE. |
| 5 | `GET /feedback/mistakes/due` | feedback | Errores para repasar hoy. |
