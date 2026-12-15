# ADR 0008 — Audio de los ejercicios mientras no hay TTS ni STT

- **Estado:** Aceptado (temporal, hasta E08 y `echopath content tts`). **La grabación ya se sube** desde el [ADR 0010](0010-grabaciones-y-foto-de-perfil.md); lo demás sigue vigente.
- **Fecha:** 2026-12-09

## Contexto

El reproductor de lecciones (E05/E06) necesita dos cosas de audio:

- **Reproducir** el audio de cada ejercicio. El plan lo genera con Azure Neural TTS (`echopath content tts`).
- **Grabar** la voz del usuario. El plan la transcribe con faster-whisper o Deepgram (E08).

Ninguno de los dos proveedores está integrado todavía, y no se quiere bloquear el camino ni el reproductor mientras tanto.

## Decisión

1. **Reproducción.**
   - Si el ejercicio tiene `media.audio_url`, se usa ese archivo.
   - Si no, la web usa la voz del navegador (`speechSynthesis`) con el texto del `AudioSpec`, a la velocidad pedida.
   - Los eventos `boundary` de esa voz resaltan palabra por palabra en el shadowing.
2. **Grabación.**
   - La web graba con `MediaRecorder` y deja escuchar la propia grabación, pero **no la sube**.
   - Al API solo llegan los segundos hablados. El API los acota según el ejercicio, para que nadie infle sus horas.
3. **Calificación.** Siempre en el servidor:
   - **Dictado:** se compara palabra por palabra.
   - **Opción múltiple:** respuesta exacta.
   - **Ejercicios hablados:** por ahora se puntúan por participación (haber hablado el tiempo pedido). La respuesta lo indica con `feedback.pending_transcription = true`.
4. **El texto de los audios llega al cliente,** porque la voz del navegador lo necesita.
   - Las respuestas que no se oyen sí se quitan: `answer_index`, `accept` y `expected_ideas`.
   - En el dictado, alguien curioso podría ver el texto en las herramientas del navegador. Se acepta, porque solo se engaña a sí mismo y no afecta a nadie más.

## Consecuencias

- El reproductor funciona hoy en Chrome, Edge y Safari. Las voces varían según el sistema operativo.
- Con E08:
  - La grabación se sube a S3 con URL prefirmada y se transcribe.
  - Los evaluadores hablados pasan a usar la transcripción.
  - `pending_transcription` desaparece.
- Con `content tts`, los audios tendrán `audio_url` y marcas de tiempo por palabra. El texto del dictado deja de enviarse.
