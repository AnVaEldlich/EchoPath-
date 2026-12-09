"use client";

import { useState } from "react";
import { z } from "zod";

import { usePlayer } from "@/lib/audio/use-player";

import { AudioControls } from "../../components/audio-controls";
import { Instruction } from "../instruction";
import { type ExerciseProps, audioSpec, audioUrl, defineExercise } from "../types";

const schema = z.object({ audio: audioSpec });
type Payload = z.infer<typeof schema>;

function Dictation({ exercise, payload, checked, onDraft, onListened }: ExerciseProps<Payload>) {
  const player = usePlayer({ onListened });
  const [text, setText] = useState("");

  return (
    <div className="flex flex-col gap-8">
      <Instruction>Type what you hear</Instruction>
      <AudioControls player={player} audio={payload.audio} url={audioUrl(exercise)} showText={checked} />
      <textarea
        value={text}
        readOnly={checked}
        onChange={(event) => {
          setText(event.target.value);
          const typed = event.target.value.trim();
          onDraft(typed ? { answer: { text: typed }, speakingSeconds: 0 } : null);
        }}
        rows={3}
        maxLength={1000}
        aria-label="What you heard"
        placeholder="Type in English"
        autoCapitalize="sentences"
        spellCheck={false}
        className="w-full resize-none rounded-2xl border-2 bg-muted/50 p-4 text-lg font-bold outline-none focus-visible:border-primary focus-visible:ring-3 focus-visible:ring-ring/50"
      />
    </div>
  );
}

export const dictation = defineExercise({ schema, Component: Dictation, isSpoken: () => false });
