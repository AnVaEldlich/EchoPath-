import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import type { LearningPath, PathStage } from "../api/use-path";
import { ResetStage } from "./reset-stage";

vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

afterEach(() => {
  vi.restoreAllMocks();
});

function stage(practiceHours: number, lessonStatus: PathStage["units"][number]["lessons"][number]["status"]) {
  return {
    id: "stage-1",
    position: 1,
    title: "Foundations Boost",
    practice_hours: practiceHours,
    units: [{ lessons: [{ status: lessonStatus }] }],
  } as unknown as PathStage;
}

function mockApi(path: Partial<LearningPath>) {
  const calls: string[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const request = input as Request;
    const url = new URL(request.url).pathname;
    calls.push(`${request.method} ${url}`);
    if (url.endsWith("/reset")) return new Response(null, { status: 204 });
    return new Response(JSON.stringify({ current_stage_id: "stage-1", ...path }), {
      status: 200,
      headers: { "content-type": "application/json" },
    });
  });
  return calls;
}

describe("ResetStage", () => {
  it("warns before resetting and resets only after confirming", async () => {
    const user = userEvent.setup();
    const calls = mockApi({ stages: [stage(0.5, "completed")] });
    renderWithQuery(<ResetStage />);

    await user.click(await screen.findByText("More options"));
    await user.click(screen.getByRole("button", { name: "Reset Stage 1 progress" }));

    expect(screen.getByRole("alertdialog", { name: "Reset Stage 1: Foundations Boost?" })).toBeInTheDocument();
    expect(screen.getByText(/This can't be undone/)).toBeInTheDocument();
    expect(calls.some((call) => call.endsWith("/reset"))).toBe(false);

    await user.click(screen.getByRole("button", { name: "Reset Stage 1" }));

    await vi.waitFor(() => expect(calls).toContain("POST /api/v1/learning/stages/stage-1/reset"));
  });

  it("keeps the progress when the learner changes their mind", async () => {
    const user = userEvent.setup();
    const calls = mockApi({ stages: [stage(0.5, "in_progress")] });
    renderWithQuery(<ResetStage />);

    await user.click(await screen.findByText("More options"));
    await user.click(screen.getByRole("button", { name: "Reset Stage 1 progress" }));
    await user.click(screen.getByRole("button", { name: "Keep my progress" }));

    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(calls.some((call) => call.endsWith("/reset"))).toBe(false);
  });

  it("is not offered when the stage has nothing to reset", async () => {
    const calls = mockApi({ stages: [stage(0, "available")] });
    renderWithQuery(<ResetStage />);

    await vi.waitFor(() => expect(calls.length).toBeGreaterThan(0));
    expect(screen.queryByText("More options")).not.toBeInTheDocument();
  });
});
