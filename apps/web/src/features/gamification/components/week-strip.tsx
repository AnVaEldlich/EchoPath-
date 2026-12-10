import { Flame, Snowflake } from "lucide-react";

import { cn } from "@/lib/utils";

import type { ActivityDay } from "../api/use-summary";
import { weekdayInitial, weekdayName } from "./labels";

/** The last 7 days: practised (flame), covered by a freeze (snowflake) or empty. */
export function WeekStrip({ days }: { days: ActivityDay[] }) {
  return (
    <ol className="grid grid-cols-7 gap-1" aria-label="Last 7 days">
      {days.map((day, index) => {
        const today = index === days.length - 1;
        const state = day.active ? "practised" : day.frozen ? "covered by a streak freeze" : "no practice";
        return (
          <li key={day.date} className="flex flex-col items-center gap-1" aria-label={`${weekdayName(day.date)}: ${state}`}>
            <span aria-hidden className={cn("text-xs font-bold text-muted-foreground", today && "text-foreground")}>
              {weekdayInitial(day.date)}
            </span>
            <span
              aria-hidden
              className={cn(
                "grid size-9 place-items-center rounded-full border-2",
                day.active && "border-streak bg-streak/15 text-streak",
                day.frozen && "border-primary/40 bg-primary/10 text-primary",
                !day.active && !day.frozen && "border-border bg-muted text-muted-foreground",
                today && !day.active && "border-dashed",
              )}
            >
              {day.active ? (
                <Flame className="size-5 fill-streak" />
              ) : day.frozen ? (
                <Snowflake className="size-5" />
              ) : null}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
