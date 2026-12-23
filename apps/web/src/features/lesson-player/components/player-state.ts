import type { AttemptResult } from "../api/use-lesson";
import type { Draft } from "../exercises/types";

export type Phase = "answering" | "checking" | "feedback";

export type PlayerState = {
  index: number;
  phase: Phase;
  draft: Draft | null;
  result: AttemptResult | null;
  /** client_attempt_id of the current check; kept on failure so a retry is not counted twice. */
  attemptId: string;
  listenedSeconds: number;
  /** Back at one exercise to speak more (ADR 0013): after it, jump here (the end). */
  finishAt: number | null;
};

export type PlayerAction =
  | { type: "draft"; draft: Draft | null }
  | { type: "listened"; seconds: number }
  | { type: "checking" }
  | { type: "checked"; result: AttemptResult }
  | { type: "failed" }
  | { type: "next" }
  | { type: "redo"; index: number; total: number };

export function initialPlayerState(startIndex: number, newId: () => string): PlayerState {
  return {
    index: startIndex,
    phase: "answering",
    draft: null,
    result: null,
    attemptId: newId(),
    listenedSeconds: 0,
    finishAt: null,
  };
}

/** Lesson player flow: answer -> check (server grades) -> feedback -> next exercise. */
export function playerReducer(newId: () => string) {
  return (state: PlayerState, action: PlayerAction): PlayerState => {
    switch (action.type) {
      case "draft":
        return state.phase === "answering" ? { ...state, draft: action.draft } : state;
      case "listened":
        return { ...state, listenedSeconds: state.listenedSeconds + action.seconds };
      case "checking":
        return { ...state, phase: "checking" };
      case "checked":
        return { ...state, phase: "feedback", result: action.result };
      case "failed":
        return { ...state, phase: "answering" };
      case "next":
        return initialPlayerState(state.finishAt ?? state.index + 1, newId);
      case "redo":
        return { ...initialPlayerState(action.index, newId), finishAt: action.total };
    }
  };
}
