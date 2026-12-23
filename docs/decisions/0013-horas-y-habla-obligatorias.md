# ADR 0013 — Horas de etapa y habla mínima obligatorias

- **Estado:** Aceptado. El [ADR 0014](0014-horas-segun-contenido.md) cambia cuántas horas se exigen para abrir etapa (punto 1).
- **Fecha:** 2026-12-15

## Contexto

La metodología pide dos cosas para pasar de etapa: cumplir las horas de práctica de la etapa y aprobar el checkpoint. Ambas estaban agendadas para la Fase 5. Hasta ahora el camino era una línea continua: al terminar la última lección de una etapa se abría la siguiente, sin mirar las horas.

Además, una lección se podía terminar sin hablar nada, porque los ejercicios hablados tienen el botón "Can't speak now". En un producto de speaking eso no tiene sentido.

## Decisión

1. **Horas de la etapa.**
   - La primera lección de una etapa se abre solo cuando la etapa anterior tiene sus horas (`target_hours` de `stage.yaml`). Las horas son la práctica efectiva de siempre: segundos hablando más segundos de audio del ejercicio, con el tope de cada ejercicio por pasada.
   - Las etapas por debajo de la etapa de ubicación siguen abiertas, y la etapa de ubicación no pide horas de las anteriores.
   - Una etapa cuenta como `completed` cuando están hechas todas sus lecciones **y** sus horas.
   - Si todas las lecciones abiertas están hechas pero faltan horas, `GET /learning/path` devuelve `practice_more: true` y propone repetir una lección de la etapa: la de peor puntaje y, a igual puntaje, la que se hizo hace más tiempo.
   - El checkpoint sigue en la Fase 5.
2. **Habla mínima por lección.**
   - Cada tipo de ejercicio hablado define cuánto hay que hablar para la nota completa (`required_speaking_seconds` en su evaluador). Una lección pide en cada pasada la suma de los de sus ejercicios.
   - `POST /learning/lessons/{id}/complete` responde 400 `not_enough_speaking` si falta, con `required_seconds` y `spoken_seconds`. Repetir un ejercicio hablado suma tiempo, hasta su tope.
   - Toda lección del contenido necesita al menos un ejercicio hablado: `echopath content validate` lo comprueba.
   - "Can't speak now" sigue existiendo: deja avanzar al siguiente ejercicio, pero la lección no se cierra hasta hablar lo pedido.

## Consecuencias

- *(Resuelto en el ADR 0014.)* Hoy la Etapa 1 tiene 6 lecciones y pide 25 h. Mientras no haya más lecciones, ni Free Talk (Fase 2), llegar a la Etapa 2 exige repetir mucho las mismas lecciones. Al crecer el contenido (36 lecciones en la Etapa 1) y llegar el Free Talk, las horas salen solas. Las metas de horas se recalibran con datos de la beta.
- Los segundos de habla los reporta el navegador (ADR 0008). Los topes por ejercicio limitan el abuso; con la transcripción (Fase 2) el API medirá el habla con el audio.
- El progreso ya hecho no se pierde: una lección empezada o terminada en una etapa que ahora pide horas sigue abierta.
