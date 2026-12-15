# ADR 0007 — Cargar el currículo desde YAML

- **Estado:** Aceptado
- **Fecha:** 2026-12-09

## Contexto

El currículo vive en `content/` como YAML (regla `content.mdc`). La Fase 1 necesita leerlo, validarlo y cargarlo en Postgres sin perder el progreso de los usuarios cuando una lección cambia.

## Decisión

- **Lectura con PyYAML** (`yaml.safe_load`). Ya llegaba al proyecto como dependencia de `uvicorn[standard]`. Se declara directa, junto con `types-pyyaml` para mypy. Nunca se usa `yaml.load` sin `safe_`.
- **Validación con Pydantic.**
  - Cada archivo tiene su modelo: pack de área, etapa, unidad y lección.
  - El `payload` de cada ejercicio se valida contra el esquema de su tipo, registrado en `EXERCISE_TYPES`.
  - Se informan todos los errores juntos, con la ruta del archivo.
- **Reglas entre archivos:**
  - Los IDs son únicos.
  - El `id` de una etapa o unidad coincide con el nombre de su carpeta.
  - El orden no se repite dentro del mismo padre.
  - Cada unidad apunta a un área que existe.
- **Sincronización idempotente** (`echopath content sync`):
  - Hace *upsert* por ID.
  - Lo que desaparece del YAML se marca con `archived_at`; no se borra, porque el progreso apunta a esos IDs.
  - Los ejercicios toman el ID `<lección>--<n>`, según su posición.
  - Cada lección guarda un `content_version` (hash de su contenido) para saber si cambió.
- **Medición** (`echopath content stats`): compara las lecciones escritas contra `planned_lessons` de cada `stage.yaml`, la meta de [sizing.md](../sizing.md#2-contenido-por-área).
- **CI** corre `echopath content validate` en cada push.

## Consecuencias

- Un error en el YAML se ve en la CI antes de llegar a la base de datos.
- Reordenar los ejercicios de una lección cambia sus IDs. Si una lección publicada necesita cambios grandes, se crea una lección nueva y se archiva la vieja.
