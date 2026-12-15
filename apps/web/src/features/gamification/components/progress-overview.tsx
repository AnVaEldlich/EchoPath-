"use client";

import { Clock, Flame, Snowflake, Star, Trophy } from "lucide-react";
import type { ReactNode } from "react";

import { useGamificationSummary } from "../api/use-summary";
import { daysText } from "./labels";

function Stat({ icon, label, value }: { icon: ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-center gap-3 rounded-2xl border-2 p-3">
      <span aria-hidden className="text-primary">
        {icon}
      </span>
      <div>
        <dt className="text-xs font-bold text-muted-foreground uppercase">{label}</dt>
        <dd className="text-lg font-extrabold">{value}</dd>
      </div>
    </div>
  );
}

function hours(value: number) {
  return value < 1 ? `${Math.round(value * 60)} min` : `${value.toFixed(1)} h`;
}

/** Read-only totals for the profile page. */
export function ProgressOverview() {
  const summary = useGamificationSummary();
  if (!summary.data) return <p className="text-sm text-muted-foreground">Loading your progress…</p>;
  const { streak, total_xp, total_practice_hours } = summary.data;

  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      <Stat icon={<Flame className="size-6" />} label="Streak" value={daysText(streak.current)} />
      <Stat icon={<Trophy className="size-6" />} label="Longest" value={daysText(streak.longest)} />
      <Stat icon={<Snowflake className="size-6" />} label="Freezes" value={String(streak.freezes_available)} />
      <Stat icon={<Star className="size-6" />} label="Total XP" value={String(total_xp)} />
      <Stat icon={<Clock className="size-6" />} label="Practice" value={hours(total_practice_hours)} />
    </dl>
  );
}
