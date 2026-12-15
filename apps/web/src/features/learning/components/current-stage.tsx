"use client";

import { useLearningPath } from "../api/use-path";
import { stageHoursText } from "./stage-hours";

/** One line with the stage the learner is in and its practice hours. */
export function CurrentStage() {
  const path = useLearningPath();
  const stages = path.data?.stages ?? [];
  const stage =
    stages.find((item) => item.id === path.data?.current_stage_id) ??
    stages.find((item) => item.status === "active") ??
    stages[0];
  if (!stage) return null;
  return (
    <p className="text-sm text-muted-foreground">
      <span className="font-bold text-foreground">
        Stage {stage.position} · {stage.level}: {stage.title}
      </span>{" "}
      — {stageHoursText(stage)}
    </p>
  );
}
