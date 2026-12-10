import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import type { GamificationSummary } from "../api/use-summary";
import { DailyGoalCard } from "./daily-goal-card";
import { StreakBadge } from "./streak-badge";

afterEach(() => {
  vi.restoreAllMocks();
});

const DATES = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"];

function summary(overrides: Partial<GamificationSummary> = {}): GamificationSummary {
  return {
    total_xp: 40,
    total_practice_hours: 0.5,
    today: {
      date: "2026-12-07",
      xp: 0,
      practice_minutes: 0,
      goal_minutes: 20,
      goal_met: false,
      lessons_completed: 0,
      speaking_minutes: 0,
      listening_minutes: 0,
    },
    streak: { current: 3, longest: 3, freezes_available: 1, active_today: false, at_risk: true },
    week: DATES.map((date, index) => ({
      date,
      active: index >= 3 && index < 6 && index !== 4,
      frozen: index === 4,
      goal_met: false,
    })),
    ...overrides,
  };
}

function mockSummary(data: GamificationSummary) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async () =>
    new Response(JSON.stringify(data), { status: 200, headers: { "content-type": "application/json" } }),
  );
}

describe("DailyGoalCard", () => {
  it("warns when the streak needs practice today", async () => {
    mockSummary(summary());
    renderWithQuery(<DailyGoalCard />);

    expect(await screen.findByText("Finish a lesson today to keep your 3-day streak.")).toBeInTheDocument();
    expect(screen.getByText("0 of 20 min today · 0 XP")).toBeInTheDocument();
  });

  it("labels each day of the week for screen readers", async () => {
    mockSummary(summary());
    renderWithQuery(<DailyGoalCard />);

    expect(await screen.findByLabelText("Saturday: covered by a streak freeze")).toBeInTheDocument();
    expect(screen.getByLabelText("Friday: practised")).toBeInTheDocument();
    expect(screen.getByLabelText("Monday: no practice")).toBeInTheDocument();
  });

  it("celebrates a reached goal", async () => {
    const base = summary();
    mockSummary(
      summary({
        today: { ...base.today, practice_minutes: 24, goal_met: true, xp: 30 },
        streak: { ...base.streak, active_today: true, at_risk: false, current: 4 },
      }),
    );
    renderWithQuery(<DailyGoalCard />);

    expect(await screen.findByRole("heading", { name: "Daily goal reached!" })).toBeInTheDocument();
    expect(screen.queryByText(/keep your/)).not.toBeInTheDocument();
  });
});

describe("StreakBadge", () => {
  it("reads the streak and the risk aloud", async () => {
    mockSummary(summary());
    renderWithQuery(<StreakBadge />);

    expect(await screen.findByLabelText("Day streak: 3, practise today to keep it")).toBeInTheDocument();
  });
});
