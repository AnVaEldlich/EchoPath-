# Plan — horas de etapa alcanzables sin bajar la meta

> **Nota (2026-12-15):** las cifras de este plan (220 h / 150 h / 370 h) se subieron a 450 h / 307 h / 757 h por el [ADR 0016](decisions/0016-meta-de-horas-450-y-307.md); el mecanismo (`unlock_hours`) no cambia.

- **Fecha:** 2026-12-15
- **Resuelve:** la consecuencia 1 del [ADR 0013](decisions/0013-horas-y-habla-obligatorias.md). La decisión queda en el [ADR 0014](decisions/0014-horas-segun-contenido.md).

## Problema

La Etapa 1 pide 25 h para abrir la Etapa 2, pero hoy tiene 6 lecciones de las 75 planeadas y no hay Free Talk. Una pasada normal por una lección da 1–3 min de práctica efectiva. Llegar a 25 h exigiría unas 300 pasadas. Las horas están bien como meta del alumno, pero no como requisito mientras el contenido no exista.

## Qué dice la investigación

- No hay un estudio que mida cuántas horas **solo de habla** hacen falta de B1 a C1. Lo más sólido es Cambridge University Press (2018, *How long does it take to learn a foreign language?*). Para adultos con buena motivación y buenos recursos, estima horas de aprendizaje guiado (clase más estudio guiado, en las cuatro habilidades):
  - B1 → B2: 180–260 h; B2 → C1: 200–300 h. **De B1 a C1: 380–560 h.**
  - C1 → C2: 300–400 h.
  - Cambridge aclara que son cifras orientativas, no validadas empíricamente.
- Speaking y listening son dos de las cuatro habilidades. La mitad oral de esas horas es **190–280 h de B1 a C1** y **150–200 h de C1 a C2**.
- Nuestras metas (220 h de B1 a C1 y 150 h más hasta C2) caen dentro de esos rangos y cuentan solo minutos activos. **Se mantienen como la meta del alumno.**

## Decisión

Se separan dos cosas que hoy son una sola:

1. **Meta de horas** (`target_hours` de cada etapa). Es la investigada y no se baja. Cada alumno ve la suma desde su etapa de ubicación hasta el nivel que eligió: de B1 a C1, 220 h; de B1 a C2, 370 h.
2. **Horas para abrir la siguiente etapa.** Se reparten según el contenido que existe:
   - Según la metodología, las horas salen un 30 % de lecciones nuevas, un 30 % de repaso y un 40 % de Free Talk.
   - Cada lección publicada carga su parte: `target_hours × 60 % / planned_lessons`. En la Etapa 1 son 12 min por lección (una pasada nueva de 6 min más un repaso).
   - El 40 % de Free Talk se suma cuando ese modo exista.
   - Fórmula: `unlock_hours = target_hours × (0.6 × min(1, publicadas / planeadas) + 0.4 × free_talk)`. Con las 75 lecciones y Free Talk, vuelve a ser la meta completa.
   - Hoy, en la Etapa 1: `25 × 0.6 × 6/75 = 1.2 h`.
3. **Lecciones más densas.** El dimensionamiento supone 6 min de práctica efectiva por pasada, y hoy dan 1–3. Se enriquecen las 6 lecciones de la Etapa 1:
   - Se suma al final un shadowing largo y una respuesta libre, sin cambiar los IDs de los ejercicios que ya existen.
   - El *Speak up* pasa a 2 minutos, como dice la metodología.
   - Así, 2–3 pasadas por lección cubren sus 12 min. No hace falta crear lecciones nuevas para que las cuentas cierren: cada lección nueva suma su parte a la exigencia. Las 69 que faltan siguen el plan de contenido (Fase 4).

## Pasos

| # | Paso | Dónde |
|---|---|---|
| 1 | `StageSummary` expone `planned_lessons`. | `curriculum` |
| 2 | `unlock_hours` por etapa; el bloqueo, "completed", `hours_met` y `practice_more` lo usan en lugar de `target_hours`. | `learning/service.py` |
| 3 | `PathStageOut.unlock_hours` y `PathOut.goal` (nivel elegido, horas de la meta, horas hechas y cuántas fueron hablando). | `learning/schemas.py` |
| 4 | Enriquecer las 6 lecciones de la Etapa 1. | `content/` |
| 5 | Web: "Stage 2 opens at 1.2 h", la meta del alumno en el perfil y en el camino, y textos de bloqueo con las horas reales. | `apps/web` |
| 6 | Reglas y documentos: la meta investigada queda fija en `.cursor/rules/content.mdc`, `CLAUDE.md`, la metodología y el dimensionamiento. ADR 0014. | `docs/`, `.cursor/rules/` |
| 7 | Pruebas del API y de la web; verificación en el navegador. | — |

## Después

- Free Talk (Fase 2): activar su 40 % en la fórmula.
- Recalibrar las metas con datos de la beta: cuántas horas reales tardan los alumnos en aprobar cada checkpoint (Fase 5).
