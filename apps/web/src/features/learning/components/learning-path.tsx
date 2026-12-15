"use client";

import { Clock, Lock } from "lucide-react";
import type { ReactNode } from "react";
import Link from "next/link";
import { motion } from "motion/react";

import { ActionButton } from "@/components/shared/action-button";
import { ErrorScreen, LoadingScreen } from "@/components/shared/status-screens";
import { Progress } from "@/components/ui/progress";
import { fadeUp, stagger } from "@/lib/motion";
import { cn } from "@/lib/utils";

import { type LearningPath, type PathLesson, type PathStage, useLearningPath } from "../api/use-path";
import { PathNode } from "./path-node";
import { hoursText, stageHoursText } from "./stage-hours";

// Horizontal offsets that give the path its winding shape.
const OFFSETS = [0, 52, 78, 52, 0, -52, -78, -52];

function findLesson(path: LearningPath, id: string | null | undefined) {
  if (!id) return undefined;
  for (const stage of path.stages) {
    for (const unit of stage.units) {
      const lesson = unit.lessons.find((item) => item.id === id);
      if (lesson) return { stage, lesson };
    }
  }
  return undefined;
}

function ContinueCard({ path, displayName }: { path: LearningPath; displayName: string }) {
  const current = findLesson(path, path.current_lesson_id);
  // The API names the learner's stage: it can differ from the next lesson's after placement.
  const stage =
    path.stages.find((item) => item.id === path.current_stage_id) ??
    current?.stage ??
    path.stages.find((item) => item.status === "active") ??
    path.stages[0];
  const progress = stage ? Math.min(100, (stage.practice_hours / stage.target_hours) * 100) : 0;
  // After placement the learner's stage may have no lessons yet: the next one comes from earlier.
  const borrowed = current && stage && current.stage.id !== stage.id ? current.stage : null;

  return (
    <motion.div
      variants={fadeUp}
      className="w-full rounded-3xl bg-primary p-6 text-primary-foreground shadow-[0_5px_0_var(--color-primary-shadow)]"
    >
      <p className="text-sm font-bold tracking-wide uppercase opacity-80">
        {stage ? `Stage ${stage.position} · ${stage.level}` : `Welcome, ${displayName}`}
      </p>
      <h1 id="path-title" className="mt-1 text-2xl font-extrabold">
        {stage?.title ?? "Your speaking path"}
      </h1>
      {stage ? (
        <div className="mt-4 grid gap-2">
          <Progress
            value={progress}
            className="h-3 bg-white/25 [&_[data-slot=progress-indicator]]:bg-white"
            aria-label="Practice hours in this stage"
          />
          <p className="flex items-center gap-1.5 text-sm opacity-90">
            <Clock className="size-4" aria-hidden />
            {stageHoursText(stage)}
          </p>
        </div>
      ) : null}
      {path.practice_more && stage ? (
        <p className="mt-4 text-sm font-bold">
          You&apos;ve done every lesson here. Stage {stage.position} still needs{" "}
          {hoursText(Math.max(0, stage.target_hours - stage.practice_hours))} of speaking and listening: practise a
          lesson again to open the next stage.
        </p>
      ) : null}
      {borrowed ? (
        <p className="mt-4 text-sm font-bold">
          Stage {stage?.position} lessons are on the way. Meanwhile, keep practising with Stage {borrowed.position}.
        </p>
      ) : null}
      {current ? (
        <ActionButton
          asChild
          tone="secondary"
          className="mt-5 w-full border-0 text-primary shadow-[0_4px_0_var(--color-primary-shadow)]"
        >
          <Link href={`/lesson/${current.lesson.id}`}>
            {current.lesson.status === "in_progress"
              ? "Resume"
              : current.lesson.status === "completed"
                ? "Practise again"
                : "Start"}
            : {current.lesson.title}
          </Link>
        </ActionButton>
      ) : (
        <p className="mt-4 text-sm font-bold">
          You&apos;ve finished every lesson available. New lessons are on the way!
        </p>
      )}
    </motion.div>
  );
}

function StageBanner({ stage }: { stage: PathStage }) {
  const closed = stage.status === "coming_soon" || stage.status === "locked";
  return (
    <div
      className={cn(
        "flex w-full items-center justify-between gap-3 rounded-2xl border-2 px-4 py-3",
        closed ? "border-dashed bg-muted/50 text-muted-foreground" : "bg-card",
      )}
    >
      <div>
        <p className="text-xs font-bold tracking-wide uppercase">
          Stage {stage.position} · {stage.level}
          {stage.track === "c2" ? " · C2 track" : ""}
        </p>
        <h2 className="font-extrabold text-foreground">{stage.title}</h2>
        {stage.locked_by_hours ? (
          <p className="text-xs font-bold">Opens after the hours of Stage {stage.position - 1}</p>
        ) : null}
      </div>
      {stage.status === "coming_soon" ? (
        <span className="shrink-0 rounded-full bg-secondary px-3 py-1 text-xs font-bold text-secondary-foreground">
          Coming soon
        </span>
      ) : closed ? (
        <Lock className="size-5 shrink-0" aria-label="Locked" />
      ) : null}
    </div>
  );
}

function LessonTrail({ lessons, currentId }: { lessons: PathLesson[]; currentId: string | null | undefined }) {
  return (
    <ol className="flex flex-col items-center gap-5" aria-label="Lessons">
      {lessons.map((lesson, index) => (
        <motion.li
          key={lesson.id}
          variants={fadeUp}
          style={{ translate: `${OFFSETS[index % OFFSETS.length]}px 0` }}
          className="list-none"
        >
          <PathNode lesson={lesson} isCurrent={lesson.id === currentId} />
        </motion.li>
      ))}
    </ol>
  );
}

/** The vertical learning path: stages, then units, then lesson nodes. `children` go under the top card. */
export function LearningPathView({ displayName, children }: { displayName: string; children?: ReactNode }) {
  const path = useLearningPath();

  if (path.error) return <ErrorScreen onRetry={() => void path.refetch()} what="your path" />;
  if (!path.data) return <LoadingScreen />;

  return (
    <motion.section
      initial="hidden"
      animate="visible"
      variants={stagger}
      aria-labelledby="path-title"
      className="mx-auto flex w-full max-w-md flex-col items-center gap-8 px-4 py-8"
    >
      <ContinueCard path={path.data} displayName={displayName} />
      {children}

      {path.data.stages.map((stage) => (
        <motion.div key={stage.id} variants={fadeUp} className="flex w-full flex-col items-center gap-6">
          <StageBanner stage={stage} />
          {stage.units.map((unit) => (
            <div key={unit.id} className="flex w-full flex-col items-center gap-5">
              <p className="text-sm font-bold text-muted-foreground">{unit.title}</p>
              <LessonTrail lessons={unit.lessons} currentId={path.data.current_lesson_id} />
            </div>
          ))}
        </motion.div>
      ))}
    </motion.section>
  );
}
