import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import type { Placement, PlacementResult } from "../api/use-placement";
import { PlacementTest } from "./placement-test";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }) }));

afterEach(() => {
  vi.restoreAllMocks();
});

const STAGE_3 = { id: "stage-3", position: 3, level: "B2", title: "Professional Conversations" };

function completed(result: Partial<PlacementResult>): Placement {
  return {
    id: "0193a7f0-0000-7000-8000-000000000000",
    status: "completed",
    listening: [],
    speaking: [],
    answered: [],
    listening_done: true,
    result: {
      level: "B2",
      admitted: true,
      provisional: true,
      start_stage: STAGE_3,
      target_level: null,
      retake_after: null,
      can_retake: false,
      ...result,
    },
    can_start_new: false,
    new_test_from: "2027-01-13T15:00:00Z",
  };
}

function mockPlacement(body: unknown, status = 200) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async () =>
    new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } }),
  );
}

describe("PlacementTest", () => {
  it("offers to start or skip before the first test", async () => {
    mockPlacement({ error: { code: "placement_not_found", message: "Not started.", details: {} } }, 404);
    renderWithQuery(<PlacementTest alreadyPlaced={false} />);

    expect(await screen.findByRole("heading", { name: "Find your starting point" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Start the test" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Skip and start at Stage 1" })).toBeEnabled();
  });

  it("shows the starting stage and that the result is provisional", async () => {
    mockPlacement(completed({}));
    renderWithQuery(<PlacementTest alreadyPlaced={false} />);

    expect(await screen.findByRole("heading", { name: "You start at Stage 3" })).toBeInTheDocument();
    expect(screen.getByText("B2 · Professional Conversations")).toBeInTheDocument();
    expect(screen.getByText(/first estimate from your listening/)).toBeInTheDocument();
  });

  it("tells a learner below B1 when to come back", async () => {
    mockPlacement(
      completed({
        level: "A2",
        admitted: false,
        start_stage: null,
        retake_after: "2027-01-13T15:00:00Z",
      }),
    );
    renderWithQuery(<PlacementTest alreadyPlaced={false} />);

    expect(await screen.findByRole("heading", { name: "Let's build up to B1 first" })).toBeInTheDocument();
    expect(screen.getByText(/take the test again on/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Take the test again" })).not.toBeInTheDocument();
  });

  it("lets a learner who skipped take the test, without skipping again", async () => {
    mockPlacement({ ...completed({}), status: "skipped", result: null, can_start_new: true, new_test_from: null });
    renderWithQuery(<PlacementTest alreadyPlaced startStage={1} />);

    expect(await screen.findByRole("heading", { name: "Check your starting point" })).toBeInTheDocument();
    expect(screen.getByText(/only move you forward/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Start the test" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Not now" })).toBeEnabled();
    expect(screen.queryByRole("button", { name: /Skip/ })).not.toBeInTheDocument();
  });
});
