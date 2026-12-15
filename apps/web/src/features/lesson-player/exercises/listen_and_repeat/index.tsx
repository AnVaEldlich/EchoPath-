"use client";

import { useState } from "react";
import { z } from "zod";

import { usePlayer } from "@/lib/audio/use-player";
import { useRecorder } from "@/lib/audio/use-recorder";

import { AudioControls } from "../../components/audio-controls";
import { RecorderPanel } from "../../components/recorder-panel";
import { Instruction } from "../instruction";
import { type ExerciseProps, audioSpec, audioUrl, defineExercise } from "../types";

const schema = z.object({ audio: audioSpec, show_text: z.boolean().default(true) });
type Payload = z.infer<typeof schema>;

function ListenAndRepeat({ exercise, payload, checked, onDraft, onListened }: ExerciseProps<Payload>) {
  const player = usePlayer({ onListened });
  const recorder = useRecorder({ onRecorded: (seconds, recording) => onDraft({ answer: {}, speakingSeconds: seconds, recording }) });
  const [revealed, setRevealed] = useState(payload.show_text);

  return (
    <div className="flex flex-col gap-10">
      <Instruction>Listen and repeat</Instruction>
      <AudioControls player={player} audio={payload.audio} url={audioUrl(exercise)} showText={revealed || checked} />
      {!revealed && !checked ? (
        <button type="button" onClick={() => setRevealed(true)} className="self-center text-sm font-bold text-primary underline-offset-4 hover:underline">
          Show text
        </button>
      ) : null}
      <RecorderPanel recorder={recorder} locked={checked} onReset={() => onDraft(null)} />
    </div>
  );
}

export const listenAndRepeat = defineExercise({ schema, Component: ListenAndRepeat, isSpoken: () => true });
