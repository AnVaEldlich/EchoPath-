import { describe, expect, it } from "vitest";

import { initialPlayerState, playerReducer } from "./player-state";

let counter = 0;
const newId = () => `id-${++counter}`;
const reduce = playerReducer(newId);
const RESULT = {
  exercise_id: "x--1",
  score: 1,
  correct: true,
  feedback: {},
  speaking_seconds: 0,
  listening_seconds: 0,
};

describe("player state", () => {
  it("keeps the attempt id when a check fails, so the retry counts once", () => {
    const start = initialPlayerState(0, newId);

    const retried = reduce(reduce(start, { type: "checking" }), { type: "failed" });

    expect(retried.attemptId).toBe(start.attemptId);
    expect(retried.phase).toBe("answering");
  });

  it("starts the next exercise clean", () => {
    let state = initialPlayerState(2, newId);
    state = reduce(state, { type: "draft", draft: { answer: { text: "hi" }, speakingSeconds: 0 } });
    state = reduce(state, { type: "listened", seconds: 4 });
    state = reduce(state, { type: "checked", result: RESULT });

    const next = reduce(state, { type: "next" });

    expect(next).toMatchObject({ index: 3, phase: "answering", draft: null, listenedSeconds: 0 });
    expect(next.attemptId).not.toBe(state.attemptId);
  });

  it("ignores answer changes after checking", () => {
    const checked = reduce(initialPlayerState(0, newId), { type: "checked", result: RESULT });

    expect(reduce(checked, { type: "draft", draft: null })).toBe(checked);
  });
});
