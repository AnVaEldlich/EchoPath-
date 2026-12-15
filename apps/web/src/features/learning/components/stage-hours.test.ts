import { describe, expect, it } from "vitest";

import { stageHoursText } from "./stage-hours";

describe("stageHoursText", () => {
  it("shows the time practised apart from the stage goal", () => {
    expect(stageHoursText({ position: 1, practice_hours: 0.05, target_hours: 25 })).toBe(
      "3 min practised · Stage 1 goal: 25 h",
    );
    expect(stageHoursText({ position: 2, practice_hours: 4.26, target_hours: 40 })).toBe(
      "4.3 h practised · Stage 2 goal: 40 h",
    );
  });
});
