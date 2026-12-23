# Dimensionamiento — qué tan grande es el camino a C1 y C2

Este documento mide el plan de cuatro formas:

1. Cuánto tiempo le toma al estudiante.
2. Cuánto contenido hay que producir.
3. Cuánta IA consume un estudiante.
4. Cuánto trabajo de desarrollo falta.

Todas las cifras salen de las metas de `content/stages/*/stage.yaml` y de los supuestos que se indican en cada sección. Si cambia una meta, se recalcula. Desde la Fase 1, `echopath content stats` compara el contenido escrito contra estas metas.

## 1. Tiempo del estudiante

Las metas de horas cuentan solo práctica efectiva (micrófono grabando o audio de ejercicio sonando). Están en [learning-methodology.md §4](learning-methodology.md#4-horas-y-etapas).

| Tramo | Horas |
|---|---|
| B1 → C1 (etapas 1–5) | **450 h** |
| B2 → C1 (etapas 3–5) | 328 h |
| C1 → C2 (etapas 6–7) | **307 h** |
| B1 → C2 (etapas 1–7) | **757 h** |

Meses según la meta diaria, practicando todos los días:

| Meta diaria | B1 → C1 | B2 → C1 | C1 → C2 | B1 → C2 |
|---|---|---|---|---|
| 10 min | 89 meses | 65 | 61 | 149 |
| 20 min | 44 | 32 | 30 | 75 |
| **30 min** | **30** | **22** | **20** | **50** |
| 45 min | 20 | 14 | 13 | 33 |
| 60 min | 15 | 11 | 10 | 25 |

- **Si practicas 5 de cada 7 días, multiplica por 1.4.** Por ejemplo, de B1 a C1 con 30 minutos pasan a ser unos 42 meses.
- Los meses se redondean al entero más cercano, igual que en el API (`GET /onboarding/options`).
- La meta de 10 minutos sirve para mantener el hábito, no para llegar a C1 en un tiempo razonable. El onboarding debe decirlo cuando la meta elegida y el objetivo no cuadren.
- **Contraste:** Cambridge University Press (2018, *How long does it take to learn a foreign language?*) estima, para adultos en buen contexto, 380–560 horas guiadas de B1 a C1 y 300–400 de C1 a C2, en las cuatro habilidades y como cifras orientativas. La mitad oral (190–280 h y 150–200 h) queda **por debajo** de nuestras 450 h y 307 h, que cuentan solo minutos activos. Es una decisión de producto ([ADR 0016](decisions/0016-meta-de-horas-450-y-307.md)): el objetivo es un hablante fluido, conversacional y profesional con vocabulario amplio. Son la meta del alumno y no se bajan; lo que se exige para abrir cada etapa sigue al contenido publicado ([ADR 0014](decisions/0014-horas-segun-contenido.md)).

## 2. Contenido por área

### Supuestos

- **Mezcla de práctica:** está en [learning-methodology.md §4](learning-methodology.md#4-horas-y-etapas).
- **Práctica efectiva por lección:** unos 9 min en las etapas 1–2 y 10 min desde la 3 (lecciones densas, ADR 0014 y 0016). El número de lecciones sale de `horas × % de lecciones nuevas ÷ minutos por lección`.
- **Tamaño de una unidad:** 6 lecciones (5 regulares y 1 *Speak up*).
- **Free Talk:** 20 min por sesión en promedio, mezclando sesiones de 15 y 30.

| Etapa | Nivel | Horas | Lecciones nuevas | Unidades | Horas de Free Talk y role-play | Sesiones de Free Talk |
|---|---|---|---|---|---|---|
| 1 | B1 | 51 | 102 | 17 | 20.4 | 61 |
| 2 | B1+ | 71 | 144 | 24 | 28.4 | 85 |
| 3 | B2 | 92 | 168 | 28 | 36.8 | 110 |
| 4 | B2+ | 112 | 204 | 34 | 44.8 | 134 |
| 5 | C1 | 124 | 186 | 31 | 55.8 | 167 |
| **Tramo C1** | | **450** | **804** | **134** | **186** | **557** |
| 6 | C1+ | 143 | 216 | 36 | 64.4 | 193 |
| 7 | C2 | 164 | 246 | 41 | 73.8 | 221 |
| **Tramo C2** | | **307** | **462** | **77** | **138** | **414** |
| **Total** | | **757** | **1,266** | **211** | **~324** | **~971** |

Lo que hay que producir **por cada área** para el camino completo:

| Pieza | Cantidad aproximada |
|---|---|
| Lecciones | ~1,266 |
| Ejercicios (unos 6–7 por lección, lecciones densas) | ~8,000 |
| Audio TTS único (unos 4 min por lección) | ~85 h |
| Temas de Free Talk (un tema por cada 3 sesiones; repetir un tema es parte de la técnica 4/3/2) | ~325 |
| Escenarios de role-play | ~110 |
| Checkpoints | 7 |

### Esfuerzo de producción

| Cómo se produce | Minutos por lección | Primera área (1,266 lecciones) | Cada área nueva |
|---|---|---|---|
| A mano: escribir, revisar y generar el TTS | ~60 | ~1,270 h, unas 32 semanas a tiempo completo | Lo mismo |
| Generación con Claude y revisión humana (Fase 4) | ~15 | ~320 h | ~210 h: la plantilla ya existe, solo se revisa el pack |

**Conclusión:** el contenido, no el código, es la parte más grande del plan.

- El MVP (Fase 1) se escribe a mano: solo las primeras 6 unidades de la Etapa 1, unas 36 lecciones.
- Desde la Fase 4, todo contenido nuevo pasa por plantilla → generación → validación → revisión.
- Con 1,266 lecciones por área, la generación con revisión (Fase 4) deja de ser opcional: a mano, la primera área son ~32 semanas a tiempo completo.

## 3. Consumo de IA por estudiante

Se calcula para un estudiante que completa todo el camino, suponiendo que **~60 % del tiempo efectivo es hablando**.

| Recurso | Tramo C1 | Tramo C2 | Total |
|---|---|---|---|
| Audio a transcribir (STT) | ~270 h | ~185 h | **~455 h** |
| Reportes de Free Talk (Claude) | ~557 | ~414 | **~971** |
| Correcciones cortas en lecciones (≈1.5 por lección) | ~1,200 | ~700 | **~1,900** + repeticiones |
| Mensajes al tutor | según el límite diario (Fase 3) | | |

El costo en dinero se calcula multiplicando estas cantidades por los precios vigentes de cada proveedor. El panel de costos de la Fase 7 lo mide con datos reales.

Los recursos que más pesan son el STT de las sesiones largas y los reportes de Free Talk. Por eso el plan incluye:

- faster-whisper propio en el MVP.
- *Prompt caching* en los prompts de sistema.
- Límites diarios.

## 4. Trabajo de desarrollo

Semanas estimadas para una persona a medio tiempo. El detalle de cada fase está en [implementation-plan.md](implementation-plan.md).

| Hito | Fases | Semanas | Contenido necesario al cerrar |
|---|---|---|---|
| ✅ Fundaciones | 0 | 1–2 (hecho) | — |
| **A. Beta cerrada:** el ciclo diario completo para IT | 1, 2, 3 y primer despliegue | 7–10 | Etapa 1, unidades 1–6 (~36 lecciones), a mano |
| **B. Ruta C1:** de B1 a C1 de punta a punta | 4, 5, 6 | 8–9 | Etapas 1–5 de IT (~804 lecciones), con generación y revisión |
| **C. Ruta C2:** de C1 a C2 | 8 | 2–3 | Etapas 6–7 de IT (~462 lecciones) |
| Producción y endurecimiento | 7 | Continuo; el primer despliegue entra en el hito A | — |

- **Total de código:** unas 17–22 semanas a medio tiempo después de la Fase 0, es decir, 4–5 meses.
- **Contenido:** va en paralelo y es lo que más tiempo toma. Con generación y revisión, el tramo C1 de IT necesita ~200 h de revisión y el tramo C2, ~115 h más.
