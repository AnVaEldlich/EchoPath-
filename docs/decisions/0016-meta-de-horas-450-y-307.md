# ADR 0016 — Meta de horas: 450 h hasta C1 y 307 h de C1 a C2

- **Estado:** Aceptado (reemplaza el punto 1 del [ADR 0014](0014-horas-segun-contenido.md); los puntos 2 y 3 siguen vigentes)
- **Fecha:** 2026-12-15

## Contexto

EchoPath no busca solo "aprobar un nivel": quiere formar a alguien que hable con fluidez, de forma conversacional y profesional, y que se defienda en vocabulario, que es lo que se espera de un C1 y un C2. Las metas de 220 h (B1 → C1) y 150 h (C1 → C2) del ADR 0014 se quedaban en la parte baja de lo que ese objetivo pide.

Cambridge University Press (2018, *How long does it take to learn a foreign language?*) estima 380–560 h guiadas de B1 a C1 y 300–400 h de C1 a C2, en las cuatro habilidades. La mitad oral de esos rangos es de 190–280 h y 150–200 h. **Las nuevas metas quedan por encima de ese rango oral.** Es una decisión de producto, no un resultado de la investigación: se paga con más tiempo del alumno a cambio de más práctica de producción, repaso y conversación.

## Decisión

1. **Tramo C1 (etapas 1–5): 450 h.** Cada etapa conserva su peso relativo (× ≈2.05): 51, 71, 92, 112 y 124 h.
2. **Tramo C2 (etapas 6–7): 307 h**, en la misma proporción: 143 y 164 h. De B1 a C2, **757 h**.
3. **`planned_lessons` se recalcula** con la mezcla de la metodología (30 % lecciones nuevas en las etapas 1–4 y 25 % en las 5–7) y con lecciones de ~9 min en las etapas 1–2 y ~10 min desde la 3: 102, 144, 168, 204, 186, 216 y 246 lecciones (1,266 en total, antes ~720).
4. La meta sigue sin bajarse en el código: para abrir etapas se ajusta la exigencia (`unlock_hours`, ADR 0014) o se escribe contenido, nunca `target_hours`.

## Consecuencias

- **Tiempo del alumno** (todos los días): a 30 min diarios, B1 → C1 son ~30 meses (2.5 años) y B1 → C2, ~50 meses. A 60 min, ~15 y ~25 meses. La meta de 10 min diarios deja de ser viable para llegar a C1 y se presenta solo como hábito.
- La web muestra los plazos largos en años ("about 2.5 years").
- **Contenido:** casi se duplica (1,266 lecciones por área). La producción manual de la primera área pasa a ~1,270 h; la generación con revisión (Fase 4) deja de ser opcional.
- La meta se recalibra con datos de la beta: horas reales hasta aprobar cada checkpoint (Fase 5).
- Las pruebas y la documentación que citaban 220/150/370 h se actualizan a 450/307/757 h.
