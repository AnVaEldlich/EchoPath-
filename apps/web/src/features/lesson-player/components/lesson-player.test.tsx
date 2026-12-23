import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import type { Lesson } from "../api/use-lesson";
import { LessonPlayer } from "./lesson-player";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn() }) }));

afterEach(() => {
  vi.restoreAllMocks();
});

const AUDIO = { text: "No blockers for now.", voice: "en-US-AvaNeural" };

function lesson(overrides: Partial<Lesson> = {}): Lesson {
  return {
    id: "s1-demo",
    title: "Demo",
    kind: "regular",
    estimated_minutes: 5,
    xp_reward: 15,
    unit_title: "Unit",
    stage_title: "Stage",
    status: "available",
    start_index: 0,
    min_speaking_seconds: 20,
    spoken_seconds: 0,
    exercises: [
      { id: "s1-demo--1", position: 1, type: "dictation", payload: { audio: AUDIO }, media: {} },
      {
        id: "s1-demo--2",
        position: 2,
        type: "speak_prompt",
        payload: { prompt: "Talk about your day", min_seconds: 20, max_seconds: 60, target_language: [] },
        media: {},
      },
    ],
    ...overrides,
  };
}

function json(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

function mockApi(routes: Record<string, (body: unknown) => Response>) {
  const calls: { url: string; body: unknown }[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const request = input as Request;
    const url = new URL(request.url).pathname;
    const text = request.method === "GET" ? "" : await request.text();
    const body = text ? JSON.parse(text) : undefined;
    calls.push({ url, body });
    const handler = Object.entries(routes).find(([path]) => url.endsWith(path))?.[1];
    return handler ? handler(body) : json(404, { error: { code: "not_found", message: "?" } });
  });
  return calls;
}

describe("LessonPlayer", () => {
  it("checks an answer on the server and shows the correction", async () => {
    const user = userEvent.setup();
    const calls = mockApi({
      "/lessons/s1-demo": () => json(200, lesson()),
      "/attempts": () =>
        json(200, {
          exercise_id: "s1-demo--1",
          score: 0.75,
          correct: false,
          feedback: { message: "Almost! Check the highlighted words.", expected: "No blockers for now." },
          speaking_seconds: 0,
          listening_seconds: 0,
        }),
    });
    renderWithQuery(<LessonPlayer lessonId="s1-demo" />);

    const check = await screen.findByRole("button", { name: "Check" });
    expect(check).toBeDisabled();
    await user.type(screen.getByRole("textbox", { name: "What you heard" }), "no blocker for now");
    await user.click(check);

    expect(await screen.findByText("Almost there")).toBeInTheDocument();
    expect(screen.getByText("Correct answer:")).toBeInTheDocument();
    const attempt = calls.find((call) => call.url.endsWith("/attempts"));
    expect(attempt?.body).toMatchObject({ exercise_id: "s1-demo--1", answer: { text: "no blocker for now" } });
  });

  it("lets the learner skip a spoken exercise", async () => {
    const user = userEvent.setup();
    const calls = mockApi({
      "/lessons/s1-demo": () => json(200, lesson({ start_index: 1, status: "in_progress" })),
      "/attempts": () =>
        json(200, {
          exercise_id: "s1-demo--2",
          score: 0,
          correct: false,
          feedback: { message: "Skipped.", skipped: true },
          speaking_seconds: 0,
          listening_seconds: 0,
        }),
    });
    renderWithQuery(<LessonPlayer lessonId="s1-demo" />);

    await user.click(await screen.findByRole("button", { name: "Can't speak now" }));

    expect(await screen.findByText("Skipped for now")).toBeInTheDocument();
    expect(calls.find((call) => call.url.endsWith("/attempts"))?.body).toMatchObject({
      answer: { skipped: true },
      speaking_seconds: 0,
    });
  });

  it("finishes the lesson after the last exercise", async () => {
    const user = userEvent.setup();
    mockApi({
      "/lessons/s1-demo": () => json(200, lesson({ start_index: 1, status: "in_progress" })),
      "/attempts": () =>
        json(200, {
          exercise_id: "s1-demo--2",
          score: 0,
          correct: false,
          feedback: { skipped: true },
          speaking_seconds: 0,
          listening_seconds: 0,
        }),
      "/lessons/s1-demo/complete": () =>
        json(200, {
          lesson_id: "s1-demo",
          score: 0.5,
          first_completion: true,
          xp_reward: 15,
          speaking_seconds: 30,
          listening_seconds: 12,
          next_lesson_id: "s1-next",
        }),
    });
    renderWithQuery(<LessonPlayer lessonId="s1-demo" />);

    await user.click(await screen.findByRole("button", { name: "Can't speak now" }));
    await user.click(await screen.findByRole("button", { name: "Finish" }));

    expect(await screen.findByRole("heading", { name: "Lesson complete!" })).toBeInTheDocument();
    expect(screen.getByText("50%")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Next lesson" })).toHaveAttribute("href", "/lesson/s1-next");
  });

  it("asks for more speaking before finishing, then goes back to speak", async () => {
    const user = userEvent.setup();
    mockApi({
      "/lessons/s1-demo": () => json(200, lesson({ start_index: 1, status: "in_progress" })),
      "/attempts": () =>
        json(200, {
          exercise_id: "s1-demo--2",
          score: 0,
          correct: false,
          feedback: { skipped: true },
          speaking_seconds: 0,
          listening_seconds: 0,
        }),
      "/lessons/s1-demo/complete": () =>
        json(400, {
          error: {
            code: "not_enough_speaking",
            message: "Speak a little more to finish this lesson.",
            details: { required_seconds: 20, spoken_seconds: 0 },
          },
        }),
    });
    renderWithQuery(<LessonPlayer lessonId="s1-demo" />);

    expect(await screen.findByText("Speak at least 20 s · 0 s so far")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Can't speak now" }));
    await user.click(await screen.findByRole("button", { name: "Finish" }));

    expect(await screen.findByText("Speak a little more to finish")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Speak again" }));

    expect(await screen.findByText("Talk about your day")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Can't speak now" })).toBeEnabled();
  });

  it("explains when the lesson is locked", async () => {
    mockApi({
      "/lessons/s1-demo": () => json(403, { error: { code: "lesson_locked", message: "Locked" } }),
    });
    renderWithQuery(<LessonPlayer lessonId="s1-demo" />);

    expect(await screen.findByText("This lesson is still locked.")).toBeInTheDocument();
  });
});
