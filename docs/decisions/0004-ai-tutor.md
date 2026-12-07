# ADR 0004 — IA: feedback, tutor "Echo" y generación de contenido

- **Estado:** Aceptado
- **Fecha:** 2026-12-07

## Contexto

La IA cumple tres papeles: (1) analizar lo que el usuario dijo, (2) responder dudas rápidas dentro de la lección y (3) generar variantes de contenido por área.

## Decisión

- Proveedor: **Claude** a través del SDK oficial de Python `anthropic`, encapsulado en `integrations/llm/claude.py` detrás del puerto `LanguageModel`. Ningún módulo importa `anthropic` directamente.
- Modelo por defecto: **`claude-opus-5-5`**, configurable por variable de entorno por caso de uso (`LLM_MODEL_FEEDBACK`, `LLM_MODEL_TUTOR`, `LLM_MODEL_CONTENT`) para poder ajustar costo/calidad con datos.
- Se activa el **fallback del servidor** ante rechazos (`fallbacks: "default"` con la beta `server-side-fallback-2026-07-01`) y se revisa siempre `stop_reason` antes de leer el contenido.

| Uso | Forma de llamada | Notas |
|---|---|---|
| Feedback de respuesta corta | Messages API, salida estructurada (`output_config.format`), `effort: low` | Máximo 2 correcciones. |
| Reporte de Free Talk | Messages API en streaming con `get_final_message()`, salida estructurada, `effort: medium` | Transcripciones de 30 min ≈ 6–8 mil tokens; caben sin recortes. |
| Tutor Echo | Messages API en streaming → SSE al navegador, `effort: low` | Contexto inyectado en el prompt (ejercicio, nivel, área, errores recientes). |
| Generación de contenido | Message Batches (50 % más barato, no urgente) | Se valida contra el esquema antes de guardar. |

- **Prompt caching** en los prompts de sistema (estables) para bajar costo y latencia; todo lo variable va después del último punto de caché.
- Prompts versionados como archivos en `modules/<módulo>/prompts/` con pruebas de "golden outputs".

### Por qué el tutor no es un agente autónomo

El tutor responde preguntas puntuales con un contexto que ya conocemos (la lección abierta y el perfil). No necesita decidir qué herramientas usar ni trabajar en varios pasos, así que una llamada en streaming con el contexto inyectado es más simple, rápida y barata que un agente con herramientas o un agente gestionado. Si en el futuro debe actuar (crear una lección de repaso, programar práctica), se añaden herramientas definidas por nosotros con el *tool runner* del SDK.

## Límites y seguridad

- Límite diario de mensajes al tutor y de minutos de Free Talk por usuario (configurable).
- Registro de tokens de entrada/salida por llamada para medir costo por usuario.
- El texto del usuario va siempre como contenido del usuario, nunca concatenado dentro del prompt de sistema.
- La clave de API vive solo en el backend (`ANTHROPIC_API_KEY`).
