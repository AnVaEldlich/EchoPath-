"use client";

import { Ear, Mic, Sparkles, Target, Trophy } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";

import { ActionButton } from "@/components/shared/action-button";
import { fadeUp, spring, stagger } from "@/lib/motion";

import type { LessonResult } from "../api/use-lesson";

function minutes(seconds: number) {
  if (seconds < 60) return `${Math.round(seconds)} s`;
  return `${Math.round(seconds / 60)} min`;
}

const SPARKS = [
  { x: -64, y: -34, delay: 0 },
  { x: 62, y: -40, delay: 0.05 },
  { x: -78, y: 6, delay: 0.1 },
  { x: 76, y: 10, delay: 0.15 },
] as const;

/** Shown once: only on the lesson completion that reached the day's goal (the API says which). */
function GoalCelebration({ animate }: { animate: boolean }) {
  return (
    <motion.div
      variants={fadeUp}
      role="status"
      className="relative flex w-full items-center gap-4 rounded-2xl border-2 border-success bg-success/10 p-4 text-left"
    >
      <span className="relative grid size-14 shrink-0 place-items-center rounded-full bg-success text-success-foreground">
        <motion.span
          initial={animate ? { scale: 0.3 } : false}
          animate={{ scale: 1 }}
          transition={spring}
          className="grid place-items-center"
        >
          <Target className="size-8" aria-hidden />
        </motion.span>
        {animate
          ? SPARKS.map((spark) => (
              <motion.span
                key={`${spark.x}:${spark.y}`}
                aria-hidden
                className="pointer-events-none absolute text-warning"
                initial={{ opacity: 0, x: 0, y: 0, scale: 0.4 }}
                animate={{ opacity: [0, 1, 0], x: spark.x, y: spark.y, scale: [0.4, 1, 0.8] }}
                transition={{ duration: 0.9, delay: 0.25 + spark.delay, ease: "easeOut" }}
              >
                <Sparkles className="size-5" />
              </motion.span>
            ))
          : null}
      </span>
      <div>
        <p className="text-xl font-extrabold">Daily goal reached!</p>
        <p className="text-sm text-muted-foreground">You hit today&apos;s goal. That&apos;s how streaks are built.</p>
      </div>
    </motion.div>
  );
}

/** End of the lesson: score, XP and the practice time it added to the stage hours. */
export function LessonSummary({ result, extra }: { result: LessonResult; extra?: ReactNode }) {
  const reduceMotion = useReducedMotion();
  const percent = Math.round(result.score * 100);
  const next = result.next_lesson_id;

  return (
    <motion.section
      initial="hidden"
      animate="visible"
      variants={stagger}
      aria-labelledby="summary-title"
      className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-center gap-6 px-4 py-10 text-center"
    >
      <motion.div
        initial={reduceMotion ? false : { scale: 0.4, rotate: -12 }}
        animate={{ scale: 1, rotate: 0 }}
        transition={spring}
        className="grid size-28 place-items-center rounded-full bg-warning text-warning-foreground shadow-[0_6px_0_var(--color-warning-shadow)]"
      >
        <Trophy className="size-14" aria-hidden />
      </motion.div>
      <motion.div variants={fadeUp}>
        <h1 id="summary-title" className="text-3xl font-extrabold">
          Lesson complete!
        </h1>
        <p className="mt-1 text-muted-foreground">
          {result.first_completion ? "Your next lesson is unlocked." : "Great practice. Replays add hours and XP."}
        </p>
      </motion.div>

      {result.daily_goal_reached ? <GoalCelebration animate={!reduceMotion} /> : null}

      <motion.dl variants={fadeUp} className="grid w-full grid-cols-3 gap-3">
        <div className="rounded-2xl border-2 p-3">
          <dt className="text-xs font-bold text-muted-foreground uppercase">Score</dt>
          <dd className="text-2xl font-extrabold text-primary">{percent}%</dd>
        </div>
        <div className="rounded-2xl border-2 p-3">
          <dt className="flex items-center justify-center gap-1 text-xs font-bold text-muted-foreground uppercase">
            <Mic className="size-3.5" aria-hidden /> Speaking
          </dt>
          <dd className="text-2xl font-extrabold">{minutes(result.speaking_seconds)}</dd>
        </div>
        <div className="rounded-2xl border-2 p-3">
          <dt className="flex items-center justify-center gap-1 text-xs font-bold text-muted-foreground uppercase">
            <Ear className="size-3.5" aria-hidden /> Listening
          </dt>
          <dd className="text-2xl font-extrabold">{minutes(result.listening_seconds)}</dd>
        </div>
      </motion.dl>
      {extra ? (
        <motion.div variants={fadeUp} className="w-full">
          {extra}
        </motion.div>
      ) : null}

      <motion.div variants={fadeUp} className="grid w-full gap-3">
        {next ? (
          <ActionButton asChild>
            <Link href={`/lesson/${next}`}>Next lesson</Link>
          </ActionButton>
        ) : null}
        <ActionButton asChild tone={next ? "secondary" : "primary"}>
          <Link href="/learn">Back to the path</Link>
        </ActionButton>
      </motion.div>
    </motion.section>
  );
}
