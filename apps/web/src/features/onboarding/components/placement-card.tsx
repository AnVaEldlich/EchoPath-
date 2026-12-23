"use client";

import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";

import { usePlacement } from "../api/use-placement";

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });
}

/** Where the starting point came from, and the way to take the test (again). */
export function PlacementCard() {
  const placement = usePlacement();
  const test = placement.data;
  const never = placement.error instanceof ApiError && placement.error.code === "placement_not_found";
  if (!test && !never) return null;

  let text: string;
  let action: string | null = null;
  if (!test || test.status === "skipped") {
    text = "You skipped the placement test and started at Stage 1. Take it to skip what you already know.";
    action = "Take the placement test";
  } else if (test.status === "in_progress") {
    text = "You have a placement test in progress.";
    action = "Continue the test";
  } else {
    const level = test.result?.level;
    text = `Your placement result is ${level ?? "ready"}, a first estimate from your listening.`;
    if (test.can_start_new) action = "Take the test again";
    else if (test.new_test_from) text += ` You can take it again on ${formatDate(test.new_test_from)}.`;
  }

  return (
    <div className="flex flex-col gap-3 rounded-3xl border-2 bg-card p-4 sm:flex-row sm:items-center sm:justify-between">
      <p className="text-sm">{text}</p>
      {action ? (
        <Link
          href="/onboarding/placement"
          className={cn(buttonVariants({ variant: "outline" }), "shrink-0 rounded-2xl font-extrabold")}
        >
          {action}
        </Link>
      ) : null}
    </div>
  );
}
