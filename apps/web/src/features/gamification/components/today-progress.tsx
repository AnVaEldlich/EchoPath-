"use client";

import { Flame, Target } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";

import { Progress } from "@/components/ui/progress";
import { spring } from "@/lib/motion";

import { useGamificationSummary } from "../api/use-summary";
import { streakText } from "./labels";

/** What the lesson did for today: XP, goal and streak (shown on the lesson summary). */
export function TodayProgress() {
  const summary = useGamificationSummary();
  const reduceMotion = useReducedMotion();
  if (!summary.data) return null;
  const { today, streak } = summary.data;
  const milestone = streak.current > 0 && streak.current % 7 === 0;

  return (
    <div className="grid w-full gap-3 rounded-2xl border-2 p-4 text-left">
      <div className="flex items-center justify-between">
        <p className="flex items-center gap-2 font-extrabold">
          <Target className="size-5 text-primary" aria-hidden />
          {today.goal_met ? "Daily goal reached!" : `${today.practice_minutes} of ${today.goal_minutes} min today`}
        </p>
        <p className="font-extrabold text-primary">{today.xp} XP today</p>
      </div>
      <Progress
        value={Math.min(100, (today.practice_minutes / today.goal_minutes) * 100)}
        aria-label="Daily goal progress"
        className="h-3 [&_[data-slot=progress-indicator]]:rounded-full [&_[data-slot=progress-indicator]]:bg-warning"
      />
      {streak.current > 0 ? (
        <motion.p
          initial={reduceMotion ? false : { scale: 0.6, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={spring}
          className="flex items-center gap-2 font-extrabold text-streak"
        >
          <Flame className="size-6 fill-streak" aria-hidden />
          {milestone ? `${streakText(streak.current)}! You earned a streak freeze.` : streakText(streak.current)}
        </motion.p>
      ) : null}
    </div>
  );
}
