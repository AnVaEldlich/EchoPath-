"use client";

import { Ear, Mic, Trophy } from "lucide-react";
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
