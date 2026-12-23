# ADR 0015 — Rol de administrador para ver todo el camino

- **Estado:** Aceptado
- **Fecha:** 2026-12-15

## Contexto

Quien construye el producto (el dueño, desarrolladores, autores de contenido) necesita abrir cualquier lección de cualquier etapa para revisarla o probar funciones nuevas. Con las reglas de los ADR 0013 y 0014, llegar a la Etapa 2 pide horas de práctica, y las etapas C2 ni siquiera se muestran.

## Decisión

- `users.role`: `learner` (por defecto) o `admin`. `GET /me` lo devuelve.
- **Solo la consola lo asigna:** `uv run echopath users set-role <email> admin|learner`. Ningún endpoint lo cambia; `PATCH /me` lo ignora. Así una cuenta no puede darse permisos a sí misma.
- Para un admin, `learning` abre todas las lecciones de todas las etapas, también las del tramo C2 aún no publicado, y no bloquea por horas. `GET /learning/path` devuelve `unlocked_all: true`, y la web lo avisa.
- El resto de las reglas sigue igual para el admin: el habla mínima para cerrar una lección, el XP, la racha y el registro de horas. Así un admin prueba la experiencia real.
- El rol llega a `learning` como un dato del usuario autenticado, que el router pasa al construir el servicio. `learning` no importa nada de `identity`.

## Consecuencias

- Una cuenta admin no sirve para medir el avance real: sus lecciones abiertas no pasaron por el camino normal. Usa una cuenta `learner` aparte para probar el desbloqueo.
- Para quitar el rol: `set-role <email> learner`. Aplica en la siguiente petición.
- Si más adelante hacen falta permisos finos (editar contenido desde la web, ver métricas), se amplía `role` o se crea una tabla de permisos en un ADR nuevo.
