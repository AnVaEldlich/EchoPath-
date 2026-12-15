import { useQuery } from "@tanstack/react-query";

import { api, unwrap, type Schemas } from "@/lib/api";

export type LearningPath = Schemas["PathOut"];
export type PathStage = Schemas["PathStageOut"];
export type PathLesson = Schemas["PathLessonOut"];

export const pathQueryKey = ["learning", "path"] as const;

export function useLearningPath() {
  return useQuery({
    queryKey: pathQueryKey,
    queryFn: () => unwrap(api.GET("/api/v1/learning/path")),
  });
}
