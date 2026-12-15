# ADR 0009 — Prueba de ubicación sin evaluar todavía el habla

- **Estado:** Aceptado (temporal, hasta E08 y E09)
- **Fecha:** 2026-12-14

## Contexto

La metodología ([§2](../learning-methodology.md#2-prueba-de-ubicación)) define la prueba así:

- **Listening:** 8 ítems, de B1 a C1+.
- **Speaking:** 2 tareas habladas, que se transcriben y que Claude puntúa con la rúbrica.

Hoy no hay transcripción (E08) ni análisis con Claude (E09). Pero sin ubicación todos empiezan en la Etapa 1, incluidos quienes ya son B2.

## Decisión

1. **Banco de ítems como contenido:** cada área tiene el suyo en `content/placement/<área>.yaml`.
   - Los ítems de listening son `listen_and_answer` con opciones o `dictation`.
   - Las tareas habladas son `speak_prompt`.
   - Reusan los esquemas y evaluadores de los ejercicios.
   - `echopath content sync` guarda el banco en `domain_packs.placement`.
2. **El nivel sale del listening por bandas:**
   - Cada ítem tiene su nivel (B1, B1+, B2, B2+, C1).
   - Una banda se aprueba con un promedio ≥ 0,5. Un dictado cuenta su puntaje parcial.
   - El resultado es la última banda aprobada antes de la primera que se falla.
   - Fallar la banda B1 da **A2**: no se admite, y puede repetir la prueba en 30 días.
3. **Las tareas habladas se hacen igual,** grabadas en el navegador como en el reproductor ([ADR 0008](0008-audio-del-mvp.md)).
   - Se pueden saltar.
   - Por ahora no cambian el nivel.
   - El resultado queda marcado como `provisional`.
4. **Ubicación** (de resultado a etapa de inicio):

   | Resultado | Etapa de inicio |
   |---|---|
   | B1 | 1 |
   | B1+ | 2 |
   | B2 | 3 |
   | B2+ | 4 |
   | C1 | 5, y la meta pasa a C2 |

   El tramo C2 abre en la Fase 8; por eso un resultado C1 empieza en la Etapa 5.
5. **Saltar la prueba:** quien no quiere hacerla (o no puede hablar ahora) empieza en la Etapa 1.
6. **Lo que hace el camino con la ubicación:**
   - Las etapas anteriores a la de inicio quedan abiertas, para practicar sin bloquear nada.
   - El orden lineal empieza en la etapa de inicio.
   - Si esa etapa aún no tiene lecciones, el camino ofrece las anteriores mientras llega el contenido.

## Consecuencias

- Alguien con buen oído pero poco speaking puede quedar ubicado más arriba de lo que debería. Por eso el resultado se muestra como provisional.
- Con E08/E09, las tareas habladas se puntúan con la rúbrica y el nivel final combina ambas partes.
- A quienes tienen un resultado provisional se les ofrecerá repetir la prueba.
