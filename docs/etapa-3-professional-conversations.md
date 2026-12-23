# Etapa 3 — Professional Conversations (B2): plan de implementación

Plan para **escribir** la siguiente etapa. No cambia código, tipos de ejercicio ni `target_hours`.

- **Área:** IT (la plantilla se reutiliza en las demás áreas desde la Fase 4).
- **Meta:** 92 h de práctica oral efectiva ([ADR 0016](decisions/0016-meta-de-horas-450-y-307.md)); checkpoint mínimo 3.0.
- **Contenido a escribir:** 28 unidades × 6 lecciones = **168 lecciones** (`planned_lessons: 168` ya está en `content/stages/stage-3-professional-conversations/stage.yaml`). Hoy no hay unidades.
- **Enfoque (metodología §4):** discutir, negociar, explicar procesos y seguir acentos variados a velocidad casi nativa. La Etapa 2 cubre la rutina; esta etapa cubre la conversación en la que hay que convencer, ceder o explicar.
- **Tipos de ejercicio:** solo los 5 que ya existen (`listen_and_repeat`, `shadowing`, `dictation`, `listen_and_answer`, `speak_prompt`). `debate`, `roleplay_ai` y el resto llegan en la Fase 4 y se dejan descritos al final, igual que en la [Etapa 2](etapa-2-fluent-routines.md).

Documentos que mandan al escribir: [progresion-de-dificultad.md](progresion-de-dificultad.md) (fila B2), [content.mdc](../.cursor/rules/content.mdc), [sizing.md §2](sizing.md#2-contenido-por-área).

## 1. Qué debe poder hacer el alumno al terminar (B2)

1. Discrepar en una revisión de diseño, defender una decisión con un trade-off y construir sobre la idea de otra persona hasta cerrar un acuerdo.
2. Negociar fecha o alcance: ofrecer un rango, una condición y una alternativa, y cerrar con dueños y con lo que queda fuera.
3. Explicar un proceso o un sistema a un público mixto, de la causa al efecto, y comprobar que la otra persona entendió.
4. Pedir ayuda a otro equipo, hablar de una dependencia bloqueada y dar un estado a alguien no técnico (número, riesgo, pedido).
5. Contar un demo, responder en vivo (contestar, aparcar o admitir que no sabe) y mantener la calma si empujan.
6. Discrepar con su manager, escalar lo que ya intentó y reparar la confianza después de un fallo.
7. Entrevistar a un candidato con preguntas de seguimiento, facilitar una retrospectiva corta y recomendar con datos incompletos.

La unidad 1 se parece a la última de la Etapa 2 (entrevista y 1:1). La unidad 28 ya roza el matiz de la Etapa 4, sin hedging ni modismos como objetivo principal.

## 2. Cómo sube la dificultad respecto a la Etapa 2

Suben cinco palancas ([progresion-de-dificultad.md](progresion-de-dificultad.md)): menos andamio, respuestas más largas, audio más largo y más rápido, acentos nuevos y preguntas de inferencia.

| | Etapa 2 (escrita) | **Etapa 3 (objetivo)** |
|---|---|---|
| Audio modelo | 50–80 palabras | **80–110** (≈95) |
| Velocidad | 125–140 ppm | **140–150 ppm** |
| Respuesta hablada máxima | ~2.7 min | **3.5 min** |
| Habla mínima por lección | ~180 s | **~240 s** (regular ~220 s; *Speak up* ~340 s) |
| Frases meta por respuesta | 4–5 | **3** en la guiada; **0–2** pistas en la libre |
| Acentos | US y GB | **US, GB, AU e IN**; los dos audios de una lección no repiten acento |
| Comprensión | dato explícito | opciones plausibles y **una inferencia** por lección |
| Shadowing | 0.75× y 1× | **1× y 1.25×**; más tiempo sin texto. 0.75× solo en la unidad 1 |

`pnpm content:difficulty` avisa si la etapa queda por debajo de su fila o no supera a la anterior. No mide léxico, acentos ni ppm reales: eso se revisa a mano (sección 6).

## 3. Plantilla de lección (se repite en las 168)

Cada lección regular sigue **input → imitación → producción** con 8 ejercicios:

| # | Ejercicio | Qué practica |
|---|---|---|
| 1 | `listen_and_answer` (opciones) sobre un modelo de 80–110 palabras; una pregunta es de inferencia | Comprensión con distractores plausibles |
| 2–3 | `listen_and_repeat` × 2, frases de 10–16 palabras con una subordinada | *Chunks* de conversación, no de rutina |
| 4 | `dictation` con un número, una sigla o un nombre propio | Detalle en habla conectada |
| 5 | `shadowing` del modelo (con y sin texto; 1× y 1.25×) | Ritmo a velocidad de trabajo |
| 6 | `speak_prompt` guiado (90–150 s) con 3 frases meta | Producción con poco andamio |
| 7 | `listen_and_answer` hablado (`expected_ideas`) sobre un segundo audio, otro acento | Comprensión + respuesta corta |
| 8 | `speak_prompt` más libre (120–210 s), como mucho 2 pistas | Discutir, negociar o explicar sin guion |

La lección **Speak up** (la 6.ª, `kind: speak_up`) tiene 5 ejercicios: comprensión de un modelo de 120–150 palabras, shadowing de ese modelo a 1× y 1.25×, un *chunk* para repetir, y dos respuestas (150–210 s y 120–180 s) que juntan la unidad.

Reglas de redacción:

- Lenguaje de una reunión de verdad, nunca de libro de texto.
- Cada lección: un objetivo comunicativo, 3 *chunks* y, en la respuesta guiada, 3 frases meta.
- La posición de la opción correcta rota. Las incorrectas son cosas que alguien podría haber entendido.
- No más de un 15 % de palabras nuevas respecto a la Etapa 2 en un audio modelo.
- Ruido ligero de fondo: se anota en la voz para cuando exista `content tts`. Hasta entonces el texto tiene que entenderse solo.
- Ejercicios nuevos, si hacen falta después de publicar, van al final. No se reordenan los de una lección publicada.

## 4. Mapa de unidades y orden de escritura

Se escriben **en este orden**, de a cuatro. Cada cuarta unidad integra las tres anteriores con la misma plantilla (todavía no hay unidad `review`: eso espera a la Fase 4). IDs estables: carpeta, `unit.yaml` y archivos de lección iguales al `id`.

| # | Unidad (`id`) | Objetivo comunicativo | Lenguaje clave | Ola |
|---|---|---|---|---|
| 1 | `s3-disagreeing-in-a-design-review` | Discrepar sin cerrar la conversación | *I see it differently, the risk I see is, can we look at* | A |
| 2 | `s3-defending-a-technical-decision` | Defender una decisión con un trade-off | *we chose this because, the trade-off is, what we gave up* | A |
| 3 | `s3-building-on-an-idea` | Sumar a la idea de otro y poner una condición | *building on that, that works if, one thing I'd add* | A |
| 4 | `s3-closing-a-design-review` | Integrar: preguntar, discrepar, acordar y cerrar | *so the decision is, we're not doing, owner is* | A |
| 5 | `s3-negotiating-a-date` | Negociar una fecha con rango y condición | *we can do it by, if we drop, the realistic range is* | B |
| 6 | `s3-negotiating-scope` | Cambiar alcance por tiempo o calidad | *if we keep the date, which part can wait, out of scope* | B |
| 7 | `s3-refusing-with-options` | Decir que no y ofrecer dos caminos | *we can't take that this sprint, option one, option two* | B |
| 8 | `s3-closing-a-negotiation` | Integrar: recap, dueños y lo que queda fuera | *what we agreed, what's out, I'll confirm in writing* | B |
| 9 | `s3-explaining-a-process` | Explicar un proceso del equipo paso a paso | *first we, then, the step people skip is* | C |
| 10 | `s3-explaining-a-system` | Explicar cómo funciona un sistema a un público mixto | *at a high level, the request goes, what the user sees* | C |
| 11 | `s3-cause-and-effect` | Causa, efecto y qué cambiamos | *because of that, as a result, so we changed* | C |
| 12 | `s3-walkthrough-for-a-newcomer` | Integrar: guiar y comprobar que entendió | *let me know if I lose you, so in your words, the part to remember* | C |
| 13 | `s3-asking-another-team` | Pedir ayuda con contexto y una fecha | *we need your help with, by Thursday, what we already tried* | D |
| 14 | `s3-a-blocked-dependency` | Hablar de una dependencia bloqueada y las opciones | *we're blocked on, if that slips, our fallback is* | D |
| 15 | `s3-stakeholder-update` | Estado para alguien no técnico: número, riesgo, pedido | *in short, the number that matters, what I need from you* | D |
| 16 | `s3-aligning-two-teams` | Integrar: dejar a dos equipos en el mismo plan | *same plan, your part, our part, we'll check on* | D |
| 17 | `s3-telling-the-demo-story` | Contar el demo: problema, qué hicimos, qué significa | *the problem was, what we shipped, what this means for you* | E |
| 18 | `s3-handling-live-questions` | Contestar, aparcar o decir que no sabe | *I'll come back to that, I don't have that number, let me check* | E |
| 19 | `s3-a-difficult-stakeholder` | Mantener el rumbo si empujan | *I hear that this is urgent, here's what we can do today* | E |
| 20 | `s3-demo-and-a-hard-question` | Integrar: demo más una pregunta incómoda | *let me show you, the hard part is, the limit is* | E |
| 21 | `s3-disagreeing-with-your-manager` | Discrepar hacia arriba con una propuesta | *I'd like to push back, my proposal is, the risk if we don't* | F |
| 22 | `s3-escalating-cleanly` | Escalar impacto y lo que ya se intentó | *I'm escalating because, impact is, we already tried* | F |
| 23 | `s3-delivering-a-hard-message` | Dar una mala noticia con el siguiente paso | *I need to tell you, the new date is, the next step is* | F |
| 24 | `s3-repairing-after-a-miss` | Integrar: hacerse cargo, nuevo plan, invitar preguntas | *that one's on me, here's the new plan, what questions do you have* | F |
| 25 | `s3-interviewing-a-candidate` | Preguntar y profundizar en una historia | *tell me more about, what was your part, what would you do differently* | G |
| 26 | `s3-facilitating-a-retro` | Sacar opiniones, resumir y proponer un cambio | *what should we keep, what got in the way, one change for next sprint* | G |
| 27 | `s3-deciding-with-incomplete-data` | Recomendar sin tener todos los datos | *we don't know yet, based on what we do know, I recommend* | G |
| 28 | `s3-a-full-professional-conversation` | Cierre: discrepar, explicar, negociar un punto y cerrar | *let me play that back, the one point to settle, we're agreed that* | G |

Dentro de cada unidad: lecciones 1 a 5 suben de dificultad y la 6 es el *Speak up*. Títulos de lección en inglés, como en la Etapa 2; el `id` de la lección empieza por el `id` de la unidad.

Vocabulario nuevo: se agrega a `content/domains/it.yaml` **con la ola que lo usa**, no las 28 unidades de una vez. No se duplican términos que ya están (reuniones, incidentes, entrevistas de la Etapa 2).

## 5. Olas de trabajo

Cada ola es una rama `content/etapa-3-<letra>` (o se sigue en la rama de contenido que ya esté abierta). No se abre la siguiente hasta cumplir el "hecho cuando" de la actual.

| Ola | Unidades | Hecho cuando |
|---|---|---|
| A | 1–4 | `content validate` en verde. Tres lecciones al azar se notan más exigentes que tres de la Etapa 2. La unidad 1 todavía se puede seguir viniendo de la entrevista de la Etapa 2. |
| B | 5–8 | Negociar se distingue de "anunciar un retraso" (Etapa 2): hay cesión, no solo un plan nuevo. |
| C | 9–12 | Un audio modelo de la unidad 10 cabe en 80–110 palabras y se entiende dicho a un público mixto. |
| D | 13–16 | Hay al menos un audio AU o IN en cada lección de esta ola, distinto del otro audio. |
| E | 17–20 | La respuesta libre de la unidad 20 llega al tope de 3.5 min sin listas de frases meta. |
| F | 21–24 | El tono es directo y profesional. El hedging fino y los modismos se dejan para la Etapa 4. |
| G | 25–28 | `pnpm content:stats` muestra la etapa en **168/168**. `pnpm content:difficulty` no avisa por debajo de la fila B2 ni por debajo de la Etapa 2. |

En cada ola, antes de darla por cerrada:

1. `uv run echopath content validate` (o `pnpm content:sync` si hay base local).
2. `pnpm content:difficulty` sobre lo ya escrito.
3. Leer en voz alta un *Speak up* de la ola: si suena a consigna de examen, se reescribe.

No se toca `target_hours` (92). Si la etapa se siente inalcanzable, se ajusta después la exigencia `unlock_hours` o se escribe más contenido, nunca la meta ([ADR 0016](decisions/0016-meta-de-horas-450-y-307.md)).

## 6. Revisión humana (lo que el comando no mide)

Antes de marcar la etapa terminada:

1. Palabras del modelo, habla mínima, frases meta y ejercicios por lección, contra la tabla de la sección 2.
2. Léxico: ≤ 15 % de palabras nuevas frente a la Etapa 2 en tres audios modelo al azar.
3. Acentos: en el conjunto de la etapa aparecen US, GB, AU e IN, y ninguna lección repite acento en sus dos audios.
4. Cuando exista TTS, escuchar a ~145 ppm con el acento de la fila. Hasta entonces, la nota de voz queda en el YAML.

## 7. Piezas que esperan a otras fases

Quedan definidas para no rediseñarlas. No se escriben como lecciones en esta etapa.

### Free Talk (Fase 2): 37 temas (~110 sesiones; cada tema se repite 3 veces)

1. A technical decision you had to defend
2. A time you disagreed in a meeting and what you did next
3. How you explain your system to someone non-technical
4. A negotiation that ended in a trade-off
5. A request you had to refuse
6. A dependency that blocked your team
7. How you ask another team for help
8. A demo that did not go as planned
9. A question you could not answer in the moment
10. A stakeholder who wanted everything at once
11. A time you disagreed with your manager
12. An escalation you wish you had done sooner
13. A hard message you had to deliver
14. A miss you had to own
15. How you interview someone for your team
16. A retrospective that actually changed something
17. A decision you made with incomplete data
18. How a deploy works on your team, step by step
19. A design review that changed your mind
20. The trade-off you accept most often
21. How you keep a meeting from going in circles
22. A scope change that was worth it
23. A scope change that was not
24. How you write the recap after a tense meeting
25. Explaining a bug's cause without blaming
26. What you cut when the date cannot move
27. A cross-team plan that failed
28. How you prepare a status update for a director
29. A candidate answer that impressed you
30. A candidate answer that worried you
31. One change you would propose in your next retro
32. A risk you can explain with one number
33. How you park a question and still look prepared
34. What "good enough to ship" means on your team
35. A process your team should stop doing
36. How you rebuild trust after a bad release
37. The conversation you are avoiding at work

### Role-play (Fase 4): 14 escenarios

`design-review`, `decision-defense`, `date-negotiation`, `scope-trade`, `process-walkthrough`, `system-explainer`, `cross-team-request`, `blocked-dependency`, `stakeholder-status`, `client-demo-qa`, `upward-disagreement`, `clean-escalation`, `candidate-interview`, `retro-facilitation`.

Se agregan a `content/domains/it.yaml` cuando exista `roleplay_ai`, no antes: el archivo ya tiene los escenarios de la Etapa 2.

### Checkpoint (Fase 5), mínimo 3.0 (B2)

- **Tarea 1 — monólogo (4 min):** explicar un proceso del equipo y recomendar un cambio, con un número y un riesgo.
- **Tarea 2 — interacción (5 min):** negociar con un personaje que no acepta la fecha ni el alcance propuestos.
- **Tarea 3 — listening (5 preguntas):** una conversación de unos 2 min entre dos acentos distintos; al menos dos preguntas son de inferencia.
- Rúbrica de [learning-methodology.md §5](learning-methodology.md#5-rúbrica-de-speaking-inspirada-en-los-descriptores-cefr): promedio ≥ 3.0 y ningún criterio por debajo de 2.5.

## 8. Fuera de este plan

- No se implementa la Fase 2 (STT, TTS, Free Talk). Este documento solo deja los temas listos.
- No se rellena la Etapa 1 (sigue en 6 lecciones). Quien ubica en B2 cae en esta etapa: hasta que la ola A esté sincronizada, el camino sigue prestando lecciones, como hoy.
- No se crean tipos de ejercicio nuevos ni se modifica el evaluador.
