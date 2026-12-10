import { useQuery } from "@tanstack/react-query";

import { api, unwrap, type Schemas } from "@/lib/api";

export type GamificationSummary = Schemas["SummaryOut"];
export type ActivityDay = Schemas["DayOut"];

export function useGamificationSummary() {
  return useQuery({
    queryKey: ["gamification", "summary"],
    queryFn: () => unwrap(api.GET("/api/v1/gamification/summary")),
    // XP, goal and streak change with every lesson: always refresh when a screen shows them.
    staleTime: 0,
  });
}
