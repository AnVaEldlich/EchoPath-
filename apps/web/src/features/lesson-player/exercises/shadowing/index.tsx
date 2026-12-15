"use client";

import { useState } from "react";
import { z } from "zod";

import { usePlayer } from "@/lib/audio/use-player";
import { useRecorder } from "@/lib/audio/use-recorder";
import { cn } from "@/lib/utils";

import { AudioControls } from "../../components/audio-controls";
import { RecorderPanel } from "../../components/recorder-panel";
import { SpokenText } from "../../components/spoken-text";
import { Instruction } from "../instruction";
import { type ExerciseProps, audioSpec, audioUrl, defineExercise } from "../types";

const schema = z.object({
  audio: audioSpec,
  modes: z.array(z.enum(["with_text", "without_text"])).default(["with_text"]),
  speeds: z.array(z.number()).default([1]),
});
type Payload = z.infer<typeof schema>;

function Shadowing({ exercise, payload, checked, onDraft, onListened }: ExerciseProps<Payload>) {
  const player = usePlayer({ onListened });
  const recorder = useRecorder({ onRecorded: (seconds, recording) => onDraft({ answer: {}, speakingSeconds: seconds, recording }) });
  const [speed, setSpeed] = useState(payload.speeds[0] ?? 1);
  const [withText, setWithText] = useState(payload.modes[0] !== "without_text");
  const source = { ...payload.audio, url: audioUrl(exercise) };

  return (
    <div className="flex flex-col gap-8">
      <div>
        <Instruction>Speak along with the audio</Instruction>
        <p className="mt-1 text-muted-foreground">Start recording: the audio plays and you say it at the same time.</p>
      </div>

      <div className="flex flex-wrap items-center justify-center gap-2" role="group" aria-label="Speed">
        {payload.speeds.map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={speed === value}
            onClick={() => setSpeed(value)}
            className={cn(
              "h-12 min-w-16 rounded-2xl border-2 px-3 font-extrabold",
              speed === value ? "border-primary bg-primary/10 text-primary" : "bg-card",
            )}
          >
            {value}×
          </button>
        ))}
        {payload.modes.length > 1 ? (
          <button
            type="button"
            aria-pressed={!withText}
            onClick={() => setWithText((value) => !value)}
            className="h-12 rounded-2xl border-2 bg-card px-4 font-bold"
          >
            {withText ? "Hide text" : "Show text"}
          </button>
        ) : null}
      </div>

      <div className="rounded-3xl border-2 bg-card p-5">
        {withText || checked ? (
          <SpokenText text={payload.audio.text} activeIndex={player.wordIndex} className="text-center text-xl" />
        ) : (
          <p className="text-center font-bold text-muted-foreground">Text hidden: follow the voice.</p>
        )}
      </div>

      <AudioControls player={player} audio={payload.audio} url={source.url} showText={false} />
      <RecorderPanel
        recorder={recorder}
        locked={checked}
        onStarted={() => player.play(source, speed)}
        onReset={() => onDraft(null)}
      />
    </div>
  );
}

export const shadowing = defineExercise({ schema, Component: Shadowing, isSpoken: () => true });
