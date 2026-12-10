"use client";

import { Flame } from "lucide-react";

import { cn } from "@/lib/utils";

import { useGamificationSummary } from "../api/use-summary";

/** Header flame: orange once today counts, grey while today still needs practice. */
export function StreakBadge() {
  const summary = useGamificationSummary();
  const streak = summary.data?.streak;
  const days = streak?.current ?? 0;
  const lit = streak?.active_today ?? false;
  const hint = streak?.at_risk ? "Practise today to keep your streak" : "Day streak";

  return (
    <span
      className={cn("flex items-center gap-1 font-extrabold", lit ? "text-streak" : "text-muted-foreground")}
      title={hint}
    >
      <Flame className={cn("size-6", lit && "fill-streak")} aria-hidden />
      <span aria-label={`Day streak: ${days}${streak?.at_risk ? ", practise today to keep it" : ""}`}>{days}</span>
    </span>
  );
}
