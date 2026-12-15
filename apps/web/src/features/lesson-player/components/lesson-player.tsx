"use client";

import { Lock, Mic, X } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useEffect, useMemo, useReducer, useState } from "react";
import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";
import { ErrorScreen, LoadingScreen } from "@/components/shared/status-screens";
import { Progress } from "@/components/ui/progress";
import { saveRecording } from "@/features/speech/api/use-recordings";
import { ApiError } from "@/lib/api";

import {
  type Lesson,
  useCompleteLesson,
  useLesson,
  useRecordAttempt,
} from "../api/use-lesson";
import { prepareExercise } from "../exercises/registry";
import { FeedbackPanel } from "./feedback-panel";
import { LessonSummary } from "./lesson-summary";
import { initialPlayerState, playerReducer } from "./player-state";

const newId = () => crypto.randomUUID();
const reducer = playerReducer(newId);

function LockedScreen() {
  return (
    <div className="grid flex-1 place-items-center px-4" role="alert">
      <div className="flex max-w-xs flex-col items-center gap-4 text-center">
        <span className="grid size-20 place-items-center rounded-full bg-locked text-muted-foreground">
          <Lock className="size-9" aria-hidden />
        </span>
        <p className="text-lg font-extrabold">This lesson is still locked.</p>
        <p className="text-sm text-muted-foreground">Finish the lessons before it to open it.</p>
        <ActionButton asChild>
          <Link href="/learn">Back to the path</Link>
        </ActionButton>
      </div>
    </div>
  );
}

function seconds(value: number) {
  const whole = Math.round(value);
  return whole < 60 ? `${whole} s` : `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")} min`;
}

/** How much the learner has spoken in this run, against what the lesson asks (ADR 0013). */
function SpeakingMeter({ spoken, needed }: { spoken: number; needed: number }) {
  const met = spoken >= needed;
  return (
    <p
      className={`flex items-center gap-1.5 text-sm font-bold ${met ? "text-success" : "text-muted-foreground"}`}
      aria-live="polite"
    >
      <Mic className="size-4" aria-hidden />
      {met ? `Speaking done: ${seconds(spoken)}` : `Speak at least ${seconds(needed)} · ${seconds(spoken)} so far`}
    </p>
  );
}

function MoreSpeaking({
  spoken,
  needed,
  onSpeak,
}: {
  spoken: number;
  needed: number;
  onSpeak: (() => void) | null;
}) {
  return (
    <div className="grid flex-1 place-items-center px-4" role="alert">
      <div className="flex max-w-sm flex-col items-center gap-4 text-center">
        <span className="grid size-20 place-items-center rounded-full bg-warning text-warning-foreground">
          <Mic className="size-9" aria-hidden />
        </span>
        <p className="text-lg font-extrabold">Speak a little more to finish</p>
        <p className="text-sm text-muted-foreground">
          This lesson asks for {seconds(needed)} of speaking and you have {seconds(spoken)}. Answer a speaking
          exercise again: the extra time counts.
        </p>
        {onSpeak ? <ActionButton onClick={onSpeak}>Speak again</ActionButton> : null}
        <ActionButton asChild tone="secondary">
          <Link href="/learn">Back to the path</Link>
        </ActionButton>
      </div>
    </div>
  );
}

function Player({ lesson, celebration }: { lesson: Lesson; celebration?: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, lesson.start_index, (start) => initialPlayerState(start, newId));
  const attempt = useRecordAttempt();
  const queryClient = useQueryClient();
  const complete = useCompleteLesson(lesson.id);
  const total = lesson.exercises.length;
  const exercise = lesson.exercises[state.index];
  const ready = useMemo(
    () => (exercise ? prepareExercise(exercise.type, exercise.payload) : null),
    [exercise],
  );
  const finished = state.index >= total;
  const { mutate: finish, data: summary, isIdle: notFinishing } = complete;
  const [spoken, setSpoken] = useState(lesson.spoken_seconds);
  const needed = lesson.min_speaking_seconds;
  // The last spoken exercise: where to go back to speak more.
  const lastSpoken = useMemo(() => {
    for (let index = lesson.exercises.length - 1; index >= 0; index -= 1) {
      const item = lesson.exercises[index];
      if (prepareExercise(item.type, item.payload)?.spoken) return index;
    }
    return null;
  }, [lesson.exercises]);

  // Every exercise answered (now or in an earlier visit): close the lesson.
  useEffect(() => {
    if (finished && notFinishing) finish();
  }, [finished, notFinishing, finish]);

  if (summary) return <LessonSummary result={summary} extra={celebration} />;
  const notEnough = complete.error instanceof ApiError && complete.error.code === "not_enough_speaking";
  if (finished && notEnough) {
    const details = (complete.error as ApiError).details;
    return (
      <MoreSpeaking
        spoken={typeof details.spoken_seconds === "number" ? details.spoken_seconds : spoken}
        needed={typeof details.required_seconds === "number" ? details.required_seconds : needed}
        onSpeak={
          lastSpoken === null
            ? null
            : () => {
                complete.reset();
                dispatch({ type: "redo", index: lastSpoken, total });
              }
        }
      />
    );
  }
  if (finished) {
    return complete.isError ? (
      <ErrorScreen onRetry={() => complete.mutate()} what="your result" />
    ) : (
      <LoadingScreen />
    );
  }

  const submit = (answer: Record<string, unknown>, speakingSeconds: number, recording?: Blob) => {
    if (!exercise) return;
    dispatch({ type: "checking" });
    attempt.mutate(
      {
        client_attempt_id: state.attemptId,
        exercise_id: exercise.id,
        answer,
        speaking_seconds: Math.round(speakingSeconds * 10) / 10,
        listening_seconds: Math.round(state.listenedSeconds * 10) / 10,
      },
      {
        onSuccess: (result) => {
          dispatch({ type: "checked", result });
          setSpoken((value) => value + result.speaking_seconds);
          // Keep the final take in the learner's profile. It never blocks or fails the lesson.
          if (recording) {
            saveRecording(queryClient, { blob: recording, seconds: speakingSeconds, exerciseId: exercise.id }).catch(
              () => toast.message("We couldn't save that recording to your profile."),
            );
          }
        },
        onError: () => {
          dispatch({ type: "failed" });
          toast.error("We couldn't check that answer. Try again.");
        },
      },
    );
  };

  const done = state.index + (state.phase === "feedback" ? 1 : 0);
  const checking = state.phase === "checking";

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="mx-auto flex w-full max-w-2xl items-center gap-4 px-4 pt-5">
        <Link
          href="/learn"
          aria-label="Quit lesson"
          className="grid size-12 shrink-0 place-items-center rounded-full text-muted-foreground hover:bg-muted focus-visible:ring-4 focus-visible:ring-ring/50 focus-visible:outline-none"
        >
          <X className="size-7" aria-hidden />
        </Link>
        <Progress
          value={(done / total) * 100}
          aria-label={`Lesson progress: ${done} of ${total}`}
          className="h-4 [&_[data-slot=progress-indicator]]:rounded-full [&_[data-slot=progress-indicator]]:bg-success"
        />
      </header>
      {needed > 0 ? (
        <div className="mx-auto w-full max-w-2xl px-4 pt-3 pl-20">
          <SpeakingMeter spoken={spoken} needed={needed} />
        </div>
      ) : null}

      <main className="mx-auto w-full max-w-2xl flex-1 px-4 py-8">
        {ready && exercise ? (
          <div key={exercise.id}>
            {ready.render({
              exercise,
              checked: state.phase !== "answering",
              onDraft: (draft) => dispatch({ type: "draft", draft }),
              onListened: (seconds) => dispatch({ type: "listened", seconds }),
            })}
          </div>
        ) : (
          <p role="alert" className="font-bold">
            This exercise needs a newer version of the app. Reload the page to update it.
          </p>
        )}
      </main>

      <footer className="sticky bottom-0">
        {state.phase === "feedback" && state.result ? (
          <FeedbackPanel
            result={state.result}
            continueLabel={state.index + 1 >= total || state.finishAt !== null ? "Finish" : "Continue"}
            onContinue={() => dispatch({ type: "next" })}
          />
        ) : (
          <div className="border-t-2 bg-background">
            <div className="mx-auto flex w-full max-w-2xl flex-col-reverse gap-3 px-4 py-5 sm:flex-row sm:justify-between">
              {ready?.spoken ? (
                <ActionButton tone="secondary" disabled={checking} onClick={() => submit({ skipped: true }, 0)}>
                  Can&apos;t speak now
                </ActionButton>
              ) : (
                <span />
              )}
              <ActionButton
                disabled={!state.draft || checking}
                onClick={() =>
                  state.draft && submit(state.draft.answer, state.draft.speakingSeconds, state.draft.recording)
                }
                className="sm:min-w-40"
              >
                {checking ? "Checking…" : "Check"}
              </ActionButton>
            </div>
          </div>
        )}
      </footer>
    </div>
  );
}

/**
 * Full-screen lesson: one exercise per screen, graded by the API, then a summary.
 * `celebration` is shown on the summary (the page passes today's progress from gamification).
 */
export function LessonPlayer({ lessonId, celebration }: { lessonId: string; celebration?: ReactNode }) {
  const lesson = useLesson(lessonId);
  const router = useRouter();
  const error = lesson.error instanceof ApiError ? lesson.error : null;

  useEffect(() => {
    if (error?.status === 401) router.replace(`/login?next=${encodeURIComponent(`/lesson/${lessonId}`)}`);
    else if (error?.code === "profile_not_found") router.replace("/onboarding");
  }, [error, router, lessonId]);

  if (error?.code === "lesson_locked") return <LockedScreen />;
  if (error?.code === "lesson_not_found") {
    return (
      <div className="grid flex-1 place-items-center px-4 text-center" role="alert">
        <div className="flex flex-col items-center gap-4">
          <p className="text-lg font-extrabold">We couldn&apos;t find that lesson.</p>
          <ActionButton asChild>
            <Link href="/learn">Back to the path</Link>
          </ActionButton>
        </div>
      </div>
    );
  }
  if (lesson.error && error?.status !== 401 && error?.code !== "profile_not_found") {
    return <ErrorScreen onRetry={() => void lesson.refetch()} what="this lesson" />;
  }
  if (!lesson.data) return <LoadingScreen />;
  return <Player lesson={lesson.data} celebration={celebration} />;
}
