# Progresión de dificultad por etapa

Guía para escribir y revisar contenido de modo que **cada etapa sea claramente más difícil que la anterior**, sin saltos bruscos. Complementa [learning-methodology.md §4](learning-methodology.md#4-horas-y-etapas) (niveles y horas) y [etapa-2-fluent-routines.md](etapa-2-fluent-routines.md) (una etapa ya escrita).

## 1. Qué hace difícil un ejercicio

Siete palancas, ordenadas de mayor a menor efecto. Una etapa nueva sube **al menos cuatro** de ellas respecto a la anterior.

1. **Andamiaje:** cuántas frases meta (`target_language`) se dan, si el texto se muestra y cuántas veces se puede escuchar. Baja con el nivel.
2. **Longitud y exigencia de la producción:** duración de las respuestas habladas y habla mínima por lección. Sube.
3. **Longitud y velocidad del audio:** palabras del modelo y palabras por minuto reales (velocidades de `shadowing` y estilo de la voz). Sube.
4. **Léxico:** frecuencia de las palabras (más fuera del top 3,000), *phrasal verbs*, expresiones fijas, ironía y registro. Sube.
5. **Variedad de voces y acentos:** una voz US/GB al inicio; varios acentos, voces superpuestas y ruido después.
6. **Complejidad del tema y de la tarea:** del hecho concreto («qué hice ayer») a la postura argumentada y al significado implícito.
7. **Dificultad de las preguntas de comprensión:** distractores cada vez más plausibles, preguntas de inferencia y respuestas habladas en lugar de opciones.

## 2. Tabla de referencia por etapa

Las filas 1 y 2 están **medidas** sobre el contenido escrito (`echopath content stats` + la medición de la sesión de la Etapa 2). Las filas 3–7 son **objetivos de diseño** que se ajustan con la primera etapa que se escriba y con datos de la beta.

| Etapa | Nivel | Audio modelo (palabras) | Velocidad del audio (ppm) | Respuesta hablada máx. | Habla mínima por lección | Frases meta por respuesta | Ejercicios por lección | Acentos y voces |
|---|---|---|---|---|---|---|---|---|
| 1 | B1 | 25–45 (≈30) | 110–125 | ~2 min | ~105 s | 3–4 | ~6 | US y GB, una voz por audio |
| **2** | B1+ | 50–80 (≈64) | 125–140 | ~2.7 min | ~180 s | 4–5 | ~7.5 | US y GB, dos voces por lección |
| 3 | B2 | 80–110 | 140–150 | 3.5 min | ~240 s | 3 | 8 | + AU e IN; ruido ligero |
| 4 | B2+ | 110–150 | 150–160 | 4.5 min | ~300 s | 2 | 8–9 | + 4 acentos; modismos y *hedging* |
| 5 | C1 | 150–200 | 160–170 | 6 min | ~360 s | 0–2 (solo pistas de tema) | 9 | Todos los acentos; 2–3 hablantes |
| 6 | C1+ | 200–260 | 170–180 | 8 min | ~420 s | 0 | 9 | Velocidad nativa; voces superpuestas |
| 7 | C2 | 250–350 | 180–200 | 10 min | ~480 s | 0 | 9–10 | Todo; ironía, implícitos, ruido real |

Notas:

- «Habla mínima» es lo que suman los `required_speaking_seconds` de los ejercicios (ADR 0013). La exigencia se calcula sobre el contenido real: no se fija a mano, se **diseña** el contenido para llegar a ese orden de magnitud.
- La velocidad en ppm se logra con la voz elegida y con las velocidades de `shadowing` (en C1 incluir 1.25×; en C2, 1.25× y 1.5× como retos). El modelo de 2.5 palabras por segundo del evaluador (150 ppm) es una estimación común para todas las etapas.
- Los tipos nuevos (debate, mediación, preguntas bajo presión) ya están definidos en la metodología §6 y reemplazan ejercicios hablados simples a partir de la Etapa 4.

## 3. Cómo cambia cada tipo de ejercicio con el nivel

| Tipo | B1–B1+ (etapas 1–2) | B2–B2+ (etapas 3–4) | C1–C2 (etapas 5–7) |
|---|---|---|---|
| `listen_and_answer` | Opciones claras sobre un dato explícito | Opciones plausibles; una pregunta de inferencia | Respuesta hablada con `expected_ideas`; actitud y matiz |
| `listen_and_repeat` | Frases de 6–10 palabras | 10–16 palabras, con subordinadas | 15–25 palabras, ritmo y entonación de discurso |
| `dictation` | Una frase con contracciones | Frases con numeración, siglas y nombres propios | Fragmentos con habla conectada y cifras |
| `shadowing` | 0.75× y 1×, con y sin texto | 1× y 1.25×; más sin texto | 1.25×; primero sin texto; 1.5× como reto |
| `speak_prompt` | Guiado con frases meta; 1–2 min | Dos partes; 2–3.5 min | Sin frases meta; objeciones y réplica; 4–10 min |

## 4. Rampa dentro de una etapa

- La **primera unidad** de una etapa se parece a la última de la anterior (sin saltos); la **última** ya roza la siguiente.
- Dentro de una unidad, las lecciones 1 a 5 suben de dificultad y el *Speak up* integra todo con la respuesta más larga.
- Cada 4 unidades hay una unidad de consolidación o de repaso mezclado (tipo `review`, aún sin plantilla; se diseña con el repaso espaciado de la Fase 4).

## 5. Reglas de revisión (para quien escribe y para quien revisa)

Antes de dar por terminada una etapa:

1. Medir con la fórmula de la sección 2: palabras del modelo, habla mínima, frases meta y ejercicios por lección. Si una métrica queda por debajo de la fila de su etapa, se corrige.
2. Comparar **tres lecciones al azar** de la etapa con tres de la anterior: la nueva debe notarse más exigente a primera vista.
3. Verificar que el léxico nuevo no sube de golpe: no más de un 15 % de palabras desconocidas respecto a la etapa anterior en un audio modelo.
4. Escuchar el audio real (cuando exista TTS) a la velocidad de la etapa, y comprobar que se entiende con el acento de la fila.
5. Si el aprendiz se atasca (mucho «Can't speak now» o muchas repeticiones en una unidad), es señal de salto excesivo: se baja una palanca en esa unidad.

**Comprobación automática.** `pnpm content:difficulty` mide cuatro de las palancas (palabras de shadowing, duración máxima de las respuestas habladas, frases meta por respuesta y ejercicios por lección) y avisa si una etapa queda por debajo de su fila o no es más difícil que la anterior. Los mínimos están en `modules/curriculum/difficulty.py`, algo por debajo de la tabla. No mide léxico, acentos ni velocidad real: eso es revisión humana.

## 6. Señales de la beta para calibrar

Los datos que corrigen esta tabla (Fase 5 y Fase 7):

- Tiempo real por pasada de cada lección contra el mínimo calculado.
- Porcentaje de «Can't speak now» y de repeticiones por lección.
- Horas reales hasta aprobar cada checkpoint, contra la meta de la etapa.
- Puntaje por criterio de la rúbrica (fluidez, coherencia, léxico, gramática, pronunciación) en Free Talk, por etapa.

Si una etapa tarda mucho más o mucho menos que su meta, se ajusta el contenido (primero) y la exigencia `unlock_hours` (después), nunca `target_hours` ([ADR 0016](decisions/0016-meta-de-horas-450-y-307.md)).
