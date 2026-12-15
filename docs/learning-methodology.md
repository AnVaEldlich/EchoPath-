# Metodología de aprendizaje — EchoPath

EchoPath entrena dos habilidades: **speaking** y **listening**. La gramática y el vocabulario aparecen solo cuando el usuario los necesita para decir algo mejor.

El camino tiene dos tramos ([ADR 0006](decisions/0006-ruta-c2.md)):

- **Tramo C1:** de B1 a C1, en las etapas 1–5.
- **Tramo C2:** de C1 a C2, en las etapas 6–7.

El usuario elige su meta (C1 o C2) en el onboarding y puede cambiarla en el perfil. El tamaño del camino en horas, meses y lecciones está en [sizing.md](sizing.md).

## 1. Ciclo diario

| Bloque | Duración | Qué hace el usuario |
|---|---|---|
| Lección del camino | 5–10 min | Una lección del mapa (escuchar → imitar → producir). |
| Repaso | 2–5 min | Errores propios que vuelven con repetición espaciada (fase 5). |
| Free Talk (opcional) | 15 o 30 min | Hablar sobre un tema y recibir un reporte. |

La **meta diaria** se elige en el onboarding (10, 20, 30, 45 o 60 minutos de práctica efectiva) y se puede cambiar en el perfil.

## 2. Prueba de ubicación

Duración: ~8 minutos.

1. **Listening** (8 ítems, de B1 a C1+): audios cortos con preguntas de comprensión y un dictado.
2. **Speaking** (2 tareas): describir tu trabajo (60 s) y dar una opinión sobre un tema de tu área (90 s).
3. Se transcriben las respuestas y Claude las puntúa con la rúbrica de la sección 5. El listening se puntúa por respuestas correctas.

| Resultado | Acción |
|---|---|
| A2 o menor | No se admite. Mensaje amable con recursos para llegar a B1 y opción de repetir la prueba en 30 días. |
| B1 | Empieza en la Etapa 1. |
| B1+ | Empieza en la Etapa 2. |
| B2 | Empieza en la Etapa 3. |
| B2+ | Empieza en la Etapa 4. |
| C1 o más | Entra al tramo C2, en la Etapa 6, y su meta pasa a C2. Si ya domina la Etapa 6, la salta aprobando su checkpoint. |

## 3. Estructura del camino

```text
Etapa (nivel)  →  Unidad (tema del área)  →  Lección (5–10 min)  →  Ejercicios (3–8)
```

- Cada **lección** tiene al menos un ejercicio hablado y sigue el patrón **input → imitación → producción**: escuchar un audio real del área, imitarlo (shadowing / repetición) y luego producir algo propio.
- Cada **unidad** cierra con una lección de "Speak up" más larga (respuesta de 2–3 min sobre el tema).
- Cada **etapa** cierra con un **checkpoint** (fase 5).

## 4. Horas y etapas

Las horas cuentan solo **práctica efectiva**: segundos con el micrófono grabando dentro de un ejercicio, más segundos de audio de ejercicio reproducido. La fuente de verdad de las metas es `content/stages/*/stage.yaml`; son estimaciones iniciales que se ajustan con datos reales.

| Etapa | Tramo | Nivel | Enfoque | Horas | Acumulado | Checkpoint mínimo |
|---|---|---|---|---|---|---|
| 1. Foundations Boost | C1 | B1 | Fluidez básica, conectores, pasado y futuro con naturalidad, entender audio a velocidad media. | 25 h | 25 h | 2.0 |
| 2. Fluent Routines | C1 | B1+ | Rutinas del trabajo (reuniones, actualizaciones, correos dichos en voz alta), *chunks* frecuentes. | 35 h | 60 h | 2.5 |
| 3. Professional Conversations | C1 | B2 | Discutir, negociar, explicar procesos, entender acentos variados y velocidad nativa. | 45 h | 105 h | 3.0 |
| 4. Nuance & Precision | C1 | B2+ | Matices, hedging, registro formal e informal, phrasal verbs, idioms del área. | 55 h | 160 h | 3.5 |
| 5. C1 Gateway | C1 | C1 | Hablar 5+ minutos con estructura, argumentar, improvisar, presentaciones técnicas. | 60 h | **220 h** | 4.0 |
| 6. Advanced Command | C2 | C1+ | Charlas de 10 min sin preparación, liderar reuniones, persuadir, responder preguntas difíciles, entender podcasts y conferencias a velocidad real. | 70 h | 290 h | 4.4 |
| 7. Mastery | C2 | C2 | Precisión y matiz casi nativos, mediación (explicar lo complejo a cualquier audiencia), ironía y significado implícito, cualquier acento, negociar bajo presión. | 80 h | **370 h** | 4.8 |

Para avanzar de etapa hacen falta **las dos cosas**: cumplir las horas de la etapa y aprobar el checkpoint. Las horas ya se exigen ([ADR 0013](decisions/0013-horas-y-habla-obligatorias.md)); el checkpoint llega en la Fase 5. Además, cada lección pide un mínimo de habla por pasada: la suma de lo que cada ejercicio hablado necesita para la nota completa. Las etapas altas exigen más horas porque cada salto de nivel cuesta más que el anterior. Con 30 minutos diarios, de B1 a C1 son ~14 meses y de C1 a C2, ~10 más. La tabla completa por meta diaria está en [sizing.md](sizing.md#1-tiempo-del-estudiante).

**Mezcla de práctica por etapa.** La mezcla cambia con el nivel: en los niveles altos se produce más y se imita menos.

| Etapas | Lecciones nuevas | Repaso y repetición | Free Talk y role-play |
|---|---|---|---|
| 1–4 | 30 % | 30 % | 40 % |
| 5–7 | 25 % | 30 % | 45 % |

## 5. Rúbrica de speaking (inspirada en los descriptores CEFR)

Cada criterio se puntúa de 0 a 5. Se usa en la prueba de ubicación, en Free Talk y en los checkpoints.

| Puntaje | Nivel equivalente |
|---|---|
| 2 | B1 |
| 3 | B2 |
| 4 | C1 |
| 5 | C2 |

Un checkpoint se aprueba si el promedio llega al mínimo de la etapa (tabla de la sección 4) y ningún criterio queda más de 0.5 por debajo de ese mínimo.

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
| `impromptu` | Tema sorpresa: 1 min para pensar y 3–5 min hablando. | Fluidez sin preparación | 8 |
| `register_shift` | Decir lo mismo en tres registros (con un amigo, con tu equipo, con un directivo). | Registro, rango léxico | 8 |
| `mediation` | Escuchar un audio técnico y explicarlo a otra audiencia (cliente, directivo, alguien nuevo). | Mediación, coherencia | 8 |
| `implicit_meaning` | Audio con ironía, indirectas o actitud implícita: explicar qué quiso decir realmente el hablante. | Listening fino | 8 |
| `qa_defense` | Presentar una idea y defenderla ante preguntas difíciles e interrupciones de un personaje IA. | Interacción bajo presión | 8 |

## 7. Personalización por área

El contenido se compone de dos capas:

1. **Plantilla de lección** (independiente del área): técnica, objetivo comunicativo, nivel, duración. Ejemplo: *"shadowing de una actualización de estado en una reunión, B1+"*.
2. **Pack de área**: escenarios, vocabulario, personajes y temas. Ejemplo IT: daily stand-up, code review, incidente en producción, entrevista técnica, demo a cliente, retrospectiva.

La lección final = plantilla + pack. Para el MVP (solo IT) se escribe a mano. Desde la fase 4, Claude genera las variantes de otras áreas **en tiempo de contenido**: se validan contra el esquema, se revisan y se guardan en caché por `(plantilla, área, etapa)`; ningún usuario recibe contenido generado sin pasar por ese proceso.

Además, dentro del área, el usuario elige subperfil (por ejemplo IT: frontend, backend, data, QA, DevOps, soporte) para afinar temas de Free Talk y role-plays.

## 8. Feedback

- **Corto (en lecciones):** máximo 2 correcciones por respuesta para no abrumar, más una frase "así lo diría alguien un nivel arriba del tuyo" (C1 en el tramo C1, C2 en el tramo C2).
- **Largo (Free Talk):** reporte completo; los errores se agrupan por patrón ("omites el sujeto *it*", "usas *since* en lugar de *for*").
- **Tono:** primero lo que salió bien, luego lo que mejorar. Nunca se marca como error lo que el STT entendió con baja confianza; se muestra como "revisa la pronunciación".
