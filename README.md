# EchoPath

**Habla inglés todos los días hasta llegar a C1.** Un e-learning 100 % enfocado en *speaking* y *listening* para personas en nivel **B1–B2**, con un camino de etapas al estilo Duolingo/Brilliant, ejercicios de shadowing y más técnicas, sesiones de "Free Talk" de 15/30 minutos con transcripción y corrección por IA, streak diario y un mini tutor ("Echo") para resolver dudas al instante. El contenido se adapta al área profesional del usuario (IT primero).

> Estado: **Fase 0 — Fundaciones** (arquitectura y reglas listas; código por empezar).

## Documentación

| Documento | Contenido |
|---|---|
| [docs/implementation-plan.md](docs/implementation-plan.md) | Visión, stack, fases y riesgos. **Empieza aquí.** |
| [docs/architecture.md](docs/architecture.md) | Sistemas, módulos, estructura de carpetas y flujos. |
| [docs/learning-methodology.md](docs/learning-methodology.md) | Técnicas, etapas, horas, rúbrica y personalización. |
| [docs/domain-model.md](docs/domain-model.md) | Tablas y entidades. |
| [docs/api.md](docs/api.md) | Endpoints por fase. |
| [docs/decisions/](docs/decisions/) | ADRs: stack, monorepo, pipeline de voz, IA. |
| [.cursor/rules/](.cursor/rules/) · [CLAUDE.md](CLAUDE.md) | Reglas de frontend, backend, diseño, pruebas y seguridad. |

## Stack

Next.js 15 · React 19 · TypeScript · Tailwind v4 · shadcn/ui · Motion · TanStack Query — FastAPI · Python 3.12 · SQLAlchemy 2 · PostgreSQL 16 · Redis + arq — Claude (`claude-opus-5-5`) · faster-whisper / Deepgram · Azure Speech — pnpm + Turborepo + uv.

## Estructura

```text
apps/web            Next.js (UI)
apps/api            FastAPI + worker
packages/api-client Cliente TS generado desde OpenAPI
content/            Currículo en YAML
infra/              docker-compose de desarrollo
docs/               Plan, arquitectura y ADRs
```

## Requisitos de desarrollo

- Node.js 22+ con `corepack enable` (pnpm)
- Python 3.12+ y [uv](https://docs.astral.sh/uv/)
- Docker Desktop

```bash
cp .env.example .env
docker compose -f infra/docker-compose.yml up -d
# A partir de la Fase 0:
pnpm install
pnpm dev
```
