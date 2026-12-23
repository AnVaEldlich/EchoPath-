"use client";

import { useState } from "react";
import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";
import { ApiError } from "@/lib/api";

import { useLearningPath, type PathStage } from "../api/use-path";
import { useResetStage } from "../api/use-reset-stage";

function hasProgress(stage: PathStage) {
  const started = stage.units.some((unit) =>
    unit.lessons.some((lesson) => lesson.status === "in_progress" || lesson.status === "completed"),
  );
  return started || stage.practice_hours > 0;
}

/**
 * Rarely needed, so it sits folded away: a small link opens the button, and the button
 * shows a warning that has to be confirmed before anything is erased.
 */
export function ResetStage() {
  const path = useLearningPath();
  const reset = useResetStage();
  const [confirming, setConfirming] = useState(false);
  const stage = path.data?.stages.find((item) => item.id === path.data?.current_stage_id);
  if (!stage || !hasProgress(stage)) return null;

  const confirm = () =>
    reset.mutate(stage.id, {
      onSuccess: () => {
        setConfirming(false);
        toast.success(`Stage ${stage.position} starts again from the first lesson.`);
      },
    });

  return (
    <details className="group text-sm text-muted-foreground">
      <summary className="cursor-pointer w-fit font-semibold select-none hover:text-foreground">More options</summary>
      <div className="mt-3 grid gap-3">
        {confirming ? (
          <div
            role="alertdialog"
            aria-labelledby="reset-stage-title"
            aria-describedby="reset-stage-text"
            className="grid gap-4 rounded-3xl border-2 border-destructive/40 bg-destructive/5 p-5"
          >
            <div className="grid gap-2">
              <p id="reset-stage-title" className="font-extrabold text-foreground">
                Reset Stage {stage.position}: {stage.title}?
              </p>
              <p id="reset-stage-text">
                Every lesson of this stage goes back to the start, your answers in it are erased and its practice
                hours go back to 0. This can&apos;t be undone. Your XP, streak, recordings and other stages stay as
                they are.
              </p>
            </div>
            {reset.isError ? (
              <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 font-semibold text-destructive">
                {reset.error instanceof ApiError ? reset.error.message : "We couldn't reset the stage. Try again."}
              </p>
            ) : null}
            <div className="flex flex-col gap-3 sm:flex-row">
              <ActionButton type="button" tone="danger" disabled={reset.isPending} onClick={confirm}>
                {reset.isPending ? "Resetting…" : `Reset Stage ${stage.position}`}
              </ActionButton>
              <ActionButton
                type="button"
                tone="secondary"
                disabled={reset.isPending}
                onClick={() => {
                  reset.reset();
                  setConfirming(false);
                }}
              >
                Keep my progress
              </ActionButton>
            </div>
          </div>
        ) : (
          <button
            type="button"
            className="w-fit font-semibold text-destructive underline-offset-4 hover:underline"
            onClick={() => setConfirming(true)}
          >
            Reset Stage {stage.position} progress
          </button>
        )}
      </div>
    </details>
  );
}
