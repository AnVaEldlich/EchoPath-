"use client";

import { Snowflake, Target } from "lucide-react";
import { motion } from "motion/react";

import { Progress } from "@/components/ui/progress";
import { fadeUp } from "@/lib/motion";

import { useGamificationSummary } from "../api/use-summary";
import { streakText } from "./labels";
import { WeekStrip } from "./week-strip";

/** Today's goal, the streak and the week, shown on the path. */
export function DailyGoalCard() {
  const summary = useGamificationSummary();
  if (!summary.data) return null;
  const { today, streak, week } = summary.data;
  const percent = Math.min(100, (today.practice_minutes / today.goal_minutes) * 100);

  return (
    <motion.section
      variants={fadeUp}
      aria-labelledby="daily-goal-title"
      className="grid w-full gap-4 rounded-3xl border-2 bg-card p-5"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 id="daily-goal-title" className="flex items-center gap-2 font-extrabold">
            <Target className="size-5 text-primary" aria-hidden />
            {today.goal_met ? "Daily goal reached!" : "Daily goal"}
          </h2>
          <p className="text-sm text-muted-foreground">
            {Math.min(today.practice_minutes, today.goal_minutes)} of {today.goal_minutes} min today · {today.xp} XP
          </p>
        </div>
        <div className="text-right">
          <p className="font-extrabold text-streak">{streakText(streak.current)}</p>
          <p className="flex items-center justify-end gap-1 text-xs font-bold text-muted-foreground" title="Streak freezes cover a day you miss">
            <Snowflake className="size-3.5" aria-hidden />
            {streak.freezes_available} {streak.freezes_available === 1 ? "freeze" : "freezes"}
          </p>
        </div>
      </div>
      <Progress
        value={percent}
        aria-label="Daily goal progress"
        className="h-3 [&_[data-slot=progress-indicator]]:rounded-full [&_[data-slot=progress-indicator]]:bg-warning"
      />
      {streak.at_risk ? (
        <p className="rounded-2xl bg-warning/25 px-3 py-2 text-sm font-bold text-warning-foreground">
          Finish a lesson today to keep your {streakText(streak.current)}.
        </p>
      ) : null}
      <WeekStrip days={week} />
    </motion.section>
  );
}
