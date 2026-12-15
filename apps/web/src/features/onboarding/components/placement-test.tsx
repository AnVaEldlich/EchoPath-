"use client";

import { Compass, Ear, Mic, Sprout } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";
import { ErrorScreen, LoadingScreen } from "@/components/shared/status-screens";
import { Progress } from "@/components/ui/progress";
import type { Draft } from "@/features/lesson-player/exercises/types";
import { prepareExercise } from "@/features/lesson-player/exercises/registry";
import { ApiError } from "@/lib/api";
import { fadeUp, spring, stagger } from "@/lib/motion";

import {
  type Placement,
  type PlacementResult,
  useAnswerPlacement,
  useCompletePlacement,
  usePlacement,
  useSkipPlacement,
  useStartPlacement,
} from "../api/use-placement";

const ESTIMATED_MINUTES = 8;

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });
}

function Intro({
  resuming,
  retaking,
  busy,
  onStart,
  onSkip,
  onLeave,
}: {
  resuming: boolean;
  retaking: boolean;
  busy: boolean;
  onStart: () => void;
  onSkip: () => void;
  onLeave: () => void;
}) {
  return (
    <motion.section
      initial="hidden"
      animate="visible"
      variants={stagger}
      aria-labelledby="placement-title"
      className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-6 px-4 py-10"
    >
      <motion.div variants={fadeUp} className="flex flex-col items-center gap-4 text-center">
        <span className="grid size-20 place-items-center rounded-full bg-primary text-primary-foreground shadow-[0_6px_0_var(--color-primary-shadow)]">
          <Compass className="size-10" aria-hidden />
        </span>
        <h1 id="placement-title" className="text-2xl font-extrabold">
          {retaking ? "Check your starting point" : "Find your starting point"}
        </h1>
        <p className="text-muted-foreground">
          About {ESTIMATED_MINUTES} minutes. We use it to skip what you already know.
          {retaking ? " It can only move you forward: your progress stays." : ""}
        </p>
      </motion.div>
      <motion.ol variants={fadeUp} className="flex flex-col gap-3">
        <li className="flex items-start gap-4 rounded-3xl border-2 bg-card p-4">
          <Ear className="mt-0.5 size-6 shrink-0 text-primary" aria-hidden />
          <div>
            <p className="font-extrabold">Listening</p>
            <p className="text-sm text-muted-foreground">
              Short clips from work, from easy to hard. It stops early when the clips get too hard.
            </p>
          </div>
        </li>
        <li className="flex items-start gap-4 rounded-3xl border-2 bg-card p-4">
          <Mic className="mt-0.5 size-6 shrink-0 text-primary" aria-hidden />
          <div>
            <p className="font-extrabold">Speaking</p>
            <p className="text-sm text-muted-foreground">Two questions about your work, answered out loud.</p>
          </div>
        </li>
      </motion.ol>
      <motion.p variants={fadeUp} className="text-center text-sm text-muted-foreground">
        You won&apos;t see right or wrong answers during the test. Your result comes at the end.
      </motion.p>
      <motion.div variants={fadeUp} className="flex flex-col gap-3">
        <ActionButton disabled={busy} onClick={onStart}>
          {resuming ? "Continue the test" : "Start the test"}
        </ActionButton>
        {retaking ? (
          <ActionButton tone="secondary" disabled={busy} onClick={onLeave}>
            Not now
          </ActionButton>
        ) : (
          <ActionButton tone="secondary" disabled={busy} onClick={onSkip}>
            Skip and start at Stage 1
          </ActionButton>
        )}
      </motion.div>
    </motion.section>
  );
}

function Runner({ test }: { test: Placement }) {
  const answer = useAnswerPlacement(test.id);
  const complete = useCompletePlacement(test.id);
  const [answered, setAnswered] = useState(() => new Set(test.answered));
  const [listeningDone, setListeningDone] = useState(test.listening_done);
  const [draft, setDraft] = useState<Draft | null>(null);

  const items = listeningDone ? test.speaking : test.listening;
  const index = items.findIndex((item) => !answered.has(item.id));
  const item = index >= 0 ? items[index] : null;
  const ready = useMemo(() => (item ? prepareExercise(item.type, item.payload) : null), [item]);
  const { mutate: finish, isIdle: notFinishing } = complete;

  useEffect(() => {
    if (!item && notFinishing) finish();
  }, [item, notFinishing, finish]);

  if (!item) {
    return complete.isError ? (
      <ErrorScreen onRetry={() => complete.mutate()} what="your result" />
    ) : (
      <LoadingScreen />
    );
  }

  const busy = answer.isPending;
  const submit = (body: Record<string, unknown>, speakingSeconds: number) => {
    answer.mutate(
      { item_id: item.id, answer: body, speaking_seconds: Math.round(speakingSeconds * 10) / 10 },
      {
        onSuccess: (result) => {
          setAnswered((previous) => new Set(previous).add(item.id));
          setListeningDone((previous) => previous || result.listening_done);
          setDraft(null);
        },
        onError: () => toast.error("We couldn't save that answer. Try again."),
      },
    );
  };

  const part = listeningDone ? "Part 2 of 2 · Speaking" : "Part 1 of 2 · Listening";
  const shown = index + 1;
  const percent = listeningDone ? 50 + (index / items.length) * 50 : (index / items.length) * 50;

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="mx-auto flex w-full max-w-2xl flex-col gap-3 px-4 pt-5">
        <p className="text-sm font-bold tracking-wide text-muted-foreground uppercase">
          {part} · {shown} of {items.length}
        </p>
        <Progress
          value={percent}
          aria-label={`Placement test: ${part}, question ${shown} of ${items.length}`}
          className="h-4 [&_[data-slot=progress-indicator]]:rounded-full [&_[data-slot=progress-indicator]]:bg-primary"
        />
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-4 py-8">
        {ready ? (
          <div key={item.id}>
            {ready.render({
              exercise: { id: item.id, position: shown, type: item.type, payload: item.payload, media: {} },
              checked: busy,
              onDraft: setDraft,
              onListened: () => undefined,
            })}
          </div>
        ) : (
          <p role="alert" className="font-bold">
            This question needs a newer version of the app. Reload the page to update it.
          </p>
        )}
      </main>

      <footer className="sticky bottom-0 border-t-2 bg-background">
        <div className="mx-auto flex w-full max-w-2xl flex-col-reverse gap-3 px-4 py-5 sm:flex-row sm:justify-between">
          {ready?.spoken ? (
            <ActionButton tone="secondary" disabled={busy} onClick={() => submit({ skipped: true }, 0)}>
              Can&apos;t speak now
            </ActionButton>
          ) : (
            <span />
          )}
          <ActionButton
            disabled={!draft || busy}
            onClick={() => draft && submit(draft.answer, draft.speakingSeconds)}
            className="sm:min-w-40"
          >
            {busy ? "Saving…" : "Next"}
          </ActionButton>
        </div>
      </footer>
    </div>
  );
}

function Admitted({
  result,
  keptStage,
  onContinue,
}: {
  result: PlacementResult;
  /** A retake never moves the start down: the stage the learner keeps, if higher. */
  keptStage: number | null;
  onContinue: () => void;
}) {
  const reduceMotion = useReducedMotion();
  const stage = result.start_stage;
  const kept = keptStage !== null && stage !== null && keptStage > stage.position ? keptStage : null;
  return (
    <motion.section
      initial="hidden"
      animate="visible"
      variants={stagger}
      aria-labelledby="result-title"
      className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-center gap-6 px-4 py-10 text-center"
    >
      <motion.div
        initial={reduceMotion ? false : { scale: 0.4, rotate: -12 }}
        animate={{ scale: 1, rotate: 0 }}
        transition={spring}
        className="grid size-28 place-items-center rounded-full bg-success text-success-foreground shadow-[0_6px_0_var(--color-success-shadow)]"
      >
        <Compass className="size-14" aria-hidden />
      </motion.div>
      <motion.div variants={fadeUp} className="flex flex-col gap-2">
        <h1 id="result-title" className="text-3xl font-extrabold">
          {kept ? `You stay at Stage ${kept}` : stage ? `You start at Stage ${stage.position}` : "You're all set"}
        </h1>
        {stage && !kept ? (
          <p className="text-lg font-bold text-muted-foreground">
            {stage.level} · {stage.title}
          </p>
        ) : null}
      </motion.div>
      <motion.div variants={fadeUp} className="flex w-full flex-col gap-3 rounded-3xl border-2 bg-card p-5 text-left">
        <p>
          Your listening is around <span className="font-extrabold">{result.level}</span>.
          {kept
            ? " A new test never takes progress away, so you keep your current stage."
            : stage && stage.position > 1
              ? " The earlier stages stay open if you want to review them."
              : ""}
        </p>
        {result.target_level === "C2" ? (
          <p>
            Your goal is now <span className="font-extrabold">C2</span>. The C2 track opens soon; until then you
            practise in Stage 5.
          </p>
        ) : null}
        {result.provisional ? (
          <p className="text-sm text-muted-foreground">
            This is a first estimate from your listening. Your spoken answers will count once speaking feedback
            arrives, and we&apos;ll offer you a quick recheck then.
          </p>
        ) : null}
      </motion.div>
      <motion.div variants={fadeUp} className="w-full">
        <ActionButton className="w-full" onClick={onContinue}>
          Go to my path
        </ActionButton>
      </motion.div>
    </motion.section>
  );
}

function NotAdmitted({
  result,
  busy,
  onRetake,
}: {
  result: PlacementResult;
  busy: boolean;
  onRetake: () => void;
}) {
  return (
    <motion.section
      initial="hidden"
      animate="visible"
      variants={stagger}
      aria-labelledby="result-title"
      className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-center gap-6 px-4 py-10 text-center"
    >
      <motion.span
        variants={fadeUp}
        className="grid size-28 place-items-center rounded-full bg-warning text-warning-foreground shadow-[0_6px_0_var(--color-warning-shadow)]"
      >
        <Sprout className="size-14" aria-hidden />
      </motion.span>
      <motion.div variants={fadeUp} className="flex flex-col gap-2">
        <h1 id="result-title" className="text-3xl font-extrabold">
          Let&apos;s build up to B1 first
        </h1>
        <p className="text-muted-foreground">
          EchoPath starts at B1. Your listening is around A2 for now, so the lessons would feel too hard.
        </p>
      </motion.div>
      <motion.div variants={fadeUp} className="flex w-full flex-col gap-3 rounded-3xl border-2 bg-card p-5 text-left">
        <p className="font-extrabold">What helps most to get there</p>
        <ul className="flex list-disc flex-col gap-2 pl-5 text-sm">
          <li>Listen every day to slow, clear English made for learners, with the transcript.</li>
          <li>Repeat short sentences out loud right after you hear them.</li>
          <li>Learn the words you use at work: meetings, tickets, deadlines, tools.</li>
        </ul>
      </motion.div>
      <motion.div variants={fadeUp} className="flex w-full flex-col gap-3">
        {result.can_retake ? (
          <ActionButton disabled={busy} onClick={onRetake}>
            Take the test again
          </ActionButton>
        ) : (
          <p className="font-bold">
            You can take the test again
            {result.retake_after ? ` on ${formatDate(result.retake_after)}` : " later"}.
          </p>
        )}
      </motion.div>
    </motion.section>
  );
}

/**
 * The placement test (ADR 0009): an intro, the listening items, the spoken tasks, then the result.
 * The API grades everything and decides the level; this only shows it.
 */
export function PlacementTest({
  alreadyPlaced,
  startStage = null,
}: {
  alreadyPlaced: boolean;
  /** The learner's current starting stage, from the profile. */
  startStage?: number | null;
}) {
  const router = useRouter();
  const placement = usePlacement();
  const start = useStartPlacement();
  const skip = useSkipPlacement();
  const [running, setRunning] = useState(false);
  const error = placement.error instanceof ApiError ? placement.error : null;
  const notStarted = error?.code === "placement_not_found";
  const test = placement.data;
  const finishedHere = running || skip.isSuccess;
  // A placed learner comes back to retake it (after skipping, or once the wait is over).
  const retaking = alreadyPlaced && !finishedHere;
  const canRetake = test !== undefined && (test.status === "in_progress" || test.can_start_new);
  const leave = retaking && placement.isSuccess && !canRetake;

  useEffect(() => {
    if (leave || (retaking && notStarted)) router.replace("/learn");
  }, [leave, retaking, notStarted, router]);

  if (placement.error && !notStarted) {
    return <ErrorScreen onRetry={() => void placement.refetch()} what="the placement test" />;
  }
  if ((!test && !notStarted) || leave || (retaking && notStarted)) return <LoadingScreen />;

  const begin = () =>
    start.mutate(undefined, {
      onSuccess: () => setRunning(true),
      onError: () => toast.error("We couldn't start the test. Try again."),
    });

  if (!retaking && test?.status === "completed" && test.result) {
    return test.result.admitted ? (
      <Admitted
        result={test.result}
        keptStage={alreadyPlaced ? startStage : null}
        onContinue={() => router.replace("/learn")}
      />
    ) : (
      <NotAdmitted result={test.result} busy={start.isPending} onRetake={begin} />
    );
  }
  if (test?.status === "in_progress" && running) return <Runner key={test.id} test={test} />;

  return (
    <Intro
      resuming={test?.status === "in_progress" && test.answered.length > 0}
      retaking={retaking}
      busy={start.isPending || skip.isPending}
      onStart={begin}
      onLeave={() => router.replace("/profile")}
      onSkip={() =>
        skip.mutate(undefined, {
          onSuccess: () => router.replace("/learn"),
          onError: () => toast.error("We couldn't save that. Try again."),
        })
      }
    />
  );
}
