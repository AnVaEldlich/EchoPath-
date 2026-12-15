# ADR 0001 — Stack de frontend y backend

- **Estado:** Aceptado
- **Fecha:** 2026-12-07

## Contexto

EchoPath necesita: una interfaz muy animada y táctil al estilo Duolingo/Brilliant, que funcione bien en móvil; grabación de audio de hasta 30 minutos; un pipeline de voz e IA (transcripción, análisis, tutor en streaming); progreso, streak y gamificación con reglas de negocio claras.

## Decisión

### Frontend: Next.js 16 + React 19 + TypeScript

- **Next.js (App Router)**: rutas por carpetas, layouts anidados (barra de streak/XP persistente), renderizado en el servidor para la landing y despliegue trivial en Vercel.
- **Tailwind CSS v4 + shadcn/ui**: componentes accesibles (Radix) que se copian al repo y se adaptan; sin pelear con una librería cerrada para lograr el estilo "juego".
- **Motion** para microinteracciones (botones que rebotan, barras que se llenan, transiciones entre ejercicios) y **Lottie** para celebraciones.
- **TanStack Query** para todo lo que viene del API (caché, reintentos, actualizaciones optimistas de XP). **Zustand** solo para el estado local del reproductor de lecciones.
- **wavesurfer.js** para visualizar ondas en shadowing (tu voz vs. la original).
- **PWA** (fase 6) para instalar en el celular y recibir recordatorios.

### Backend: Python 3.12 + FastAPI

- El ecosistema de voz e IA es más fuerte en Python (faster-whisper, SDK de Anthropic, librerías de métricas de texto).
- **FastAPI** es async (bueno para SSE del tutor y llamadas a proveedores), genera OpenAPI automáticamente (de ahí salen los tipos del frontend) y valida con Pydantic v2.
- **SQLAlchemy 2 async + Alembic** para el ORM y migraciones; **PostgreSQL 16** por jsonb (payloads de ejercicios, transcripciones) y fiabilidad.
- **arq + Redis** para trabajos asíncronos (transcripción y análisis de grabaciones largas) y tareas programadas (cierre diario del streak). Es asyncio nativo y comparte código con el API.

### IA y voz

- **Claude (`claude-opus-5-5`)** con el SDK oficial `anthropic` para feedback, tutor y generación de contenido. Ver ADR 0004.
- **STT** detrás de un puerto: faster-whisper (local, gratis, MVP) y Deepgram (producción). Ver ADR 0003.
- **Azure Speech** para TTS (voces con marcas de tiempo por palabra) y evaluación de pronunciación.

## Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| Django + DRF (stack que ya conozco) | Excelente para CRUD y admin, pero el trabajo async (SSE, streaming del LLM, muchas llamadas a proveedores) es más natural en FastAPI; aquí no se usan plantillas de Django. |
| Node/NestJS en el backend | Un solo lenguaje, pero el ecosistema de audio/ML en Python es superior. |
| Supabase como backend completo | Rápido para empezar, pero la lógica de negocio (evaluadores, streak, pipeline de IA) terminaría repartida en funciones edge difíciles de probar. |
| React Native / Expo | La web cubre el MVP; el grabador y el reproductor se diseñan para poder portarse luego. Se reevalúa tras la fase 6. |
| Celery | Más maduro, pero síncrono; arq encaja mejor con SQLAlchemy async. Si arq queda corto se cambia detrás de `worker.py`. |

## Actualización (2026-12-07, Fase 0)

- Se usa **Next.js 16.5**, la versión estable al crear el proyecto. Cambios frente a la 15 que afectan al código: `middleware` ahora se llama `proxy`, `cacheComponents` viene activado y la documentación de la versión instalada está en `apps/web/node_modules/next/dist/docs/`.
- shadcn/ui 4 (preset Nova sobre Radix) usa el paquete `cn` (de shadcn) en lugar de `clsx` + `tailwind-merge`.

## Consecuencias

- Dos lenguajes (TS y Python): se compensa con tipos generados desde OpenAPI y un monorepo (ADR 0002).
- Hay que instalar `uv` y `pnpm` (ver `docs/development.md`).
