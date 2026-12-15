# apps/web — Next.js 16

Interfaz de EchoPath. Estructura y reglas: `docs/architecture.md` §5 y `.cursor/rules/frontend.mdc`, `design-ux.mdc`.

```bash
pnpm --filter @echopath/web dev        # http://localhost:3000 (necesita el API en :8000)
pnpm --filter @echopath/web test       # Vitest
pnpm --filter @echopath/web typecheck  # next typegen + tsc
```

Next.js 16 trae cambios respecto a versiones anteriores; su documentación está en `node_modules/next/dist/docs/` (ver `AGENTS.md`).
