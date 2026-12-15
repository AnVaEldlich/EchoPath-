"use client";

import { useState } from "react";
import { z } from "zod";

import { ChoiceGroup } from "@/components/shared/choice-group";
import { usePlayer } from "@/lib/audio/use-player";
import { useRecorder } from "@/lib/audio/use-recorder";

import { AudioControls } from "../../components/audio-controls";
import { RecorderPanel } from "../../components/recorder-panel";
import { Instruction } from "../instruction";
import { type ExerciseProps, audioSpec, audioUrl, defineExercise } from "../types";

const schema = z.object({
  audio: audioSpec,
  question: z.string(),
  options: z.array(z.string()).nullish(),
  answer_mode: z.enum(["choice", "spoken"]),
});
type Payload = z.infer<typeof schema>;

function ListenAndAnswer({ exercise, payload, checked, onDraft, onListened }: ExerciseProps<Payload>) {
  const player = usePlayer({ onListened });
  const recorder = useRecorder({ onRecorded: (seconds, recording) => onDraft({ answer: {}, speakingSeconds: seconds, recording }) });
  const [choice, setChoice] = useState<number>();

  return (
    <div className="flex flex-col gap-8">
      <Instruction>Listen and answer</Instruction>
      <AudioControls player={player} audio={payload.audio} url={audioUrl(exercise)} showText={checked} />
      <p className="text-xl font-extrabold">{payload.question}</p>
      {payload.answer_mode === "choice" && payload.options ? (
        <fieldset disabled={checked} className="contents">
          <ChoiceGroup
            name={`answer-${exercise.id}`}
            legend={payload.question}
            hideLegend
            value={choice}
            onChange={(index) => {
              setChoice(index);
              onDraft({ answer: { option_index: index }, speakingSeconds: 0 });
            }}
            choices={payload.options.map((option, index) => ({ value: index, label: option }))}
          />
        </fieldset>
      ) : (
        <RecorderPanel recorder={recorder} targetSeconds={10} locked={checked} onReset={() => onDraft(null)} />
      )}
    </div>
  );
}

export const listenAndAnswer = defineExercise({
  schema,
  Component: ListenAndAnswer,
  isSpoken: (payload) => payload.answer_mode === "spoken",
});
