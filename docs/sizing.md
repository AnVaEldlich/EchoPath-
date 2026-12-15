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
| B1 → C1 (etapas 1–5) | **220 h** |
| B2 → C1 (etapas 3–5) | 160 h |
| C1 → C2 (etapas 6–7) | **150 h** |
| B1 → C2 (etapas 1–7) | **370 h** |

Meses según la meta diaria, practicando todos los días:

| Meta diaria | B1 → C1 | B2 → C1 | C1 → C2 | B1 → C2 |
|---|---|---|---|---|
| 10 min | 43 meses | 32 | 30 | 73 |
| 20 min | 22 | 16 | 15 | 36 |
| **30 min** | **14** | **11** | **10** | **24** |
| 45 min | 10 | 7 | 7 | 16 |
| 60 min | 7 | 5 | 5 | 12 |

- **Si practicas 5 de cada 7 días, multiplica por 1.4.** Por ejemplo, de B1 a C1 con 30 minutos pasan a ser unos 20 meses.
- Los meses se redondean al entero más cercano, igual que en el API (`GET /onboarding/options`).
- La meta de 10 minutos sirve para mantener el hábito, no para llegar a C1 en un tiempo razonable. El onboarding debe decirlo cuando la meta elegida y el objetivo no cuadren.
- **Contraste:** Cambridge estima unas 350–400 horas de estudio guiado para pasar de B1 a C1 en las cuatro habilidades. Nuestras 220 h cubren solo speaking y listening, y solo cuentan minutos activos, no el tiempo de clase. El paso de etapa lo decide el checkpoint, no las horas solas: si las metas resultan cortas o largas, se ajustan con datos.

## 2. Contenido por área

### Supuestos

- **Mezcla de práctica:** está en [learning-methodology.md §4](learning-methodology.md#4-horas-y-etapas).
- **Práctica efectiva por lección:** 6 min en las etapas 1–2, 8 min en las 3–4 y 10 min en las 5–7. Las lecciones crecen con el nivel.
- **Tamaño de una unidad:** 6 lecciones (5 regulares y 1 *Speak up*).
- **Free Talk:** 20 min por sesión en promedio, mezclando sesiones de 15 y 30.

| Etapa | Nivel | Horas | Lecciones nuevas | Unidades | Horas de Free Talk y role-play | Sesiones de Free Talk |
|---|---|---|---|---|---|---|
| 1 | B1 | 25 | 75 | 12 | 10 | 30 |
| 2 | B1+ | 35 | 105 | 18 | 14 | 42 |
| 3 | B2 | 45 | 101 | 17 | 18 | 54 |
| 4 | B2+ | 55 | 124 | 21 | 22 | 66 |
| 5 | C1 | 60 | 90 | 15 | 27 | 81 |
| **Tramo C1** | | **220** | **495** | **83** | **91** | **273** |
| 6 | C1+ | 70 | 105 | 18 | 31.5 | 94 |
| 7 | C2 | 80 | 120 | 20 | 36 | 108 |
| **Tramo C2** | | **150** | **225** | **38** | **67.5** | **202** |
| **Total** | | **370** | **~720** | **~121** | **~159** | **~475** |

Lo que hay que producir **por cada área** para el camino completo:

| Pieza | Cantidad aproximada |
|---|---|
| Lecciones | ~720 |
| Ejercicios (unos 5 por lección) | ~3,600 |
| Audio TTS único (unos 3 min por lección) | ~36 h |
| Temas de Free Talk (un tema por cada 3 sesiones; repetir un tema es parte de la técnica 4/3/2) | ~160 |
| Escenarios de role-play | ~60 |
| Checkpoints | 7 |

### Esfuerzo de producción

| Cómo se produce | Minutos por lección | Primera área (720 lecciones) | Cada área nueva |
|---|---|---|---|
| A mano: escribir, revisar y generar el TTS | ~60 | ~720 h, unas 18 semanas a tiempo completo | Lo mismo |
| Generación con Claude y revisión humana (Fase 4) | ~15 | ~180 h | ~120 h: la plantilla ya existe, solo se revisa el pack |

**Conclusión:** el contenido, no el código, es la parte más grande del plan.

- El MVP (Fase 1) se escribe a mano: solo las primeras 6 unidades de la Etapa 1, unas 36 lecciones.
- Desde la Fase 4, todo contenido nuevo pasa por plantilla → generación → validación → revisión.
- Sin ese proceso, el tramo C2 no es viable.

## 3. Consumo de IA por estudiante

Se calcula para un estudiante que completa todo el camino, suponiendo que **~60 % del tiempo efectivo es hablando**.

| Recurso | Tramo C1 | Tramo C2 | Total |
|---|---|---|---|
| Audio a transcribir (STT) | ~130 h | ~90 h | **~220 h** |
| Reportes de Free Talk (Claude) | ~273 | ~202 | **~475** |
| Correcciones cortas en lecciones (≈1.5 por lección) | ~740 | ~340 | **~1,100** + repeticiones |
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
| **B. Ruta C1:** de B1 a C1 de punta a punta | 4, 5, 6 | 8–9 | Etapas 1–5 de IT (~495 lecciones), con generación y revisión |
| **C. Ruta C2:** de C1 a C2 | 8 | 2–3 | Etapas 6–7 de IT (~225 lecciones) |
| Producción y endurecimiento | 7 | Continuo; el primer despliegue entra en el hito A | — |

- **Total de código:** unas 17–22 semanas a medio tiempo después de la Fase 0, es decir, 4–5 meses.
- **Contenido:** va en paralelo y es lo que más tiempo toma. Con generación y revisión, el tramo C1 de IT necesita ~125 h de revisión y el tramo C2, ~55 h más.
