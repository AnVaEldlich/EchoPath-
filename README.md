# EchoPath

**Habla inglés todos los días hasta llegar a C1, y si quieres, a C2.** Un e-learning 100 % enfocado en *speaking* y *listening* para personas en nivel **B1–B2**, con un camino de etapas al estilo Duolingo/Brilliant, ejercicios de shadowing y más técnicas, sesiones de "Free Talk" de 15/30 minutos con transcripción y corrección por IA, streak diario y un mini tutor ("Echo") para resolver dudas al instante. El contenido se adapta al área profesional del usuario (IT primero).

> Estado: **Fase 1 — MVP del camino** casi completa (hito A, beta cerrada): currículo como código, onboarding, perfil con foto y grabaciones, prueba de ubicación provisional, camino, reproductor con 5 tipos de ejercicio, XP, meta diaria y streak. Falta sobre todo contenido (6 de ~36 lecciones de la Etapa 1). Pendientes y orden de trabajo: [docs/pendientes-y-plan.md](docs/pendientes-y-plan.md).

## Documentación

| Documento | Contenido |
|---|---|
| [docs/implementation-plan.md](docs/implementation-plan.md) | Visión, stack, hitos, épicas, fases y riesgos. **Empieza aquí.** |
| [docs/sizing.md](docs/sizing.md) | Qué tan grande es el camino a C1 y C2: meses, lecciones, consumo de IA y semanas de desarrollo. |
| [docs/architecture.md](docs/architecture.md) | Sistemas, módulos, estructura de carpetas y flujos. |
| [docs/learning-methodology.md](docs/learning-methodology.md) | Técnicas, etapas, horas, rúbrica y personalización. |
| [docs/domain-model.md](docs/domain-model.md) | Tablas y entidades. |
| [docs/api.md](docs/api.md) | Endpoints por fase. |
| [docs/decisions/](docs/decisions/) | ADRs: stack, monorepo, pipeline de voz, IA, almacenamiento local, ruta C2. |
| [.cursor/rules/](.cursor/rules/) · [CLAUDE.md](CLAUDE.md) | Reglas de frontend, backend, diseño, pruebas y seguridad. |

## Stack

Next.js 16 · React 19 · TypeScript · Tailwind v4 · shadcn/ui · Motion · TanStack Query — FastAPI · Python 3.12 · SQLAlchemy 2 · PostgreSQL 16 · Redis + arq — Claude (`claude-opus-5-5`) · faster-whisper / Deepgram · Azure Speech — pnpm + Turborepo + uv.

## Estructura

```text
apps/web            Next.js (UI)
apps/api            FastAPI + worker
packages/api-client Cliente TS generado desde OpenAPI
content/            Currículo en YAML
infra/              docker-compose de desarrollo
docs/               Plan, arquitectura y ADRs
```

## Arrancar en local

Requisitos: Node.js 22+, pnpm, Python 3.12+, [uv](https://docs.astral.sh/uv/) y Docker Desktop. Guía completa en [docs/development.md](docs/development.md).

```bash
cp .env.example .env
pnpm install
pnpm infra:up       # Postgres, Redis y SeaweedFS
pnpm db:migrate
pnpm dev            # web :3000, API :8000 y worker
```

Abre http://localhost:3000. Documentación interactiva del API: http://localhost:8000/api/v1/docs.
