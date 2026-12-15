# ADR 0010 — Foto de perfil y biblioteca de grabaciones

- **Estado:** Aceptado
- **Fecha:** 2026-12-14
- **Reemplaza en parte:** [ADR 0008](0008-audio-del-mvp.md) (la grabación ya no se queda solo en el navegador)

## Contexto

El usuario pidió dos cosas en `/profile`:

1. Editar su **foto de perfil**.
2. Que los **audios que graba en la app** queden guardados en su perfil, para volver a escucharlos, descargarlos o compartirlos.

Hasta ahora ([ADR 0008](0008-audio-del-mvp.md)) la grabación vivía solo en el navegador y no se subía. Subirla es el primer paso de E08 (Fase 2), y el almacenamiento S3 estaba previsto ([ADR 0005](0005-local-s3-storage.md)) pero sin código. Esta decisión adelanta solo lo mínimo de E08: **subida simple de audio corto con URL prefirmada**. La subida multiparte, el respaldo en IndexedDB y la transcripción siguen en la Fase 2.

## Decisión

### Almacenamiento

- Se crea el puerto `integrations/storage/port.py` con cuatro operaciones: URL prefirmada de subida, URL prefirmada de descarga, `stat` y borrado. El adaptador `s3.py` usa **`boto3`** (nueva dependencia): firma las URLs sin I/O y las operaciones de red (`head_object`, `delete_objects`) corren en `asyncio.to_thread`.
- Los servicios reciben el puerto por parámetro. Las pruebas usan un fake en memoria; nunca tocan S3.
- Un solo bucket (`echopath-audio`) con prefijos por usuario: `users/<user_id>/avatar/…` y `users/<user_id>/recordings/…`. El bucket es privado.
- Todas las URLs prefirmadas caducan en ≤ 15 minutos. La subida firma `Content-Type` y `Content-Length`, así que el navegador no puede subir otra cosa que lo declarado.
- El cliente **nunca** envía una clave de objeto. El API la deriva de `user_id` + el id del registro.

### Foto de perfil (`identity`)

- El navegador recorta la imagen a un cuadrado de 256 px, la codifica (WebP, o JPEG si no hay WebP) y la sube con URL prefirmada. Pesa unos pocos KB.
- `POST /me/avatar/uploads` → URL de subida; `PUT /me/avatar` confirma (el API comprueba tipo y tamaño con `stat`, borra la foto anterior); `DELETE /me/avatar` la quita.
- `UserOut.avatar_url` apunta a `GET /me/avatar?v=<versión>`, una ruta estable que responde **302** a una URL prefirmada nueva. Así la imagen se cachea mientras no cambie, aunque las URLs caduquen.
- Tipos aceptados: `image/webp`, `image/jpeg`, `image/png`; máximo 512 KB.

### Grabaciones (`speech`, módulo nuevo)

- Tabla `recordings` según [domain-model.md](../domain-model.md#speech): `kind`, `storage_key`, `mime_type`, `duration_seconds`, `upload_status` (`uploading` → `uploaded`), `retain_until`. Se añaden `size_bytes` y el contexto para mostrarla (`title`, `prompt`, `exercise_type`, `lesson_id`, `exercise_id`). El contexto lo resuelve el API con `CurriculumService`; el cliente solo manda el id del ejercicio.
- Flujo: `POST /speech/uploads` (crea el registro y devuelve la URL) → el navegador sube directo a S3 → `POST /speech/recordings/{id}/complete` (el API verifica con `stat`). Un registro `uploading` que nunca se completa lo limpia el worker.
- La web guarda **la toma final** de cada ejercicio hablado: sube la grabación cuando el usuario comprueba su respuesta, no cada intento de "Again".
- `GET /speech/recordings` (paginado por id; los UUID v7 ordenan por tiempo), `GET /speech/recordings/{id}/url?download=` y `DELETE /speech/recordings/{id}`.
- Toda consulta filtra por `user_id`; pedir la grabación de otro usuario responde 404.

### Retención y cuota

- `AUDIO_RETENTION_DAYS` (ya estaba en `.env.example`, 30 por defecto) fija `retain_until`. Un trabajo programado del worker borra el objeto y el registro al vencer. El perfil muestra cuándo se borra cada audio. `0` significa "sin caducidad".
- Cuota por usuario (`AUDIO_QUOTA_MB`, 500 por defecto) para que nadie llene el almacenamiento. Límites por grabación: 10 MB y 5 minutos.
- `SpeechService.delete_all_for_user` borra los audios de una cuenta. Hoy no hay endpoint de eliminar cuenta; cuando exista (Fase 6) debe llamarlo, junto con la foto.

### Compartir

- "Compartir" usa la **Web Share API con el archivo** (`navigator.share({ files })`): el audio sale del dispositivo solo a la app que el usuario elija. Donde el navegador no lo soporta, el botón descarga el archivo.
- No hay enlaces públicos. El audio de voz es dato personal y un enlace público necesitaría tokens, caducidad, revocación y una ruta sin sesión. Si se quiere más adelante, será otro ADR.

### CORS

El navegador sube y descarga directo del almacenamiento, de otro origen. El bucket debe permitir `PUT` y `GET` desde `WEB_ORIGIN` y exponer `ETag`. En SeaweedFS lo cubre `-s3.allowedOrigins`; en R2 se configura en la política CORS del bucket (se anota en [development.md](../development.md)).

## Consecuencias

- Una dependencia nueva en el API: `boto3` (y `botocore`).
- El audio ya no es solo local. El perfil debe decirlo claro y dejar borrar cada grabación.
- Quien pida el audio de otro usuario no obtiene nada, pero hay que mantener la prueba de aislamiento en el CI.
- E08 (Fase 2) reutiliza el puerto y la tabla `recordings`: añade `multipart_upload_id`, la transcripción y los trozos.
