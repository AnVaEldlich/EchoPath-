import { type ComponentType, createElement, type ReactElement } from "react";
import { z } from "zod";

import type { Exercise } from "../api/use-lesson";

/** What an exercise hands to the player once the learner has answered. */
export type Draft = {
  answer: Record<string, unknown>;
  speakingSeconds: number;
  /** The learner's take. Spoken exercises include it so the player can save it to the profile. */
  recording?: Blob;
};

export type ExerciseProps<P> = {
  exercise: Exercise;
  payload: P;
  /** True once the answer was checked: inputs lock and hidden text can be shown. */
  checked: boolean;
  onDraft: (draft: Draft | null) => void;
  onListened: (seconds: number) => void;
};

export type ExerciseDefinition<P> = {
  schema: z.ZodType<P>;
  Component: ComponentType<ExerciseProps<P>>;
  /** Spoken exercises offer "Can't speak now", which sends `{ skipped: true }`. */
  isSpoken: (payload: P) => boolean;
};

export const audioSpec = z.object({ text: z.string(), voice: z.string() });
export type AudioSpec = z.infer<typeof audioSpec>;

/** The recorded file for an exercise, once `content tts` generates it (ADR 0008). */
export function audioUrl(exercise: Exercise) {
  const url = exercise.media.audio_url;
  return typeof url === "string" ? url : null;
}

export type BaseProps = Omit<ExerciseProps<unknown>, "payload">;

/** An exercise whose payload passed validation, ready to render. */
export type ReadyExercise = { spoken: boolean; render: (props: BaseProps) => ReactElement };

/** A registry entry: validates an untyped payload from the API and binds it to its component. */
export type RegisteredExercise = { prepare: (payload: unknown) => ReadyExercise | null };

export function defineExercise<P>({ schema, Component, isSpoken }: ExerciseDefinition<P>): RegisteredExercise {
  return {
    prepare(raw) {
      const parsed = schema.safeParse(raw);
      if (!parsed.success) return null;
      const payload = parsed.data;
      return {
        spoken: isSpoken(payload),
        render: (props) => createElement(Component, { ...props, payload }),
      };
    },
  };
}
