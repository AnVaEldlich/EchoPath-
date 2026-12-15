"use client";

import { Check, Loader2, Mic, MicOff, Play, RotateCcw, Square } from "lucide-react";
import { useRef } from "react";

import type { Recorder } from "@/lib/audio/use-recorder";
import { cn } from "@/lib/utils";

export function clock(seconds: number) {
  const whole = Math.floor(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

type RecorderPanelProps = {
  recorder: Recorder;
  /** Seconds the learner should aim for (speak prompts). */
  targetSeconds?: number;
  locked: boolean;
  /** Runs right after recording starts (shadowing plays the audio then). */
  onStarted?: () => void;
  onReset?: () => void;
};

/** Microphone with its state always visible: ready, recording (live wave + time), done, or why not. */
export function RecorderPanel({ recorder, targetSeconds, locked, onStarted, onReset }: RecorderPanelProps) {
  const playback = useRef<HTMLAudioElement>(null);
  const { status, seconds, levels } = recorder;

  const start = async () => {
    if (await recorder.start()) onStarted?.();
  };
  const again = () => {
    recorder.reset();
    onReset?.();
  };

  let message: string;
  switch (status) {
    case "requesting":
      message = "Waiting for microphone permission…";
      break;
    case "recording":
      message = targetSeconds && seconds < targetSeconds ? `Keep going: aim for ${clock(targetSeconds)}` : "Recording… tap to stop";
      break;
    case "recorded":
      message = `Recorded ${clock(seconds)}`;
      break;
    case "denied":
      message = "Microphone blocked. Allow it from the icon next to the address bar, then try again.";
      break;
    case "unsupported":
      message = "This browser can't record audio. Try Chrome, Edge or Safari.";
      break;
    case "error":
      message = "We couldn't start the microphone. Check that one is connected.";
      break;
    default:
      message = targetSeconds ? `Tap to record · aim for ${clock(targetSeconds)}` : "Tap to record";
  }

  const recording = status === "recording";
  const blocked = status === "denied" || status === "unsupported" || status === "error";

  return (
    <div className="flex flex-col items-center gap-3">
      {status === "recorded" ? (
        <div className="flex items-center gap-3">
          <span className="grid size-16 place-items-center rounded-full bg-success text-success-foreground" aria-hidden>
            <Check className="size-8" strokeWidth={3} />
          </span>
          <button
            type="button"
            onClick={() => void playback.current?.play()}
            className="flex h-12 items-center gap-2 rounded-2xl border-2 bg-card px-4 font-bold shadow-[0_3px_0_var(--color-border)] active:translate-y-0.5"
          >
            <Play className="size-5" aria-hidden /> Listen to yourself
          </button>
          {!locked ? (
            <button
              type="button"
              onClick={again}
              className="flex h-12 items-center gap-2 rounded-2xl border-2 bg-card px-4 font-bold shadow-[0_3px_0_var(--color-border)] active:translate-y-0.5"
            >
              <RotateCcw className="size-5" aria-hidden /> Again
            </button>
          ) : null}
          {recorder.audioUrl ? <audio ref={playback} src={recorder.audioUrl} preload="auto" /> : null}
        </div>
      ) : (
        <div className="flex items-center gap-4">
          <button
            type="button"
            disabled={locked || status === "requesting"}
            onClick={() => (recording ? recorder.stop() : void start())}
            aria-label={recording ? "Stop recording" : "Start recording"}
            className={cn(
              "relative grid size-20 place-items-center rounded-full text-primary-foreground transition-transform outline-none focus-visible:ring-4 focus-visible:ring-ring/50 active:translate-y-1 disabled:opacity-60",
              recording ? "bg-streak shadow-[0_5px_0_var(--color-warning-shadow)]" : "bg-primary shadow-[0_5px_0_var(--color-primary-shadow)]",
            )}
          >
            {recording ? (
              <span aria-hidden className="absolute inset-0 rounded-full bg-streak/40 motion-safe:animate-ping" />
            ) : null}
            {status === "requesting" ? (
              <Loader2 className="size-8 animate-spin" aria-hidden />
            ) : recording ? (
              <Square className="relative size-8 fill-current" aria-hidden />
            ) : blocked ? (
              <MicOff className="size-9" aria-hidden />
            ) : (
              <Mic className="size-9" aria-hidden />
            )}
          </button>
          {recording ? (
            <div className="flex items-center gap-3">
              <div className="flex h-12 items-center gap-0.5" aria-hidden>
                {levels.map((level, index) => (
                  <span
                    key={index}
                    className="w-1 rounded-full bg-streak"
                    style={{ height: `${Math.max(8, level * 100)}%` }}
                  />
                ))}
              </div>
              <span className="w-12 font-mono text-lg font-bold tabular-nums">{clock(seconds)}</span>
            </div>
          ) : null}
        </div>
      )}
      {recording && targetSeconds ? (
        <div className="h-2 w-48 overflow-hidden rounded-full bg-muted" aria-hidden>
          <div
            className="h-full rounded-full bg-success transition-[width]"
            style={{ width: `${Math.min(100, (seconds / targetSeconds) * 100)}%` }}
          />
        </div>
      ) : null}
      <p role="status" className={cn("max-w-xs text-center text-sm font-bold", blocked ? "text-warning-foreground" : "text-muted-foreground")}>
        {message}
      </p>
    </div>
  );
}
