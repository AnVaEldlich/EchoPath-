# ADR 0003 — Pipeline de voz (grabación, transcripción, métricas)

- **Estado:** Aceptado
- **Fecha:** 2026-12-07

## Contexto

Hay dos tipos de audio: respuestas cortas en lecciones (≤ 60 s, se necesita resultado en ~2 s) y Free Talk (15–30 min, el resultado puede tardar unos minutos). El modelo de lenguaje no transcribe audio, así que se necesita un servicio de speech-to-text aparte.

## Decisión

### Captura

- `MediaRecorder` con `audio/webm;codecs=opus` (fallback `audio/mp4` en Safari), mono, 48 kHz.
- Grabaciones largas: trozos de 10 s (`timeslice`), cada trozo se guarda en IndexedDB y se sube como parte de una subida multiparte S3 con URL prefirmada. Al recargar, el cliente reanuda desde IndexedDB.
- El audio **no pasa por el API**; va directo a SeaweedFS (local, ver ADR 0005) o Cloudflare R2 (producción).

### Transcripción (puerto `SpeechToText`)

```python
class SpeechToText(Protocol):
    async def transcribe(self, audio: AudioRef, *, language: str = "en") -> Transcript: ...
    # Transcript incluye palabras con start, end y confidence
```

| Adaptador | Uso |
|---|---|
| `faster_whisper` | Desarrollo y MVP. Gratis, corre en el worker. Se ejecuta en un hilo aparte para no bloquear el event loop. |
| `deepgram` | Producción cuando la latencia o el volumen lo pidan. Rápido y con confianza por palabra. |

Se elige con `STT_PROVIDER`. Es importante **no** pedir al STT que "limpie" el texto: se quieren las muletillas y repeticiones para medir fluidez.

### Métricas propias (sin IA)

Calculadas con código determinista a partir de las palabras con tiempos: WPM, tiempo de habla vs. silencio, pausas > 2 s, muletillas (`um`, `uh`, `like`, `you know`…), repeticiones, MTLD (riqueza léxica), palabras con confianza baja (posible pronunciación).

### Análisis lingüístico

Claude recibe transcripción + métricas + nivel + área y devuelve un JSON con **salida estructurada** (correcciones, mejoras de vocabulario, rúbrica, focos). Ver ADR 0004.

### TTS y pronunciación

- Audios de lecciones generados **en tiempo de contenido** con Azure Neural TTS, guardados en almacenamiento junto con las marcas de tiempo por palabra (para el karaoke del shadowing). Se mezclan voces y acentos (US, UK, AU, IN) desde la etapa 3.
- Evaluación de pronunciación con Azure Pronunciation Assessment en ejercicios cortos (fase 5), detrás del puerto `PronunciationAssessor`.

## Consecuencias

- Cambiar de proveedor de STT/TTS no toca los módulos de dominio.
- Retención de audio configurable (`AUDIO_RETENTION_DAYS`, 30 por defecto); las transcripciones se conservan.
