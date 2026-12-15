import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { LessonResult } from "../api/use-lesson";
import { LessonSummary } from "./lesson-summary";

function result(overrides: Partial<LessonResult> = {}): LessonResult {
  return {
    lesson_id: "s1-demo",
    score: 0.9,
    first_completion: true,
    xp_reward: 15,
    speaking_seconds: 30,
    listening_seconds: 60,
    next_lesson_id: "s1-next",
    daily_goal_reached: false,
    ...overrides,
  };
}

describe("LessonSummary", () => {
  it("congratulates the learner on the lesson that reaches the daily goal", () => {
    render(<LessonSummary result={result({ daily_goal_reached: true })} />);

    expect(screen.getByRole("status")).toHaveTextContent("Daily goal reached!");
    expect(screen.getByRole("heading", { name: "Lesson complete!" })).toBeInTheDocument();
  });

  it("stays quiet when the goal was not reached by this lesson", () => {
    render(<LessonSummary result={result()} />);

    expect(screen.queryByText("Daily goal reached!")).not.toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});
