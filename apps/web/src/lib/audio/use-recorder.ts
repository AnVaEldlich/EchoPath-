"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export type RecorderStatus =
  | "idle"
  | "requesting"
  | "recording"
  | "recorded"
  | "denied"
  | "unsupported"
  | "error";

const BARS = 24;
const SILENT = Array<number>(BARS).fill(0);

type Live = {
  recorder: MediaRecorder;
  stream: MediaStream;
  context: AudioContext;
  frame: number;
  timer: number;
};

type Options = {
  /** Stops by itself after this many seconds. */
  maxSeconds?: number;
  /** Called with the length and the audio of each finished recording. */
  onRecorded?: (seconds: number, audio: Blob) => void;
};

/**
 * Records the microphone. The learner can listen to the take right away; the lesson player
 * saves the final take to their profile when they check the answer (ADR 0010).
 */
export function useRecorder({ maxSeconds, onRecorded }: Options = {}) {
  const [status, setStatus] = useState<RecorderStatus>("idle");
  const [seconds, setSeconds] = useState(0);
  const [levels, setLevels] = useState<number[]>(SILENT);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const live = useRef<Live | null>(null);
  const urlRef = useRef<string | null>(null);
  const onRecordedRef = useRef(onRecorded);

  useEffect(() => {
    onRecordedRef.current = onRecorded;
  });

  const release = useCallback(() => {
    const current = live.current;
    if (!current) return;
    live.current = null;
    cancelAnimationFrame(current.frame);
    window.clearInterval(current.timer);
    current.stream.getTracks().forEach((track) => track.stop());
    void current.context.close();
  }, []);

  const clearRecording = useCallback(() => {
    if (urlRef.current) URL.revokeObjectURL(urlRef.current);
    urlRef.current = null;
    setAudioUrl(null);
  }, []);

  const stop = useCallback(() => {
    const recorder = live.current?.recorder;
    if (recorder && recorder.state !== "inactive") recorder.stop();
  }, []);

  /** Resolves to true once recording has started. */
  const start = useCallback(async (): Promise<boolean> => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setStatus("unsupported");
      return false;
    }
    clearRecording();
    setStatus("requesting");
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (error) {
      const denied =
        error instanceof DOMException && ["NotAllowedError", "SecurityError"].includes(error.name);
      setStatus(denied ? "denied" : "error");
      return false;
    }

    const recorder = new MediaRecorder(stream);
    const chunks: Blob[] = [];
    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) chunks.push(event.data);
    };
    const context = new AudioContext();
    const analyser = context.createAnalyser();
    analyser.fftSize = 256;
    context.createMediaStreamSource(stream).connect(analyser);
    const samples = new Uint8Array(analyser.fftSize);
    const startedAt = performance.now();
    let lastBar = 0;

    const draw = (now: number) => {
      const current = live.current;
      if (!current) return;
      if (now - lastBar > 80) {
        lastBar = now;
        analyser.getByteTimeDomainData(samples);
        let peak = 0;
        for (const sample of samples) peak = Math.max(peak, Math.abs(sample - 128) / 128);
        setLevels((previous) => [...previous.slice(1), Math.min(1, peak * 2.5)]);
      }
      current.frame = requestAnimationFrame(draw);
    };
    const timer = window.setInterval(() => {
      const elapsed = (performance.now() - startedAt) / 1000;
      setSeconds(elapsed);
      if (maxSeconds && elapsed >= maxSeconds) stop();
    }, 200);

    recorder.onstop = () => {
      const elapsed = (performance.now() - startedAt) / 1000;
      release();
      const audio = new Blob(chunks, { type: recorder.mimeType });
      const url = URL.createObjectURL(audio);
      urlRef.current = url;
      setAudioUrl(url);
      setSeconds(elapsed);
      setLevels(SILENT);
      setStatus("recorded");
      onRecordedRef.current?.(elapsed, audio);
    };

    live.current = { recorder, stream, context, frame: 0, timer };
    recorder.start();
    live.current.frame = requestAnimationFrame(draw);
    setSeconds(0);
    setStatus("recording");
    return true;
  }, [clearRecording, maxSeconds, release, stop]);

  const reset = useCallback(() => {
    const current = live.current;
    if (current) {
      current.recorder.onstop = null;
      if (current.recorder.state !== "inactive") current.recorder.stop();
      release();
    }
    clearRecording();
    setSeconds(0);
    setLevels(SILENT);
    setStatus("idle");
  }, [clearRecording, release]);

  useEffect(
    () => () => {
      const current = live.current;
      if (current) {
        current.recorder.onstop = null;
        if (current.recorder.state !== "inactive") current.recorder.stop();
      }
      release();
      if (urlRef.current) URL.revokeObjectURL(urlRef.current);
    },
    [release],
  );

  return { status, seconds, levels, audioUrl, start, stop, reset };
}

export type Recorder = ReturnType<typeof useRecorder>;
