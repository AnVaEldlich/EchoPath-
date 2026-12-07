# Metodología de aprendizaje — EchoPath

EchoPath entrena dos habilidades: **speaking** y **listening**. La gramática y el vocabulario aparecen solo cuando el usuario los necesita para decir algo mejor.

## 1. Ciclo diario

| Bloque | Duración | Qué hace el usuario |
|---|---|---|
| Lección del camino | 5–10 min | Una lección del mapa (escuchar → imitar → producir). |
| Repaso | 2–5 min | Errores propios que vuelven con repetición espaciada (fase 5). |
| Free Talk (opcional) | 15 o 30 min | Hablar sobre un tema y recibir un reporte. |

La **meta diaria** se elige en el onboarding (10, 20, 30 o 45 minutos de práctica efectiva) y se puede cambiar.

## 2. Prueba de ubicación

Duración: ~8 minutos.

1. **Listening** (6 ítems, de B1 a C1): audios cortos con preguntas de comprensión y un dictado.
2. **Speaking** (2 tareas): describir tu trabajo (60 s) y dar una opinión sobre un tema de tu área (90 s).
3. Se transcriben las respuestas y Claude las puntúa con la rúbrica de la sección 5. El listening se puntúa por respuestas correctas.

| Resultado | Acción |
|---|---|
| A2 o menor | No se admite. Mensaje amable con recursos para llegar a B1 y opción de repetir la prueba en 30 días. |
| B1 | Empieza en la Etapa 1. |
| B1+ | Empieza en la Etapa 2. |
| B2 | Empieza en la Etapa 3. |
| B2+ | Empieza en la Etapa 4. |
| C1 o más | Se admite en la Etapa 5 con aviso de que el producto está pensado para llegar a C1. |

## 3. Estructura del camino

```text
Etapa (nivel)  →  Unidad (tema del área)  →  Lección (5–10 min)  →  Ejercicios (3–8)
```

- Cada **lección** sigue el patrón **input → imitación → producción**: escuchar un audio real del área, imitarlo (shadowing / repetición) y luego producir algo propio.
- Cada **unidad** cierra con una lección de "Speak up" más larga (respuesta de 2–3 min sobre el tema).
- Cada **etapa** cierra con un **checkpoint** (fase 5).

## 4. Horas y etapas

Las horas cuentan solo **práctica efectiva**: segundos con el micrófono grabando dentro de un ejercicio + segundos de audio de ejercicio reproducido. Las metas son estimaciones iniciales, configurables en `content/` y ajustables con datos reales.

| Etapa | Nivel | Enfoque | Meta de horas (speaking + listening) |
|---|---|---|---|
| 1. Foundations Boost | B1 | Fluidez básica, conectores, pasado y futuro con naturalidad, entender audio a velocidad media. | 25 h |
| 2. Fluent Routines | B1+ | Rutinas del trabajo (reuniones, actualizaciones, correos dichos en voz alta), *chunks* frecuentes. | 35 h |
| 3. Professional Conversations | B2 | Discutir, negociar, explicar procesos, entender acentos variados y velocidad nativa. | 45 h |
| 4. Nuance & Precision | B2+ | Matices, hedging, registro formal e informal, phrasal verbs, idioms del área. | 55 h |
| 5. C1 Gateway | C1 | Hablar 5+ minutos con estructura, argumentar, improvisar, presentaciones técnicas. | 60 h |

Avanzar de etapa requiere **las dos cosas**: cumplir las horas de la etapa y aprobar el checkpoint. Con 30 min diarios, de B1 a C1 son ~15 meses; con 45 min, ~10.

## 5. Rúbrica de speaking (inspirada en los descriptores CEFR)

Cada criterio de 0 a 5. Se usa en la prueba de ubicación, en Free Talk y en los checkpoints.

| Criterio | Qué mide | Señales automáticas |
|---|---|---|
| Fluency | Velocidad, pausas, autocorrecciones. | WPM, pausas > 2 s por minuto, muletillas por minuto. |
| Coherence | Organización, conectores, ideas desarrolladas. | Conectores distintos usados. |
| Lexical range | Variedad y precisión del vocabulario. | Riqueza léxica (MTLD), palabras fuera del top 3000. |
| Grammatical accuracy | Errores por cada 100 palabras y su gravedad. | Errores detectados por Claude. |
| Pronunciation | Inteligibilidad, acento de palabra, entonación. | Confianza del STT por palabra; Azure en fase 5. |

## 6. Técnicas (tipos de ejercicio)

| Tipo (`exercise.type`) | Técnica | Habilidad | Fase |
|---|---|---|---|
| `listen_and_repeat` | Escuchar una frase y repetirla. | Pronunciación, chunks | 1 |
| `shadowing` | Hablar **al mismo tiempo** que el audio, con texto resaltado palabra a palabra (karaoke). Modos: con texto, sin texto, a 0.75× / 1× / 1.25×. | Ritmo, entonación, linking | 1 |
| `dictation` | Escuchar y escribir lo que se oye. | Listening de detalle, connected speech | 1 |
| `listen_and_answer` | Audio del área + pregunta respondida en voz alta o por opción. | Comprensión | 1 |
| `speak_prompt` | Responder hablando a una pregunta (30–90 s). | Producción | 1 |
| `four_three_two` | Hablar del mismo tema 4 min, luego 3, luego 2. | Fluidez | 4 |
| `roleplay_ai` | Conversación por voz con un personaje (entrevistador, cliente, compañero en el stand-up). | Interacción | 4 |
| `retell` | Escuchar una historia o explicación y contarla con tus palabras. | Listening + paraphrasing | 4 |
| `explain_concept` | Explicar un concepto de tu área como si fuera para alguien nuevo (técnica Feynman). | Coherencia, vocabulario técnico | 4 |
| `debate` | Defender una postura y luego la contraria. | Argumentación | 4 |
| `rapid_fire` | Preguntas cortas con 5 s para empezar a responder. | Velocidad de respuesta | 4 |
| `minimal_pairs` | Distinguir y producir pares (ship/sheep, work/walk). | Pronunciación | 4 |
| `free_talk` | Monólogo de 15/30 min con reporte. | Todo | 2 |
| `checkpoint` | Tarea evaluada con la rúbrica. | Todo | 5 |

## 7. Personalización por área

El contenido se compone de dos capas:

1. **Plantilla de lección** (independiente del área): técnica, objetivo comunicativo, nivel, duración. Ejemplo: *"shadowing de una actualización de estado en una reunión, B1+"*.
2. **Pack de área**: escenarios, vocabulario, personajes y temas. Ejemplo IT: daily stand-up, code review, incidente en producción, entrevista técnica, demo a cliente, retrospectiva.

La lección final = plantilla + pack. Para el MVP (solo IT) se escribe a mano. Desde la fase 4, Claude genera las variantes de otras áreas **en tiempo de contenido**: se validan contra el esquema, se revisan y se guardan en caché por `(plantilla, área, etapa)`; ningún usuario recibe contenido generado sin pasar por ese proceso.

Además, dentro del área, el usuario elige subperfil (por ejemplo IT: frontend, backend, data, QA, DevOps, soporte) para afinar temas de Free Talk y role-plays.

## 8. Feedback

- **Corto (en lecciones):** máximo 2 correcciones por respuesta para no abrumar, más una frase "así lo diría un hablante C1".
- **Largo (Free Talk):** reporte completo; los errores se agrupan por patrón ("omites el sujeto *it*", "usas *since* en lugar de *for*").
- **Tono:** primero lo que salió bien, luego lo que mejorar. Nunca se marca como error lo que el STT entendió con baja confianza; se muestra como "revisa la pronunciación".
