"use client";

import { Check, Crown, Lock, Mic, Star } from "lucide-react";
import Link from "next/link";

import { cn } from "@/lib/utils";

import type { PathLesson } from "../api/use-path";

const STATUS_TEXT: Record<PathLesson["status"], string> = {
  locked: "locked",
  available: "ready to start",
  in_progress: "in progress",
  completed: "completed",
};

type PathNodeProps = { lesson: PathLesson; isCurrent: boolean };

/** One circular lesson node: locked / available / current (pulsing) / completed (crown). */
export function PathNode({ lesson, isCurrent }: PathNodeProps) {
  const locked = lesson.status === "locked";
  const completed = lesson.status === "completed";
  const Icon = locked ? Lock : completed ? Check : lesson.kind === "speak_up" ? Mic : Star;
  const label = `${lesson.title}, ${STATUS_TEXT[lesson.status]}`;

  const circle = (
    <span className="relative grid size-[4.5rem] place-items-center">
      {isCurrent ? (
        <span
          aria-hidden
          className="absolute inset-0 rounded-full bg-primary/40 motion-safe:animate-ping"
        />
      ) : null}
      <span
        className={cn(
          "relative grid size-full place-items-center rounded-full border-b-[6px] transition-transform",
          locked && "border-black/10 bg-locked text-muted-foreground",
          completed && "border-success-shadow bg-success text-success-foreground",
          !locked && !completed && "border-primary-shadow bg-primary text-primary-foreground",
          !locked && "group-active:translate-y-1 group-active:border-b-2",
        )}
      >
        <Icon className="size-8" aria-hidden strokeWidth={2.5} />
      </span>
      {completed ? (
        <Crown
          aria-hidden
          className="absolute -top-3 -right-2 size-7 rotate-12 fill-warning text-warning-foreground"
        />
      ) : null}
    </span>
  );

  if (locked) {
    return (
      <span role="img" aria-label={label} className="block">
        {circle}
      </span>
    );
  }
  return (
    <Link
      href={`/lesson/${lesson.id}`}
      aria-label={label}
      aria-current={isCurrent ? "step" : undefined}
      className="group block rounded-full outline-none focus-visible:ring-4 focus-visible:ring-ring/50"
    >
      {circle}
    </Link>
  );
}
