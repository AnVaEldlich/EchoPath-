"use client";

import { CircleCheck, Lightbulb } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";
import { z } from "zod";

import { ActionButton } from "@/components/shared/action-button";
import { cn } from "@/lib/utils";

import type { AttemptResult } from "../api/use-lesson";

const feedbackSchema = z.object({
  message: z.string().optional(),
  expected: z.string().optional(),
  words: z.array(z.object({ word: z.string(), status: z.enum(["correct", "missing", "extra"]) })).optional(),
  skipped: z.boolean().optional(),
  pending_transcription: z.boolean().optional(),
});

/** Corrections shown per answer (exercises rule: at most 2). */
const MAX_CORRECTIONS = 2;

function Expected({ text, words }: { text: string; words?: { word: string; status: string }[] }) {
  if (!words) return <p className="font-bold">{text}</p>;
  // Highlight the first missing words in the expected sentence, without the extra ones.
  const highlighted = new Set(
    words
      .filter((item) => item.status !== "extra")
      .flatMap((item, index) => (item.status === "missing" ? [index] : []))
      .slice(0, MAX_CORRECTIONS),
  );
  return (
    <p className="font-bold">
      {text.trim().split(/\s+/).map((original, index) => {
        const missing = highlighted.has(index);
        return (
          <span key={index}>
            <span className={cn(missing && "rounded-md bg-warning-shadow/40 px-0.5 underline decoration-2 underline-offset-4")}>
              {original}
            </span>{" "}
          </span>
        );
      })}
    </p>
  );
}

type FeedbackPanelProps = { result: AttemptResult; onContinue: () => void; continueLabel: string };

/** Bottom panel after each check: green when right, amber when it can improve (never red). */
export function FeedbackPanel({ result, onContinue, continueLabel }: FeedbackPanelProps) {
  const reduceMotion = useReducedMotion();
  const feedback = feedbackSchema.safeParse(result.feedback).data ?? {};
  const good = result.correct;
  const title = feedback.skipped ? "Skipped for now" : good ? "Nice work!" : "Almost there";

  return (
    <motion.div
      initial={reduceMotion ? false : { y: 40, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.25, ease: "easeOut" }}
      role="status"
      className={cn(
        "border-t-2",
        good ? "border-success/40 bg-success/15" : "border-warning-shadow/50 bg-warning/25",
      )}
    >
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-4 px-4 py-5 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex gap-3">
          {good ? (
            <CircleCheck className="size-8 shrink-0 text-success-shadow" aria-hidden />
          ) : (
            <Lightbulb className="size-8 shrink-0 text-warning-foreground" aria-hidden />
          )}
          <div className="grid gap-1">
            <p className={cn("text-xl font-extrabold", good ? "text-success-shadow" : "text-warning-foreground")}>{title}</p>
            {feedback.message ? <p className="font-bold">{feedback.message}</p> : null}
            {!good && feedback.expected && !feedback.skipped ? (
              <div className="text-sm">
                <span className="font-bold text-muted-foreground">Correct answer: </span>
                <Expected text={feedback.expected} words={feedback.words} />
              </div>
            ) : null}
            {feedback.pending_transcription ? (
              <p className="text-sm text-muted-foreground">Detailed pronunciation feedback is coming soon.</p>
            ) : null}
          </div>
        </div>
        <ActionButton
          onClick={onContinue}
          autoFocus
          className={cn(
            "w-full sm:w-auto",
            good
              ? "bg-success text-success-foreground shadow-[0_4px_0_var(--color-success-shadow)] hover:bg-success/90"
              : "bg-warning text-warning-foreground shadow-[0_4px_0_var(--color-warning-shadow)] hover:bg-warning/90",
          )}
        >
          {continueLabel}
        </ActionButton>
      </div>
    </motion.div>
  );
}
