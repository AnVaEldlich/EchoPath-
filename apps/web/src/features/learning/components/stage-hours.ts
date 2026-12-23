import type { LearningPath, PathStage } from "../api/use-path";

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

/** "Stage 2 opens at 1.2 h": the part of the goal the stage's lessons can give today (ADR 0014). */
export function unlockText(stage: Pick<PathStage, "unlock_hours" | "hours_met">, nextPosition: number) {
  if (stage.hours_met) return `Hours for Stage ${nextPosition} done`;
  return `Stage ${nextPosition} opens at ${hoursText(stage.unlock_hours)}`;
}

/** "Your goal: C1 · 220 h of practice · 3 min done (2 min speaking)". */
export function goalText(goal: LearningPath["goal"]) {
  return (
    `Your goal: ${goal.target_level} · ${goal.hours} h of practice · ` +
    `${hoursText(goal.practice_hours)} done (${hoursText(goal.speaking_hours)} speaking)`
  );
}
