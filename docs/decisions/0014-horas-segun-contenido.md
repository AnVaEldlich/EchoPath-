# ADR 0014 — La meta de horas no se baja; la exigencia para abrir etapa sigue al contenido

- **Estado:** Aceptado (ajusta el punto 1 del [ADR 0013](0013-horas-y-habla-obligatorias.md)). Las cifras de la meta (220 h y 150 h) las reemplaza el [ADR 0016](0016-meta-de-horas-450-y-307.md): 450 h y 307 h.
- **Fecha:** 2026-12-15

## Contexto

El ADR 0013 exige las horas de una etapa (`target_hours`) para abrir la siguiente. La Etapa 1 pide 25 h, pero solo existen 6 de sus 75 lecciones y todavía no hay Free Talk. Una pasada por lección daba 1–3 min de práctica efectiva. Llegar a la Etapa 2 exigía unas 300 pasadas.

Las metas en sí están bien sustentadas. Cambridge University Press (2018, *How long does it take to learn a foreign language?*) estima, para adultos en buen contexto, 380–560 horas de aprendizaje guiado de B1 a C1 y 300–400 de C1 a C2, sumando las cuatro habilidades y contando clase más estudio guiado. Advierte que son cifras orientativas, no validadas empíricamente. No hay una cifra investigada **solo de habla**. La mitad oral de esos rangos es 190–280 h de B1 a C1 y 150–200 h de C1 a C2. Las nuestras, 220 h y 150 h, cuentan solo minutos activos hablando y escuchando, y caen dentro.

## Decisión

1. **La meta no se baja.** `target_hours` de cada etapa sigue siendo la meta investigada. La meta del alumno es la suma desde su etapa de ubicación hasta el final del nivel que eligió: de B1 a C1, 220 h; de B1 a C2, 370 h. `GET /learning/path` la devuelve en `goal`, con las horas hechas y cuántas fueron hablando, y la web la muestra en el camino y en el perfil.
2. **La exigencia para abrir la siguiente etapa sigue al contenido** (`unlock_hours`):
   - `target_hours × (0.6 × min(1, lecciones publicadas / planned_lessons) + 0.4 × Free Talk disponible)`.
   - El 60 % es lo que la metodología asigna a lecciones nuevas y su repaso; el 40 %, a Free Talk.
   - Hoy la Etapa 1 pide 1.2 h. Con todo el contenido y Free Talk vuelve a pedir la meta completa.
   - Una etapa cuenta como `completed` con todas sus lecciones hechas y su `unlock_hours` cumplido.
3. **Lecciones densas.** El dimensionamiento supone unos 6 min de práctica efectiva por pasada en las etapas 1–2. Las 6 lecciones de la Etapa 1 suman un shadowing largo y una respuesta libre de 60–120 s; el *Speak up* pide 2 minutos.
   - Una pasada normal da ahora unos 4.5–8 min, y 2–3 pasadas por lección cubren su parte.
   - Las lecciones nuevas deben mantener esa densidad: al menos unos 100 s de habla exigida, o 2 min en un *Speak up*.

## Consecuencias

- Crear lecciones no baja la carga por lección: cada una suma su parte a la exigencia. Lo que evita repetir la misma lección muchas veces es que cada lección sea densa.
- Cuando exista Free Talk se activa su 40 % (`FREE_TALK_AVAILABLE` en `learning/service.py`). La exigencia sube sin tocar el contenido.
- Las lecciones nuevas son más largas: `estimated_minutes` sube de 6–8 a 9–10, y eso cambia cuánto aporta cada lección a la meta diaria.
- Las metas se recalibran con datos de la beta: horas reales hasta aprobar cada checkpoint (Fase 5).
