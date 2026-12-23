import { describe, expect, it } from "vitest";

import { goalText, stageHoursText, unlockText } from "./stage-hours";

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

describe("unlockText", () => {
  it("says how many hours open the next stage, then that they are done", () => {
    expect(unlockText({ unlock_hours: 1.2, hours_met: false }, 2)).toBe("Stage 2 opens at 1.2 h");
    expect(unlockText({ unlock_hours: 0.5, hours_met: false }, 2)).toBe("Stage 2 opens at 30 min");
    expect(unlockText({ unlock_hours: 1.2, hours_met: true }, 2)).toBe("Hours for Stage 2 done");
  });
});

describe("goalText", () => {
  it("shows the researched goal of the chosen level and the time done", () => {
    expect(goalText({ target_level: "C1", hours: 220, practice_hours: 1.5, speaking_hours: 0.9 })).toBe(
      "Your goal: C1 · 220 h of practice · 1.5 h done (54 min speaking)",
    );
  });
});
