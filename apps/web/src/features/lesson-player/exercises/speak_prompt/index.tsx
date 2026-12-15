"use client";

import { z } from "zod";

import { useRecorder } from "@/lib/audio/use-recorder";

import { RecorderPanel } from "../../components/recorder-panel";
import { Instruction } from "../instruction";
import { type ExerciseProps, defineExercise } from "../types";

const schema = z.object({
  prompt: z.string(),
  min_seconds: z.number().default(30),
  max_seconds: z.number().default(90),
  target_language: z.array(z.string()).default([]),
});
type Payload = z.infer<typeof schema>;

function SpeakPrompt({ payload, checked, onDraft }: ExerciseProps<Payload>) {
  const recorder = useRecorder({
    maxSeconds: payload.max_seconds,
    onRecorded: (seconds, recording) => onDraft({ answer: {}, speakingSeconds: seconds, recording }),
  });

  return (
    <div className="flex flex-col gap-8">
      <Instruction>Answer out loud</Instruction>
      <p className="rounded-3xl border-2 bg-card p-5 text-xl font-extrabold">{payload.prompt}</p>
      {payload.target_language.length > 0 ? (
        <div>
          <h2 className="mb-2 text-sm font-bold tracking-wide text-muted-foreground uppercase">Useful phrases</h2>
          <ul className="flex flex-wrap gap-2">
            {payload.target_language.map((phrase) => (
              <li key={phrase} className="rounded-xl bg-secondary px-3 py-2 font-bold text-secondary-foreground">
                {phrase}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      <RecorderPanel
        recorder={recorder}
        targetSeconds={payload.min_seconds}
        locked={checked}
        onReset={() => onDraft(null)}
      />
    </div>
  );
}

export const speakPrompt = defineExercise({ schema, Component: SpeakPrompt, isSpoken: () => true });
