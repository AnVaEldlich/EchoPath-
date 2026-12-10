export function daysText(days: number) {
  return `${days} ${days === 1 ? "day" : "days"}`;
}

export function streakText(days: number) {
  return `${days}-day streak`;
}

/** "Mon 7" style label for a local date ("2026-12-07"), without time zone shifts. */
export function weekdayInitial(isoDate: string) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString("en-US", {
    weekday: "narrow",
    timeZone: "UTC",
  });
}

export function weekdayName(isoDate: string) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString("en-US", {
    weekday: "long",
    timeZone: "UTC",
  });
}
