import { dictation } from "./dictation";
import { listenAndAnswer } from "./listen_and_answer";
import { listenAndRepeat } from "./listen_and_repeat";
import { shadowing } from "./shadowing";
import { speakPrompt } from "./speak_prompt";
import type { ReadyExercise, RegisteredExercise } from "./types";

/** One entry per exercise type (same names as the API). The player knows no concrete type. */
const REGISTRY: Record<string, RegisteredExercise> = {
  listen_and_repeat: listenAndRepeat,
  shadowing,
  dictation,
  listen_and_answer: listenAndAnswer,
  speak_prompt: speakPrompt,
};

/** The exercise ready to render, or null when its type or payload is unknown to this version. */
export function prepareExercise(type: string, payload: unknown): ReadyExercise | null {
  return REGISTRY[type]?.prepare(payload) ?? null;
}
