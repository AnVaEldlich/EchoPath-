"use client";

import { useLearningPath } from "../api/use-path";
import { goalText, stageHoursText, unlockText } from "./stage-hours";

/** One line with the stage the learner is in and its practice hours. */
export function CurrentStage() {
  const path = useLearningPath();
  const stages = path.data?.stages ?? [];
  const stage =
    stages.find((item) => item.id === path.data?.current_stage_id) ??
    stages.find((item) => item.status === "active") ??
    stages[0];
  if (!stage || !path.data) return null;
  const next = stages.find((item) => item.position === stage.position + 1);
  return (
    <div className="grid gap-1 text-sm text-muted-foreground">
      <p>
        <span className="font-bold text-foreground">
          Stage {stage.position} · {stage.level}: {stage.title}
        </span>{" "}
        — {stageHoursText(stage)}
        {next ? ` · ${unlockText(stage, next.position)}` : null}
      </p>
      <p className="font-semibold text-foreground">{goalText(path.data.goal)}</p>
    </div>
  );
}
