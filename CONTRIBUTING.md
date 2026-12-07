# Contribuir

## Antes de cambiar código

1. Lee `docs/architecture.md` y las reglas en `.cursor/rules/` (resumen en `CLAUDE.md`).
2. Un dominio nuevo es un módulo nuevo en `apps/api/src/echopath/modules/` y `apps/web/src/features/`.
3. Una dependencia o servicio nuevo necesita un ADR en `docs/decisions/` antes de instalarse.
4. Trabaja la fase actual de `docs/implementation-plan.md`.

## Flujo

- Ramas `feature/<tema>`, `fix/<tema>`, `docs/<tema>` desde `main`. PR a `main`.
- Commits en inglés, en imperativo.
- Cambios visibles → `CHANGELOG.md` (Unreleased).

## Estilo

- UI e identificadores en inglés. Documentación en español.
- Python: ruff + mypy. TypeScript: ESLint + Prettier, `strict`.

## Pruebas

```bash
pnpm test              # web + api vía Turborepo
cd apps/api && uv run pytest
```

## Secretos

Copia `.env.example` a `.env`. No commitees `.env`, audios de usuarios ni claves reales.
