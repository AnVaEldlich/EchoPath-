import type { PathStage } from "../api/use-path";

export function hoursText(hours: number) {
  if (hours < 1) return `${Math.round(hours * 60)} min`;
  return `${hours.toFixed(1)} h`;
}

/**
 * "3 min practised · Stage 1 goal: 25 h". The goal is the stage's target, not the learner's
 * time: practice counts only the seconds spent speaking and listening inside exercises.
 */
export function stageHoursText(stage: Pick<PathStage, "position" | "practice_hours" | "target_hours">) {
  return `${hoursText(stage.practice_hours)} practised · Stage ${stage.position} goal: ${stage.target_hours} h`;
}
