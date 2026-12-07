# ADR 0002 — Monorepo con pnpm + Turborepo y uv

- **Estado:** Aceptado
- **Fecha:** 2026-12-07

## Contexto

El frontend depende del contrato del backend. Si viven en repos distintos, los tipos se desincronizan y cada cambio de API exige dos PRs.

## Decisión

- Un solo repositorio con `apps/web`, `apps/api`, `packages/api-client` y `content/`.
- **pnpm workspaces + Turborepo** orquestan las tareas JS (`dev`, `build`, `lint`, `typecheck`, `test`) con caché.
- **uv** gestiona el entorno y las dependencias de `apps/api` (`pyproject.toml` + `uv.lock`). Turborepo llama a los scripts de uv a través del `package.json` de `apps/api` para que `pnpm dev` levante todo.
- `packages/api-client` se **genera** desde el OpenAPI del API (`pnpm gen:api`). CI falla si el cliente generado no coincide con el API.

## Consecuencias

- Un PR puede cambiar API, cliente y UI juntos.
- `content/` versiona el currículo junto al código que lo interpreta.
