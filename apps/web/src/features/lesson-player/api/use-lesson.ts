import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, unwrap, type Schemas } from "@/lib/api";

export type Lesson = Schemas["LessonOut"];
export type Exercise = Schemas["ExerciseOut"];
export type AttemptBody = Schemas["AttemptIn"];
export type AttemptResult = Schemas["AttemptOut"];
export type LessonResult = Schemas["LessonResultOut"];

export function useLesson(lessonId: string) {
  return useQuery({
    queryKey: ["learning", "lesson", lessonId],
    queryFn: () =>
      unwrap(api.GET("/api/v1/learning/lessons/{lesson_id}", { params: { path: { lesson_id: lessonId } } })),
    // Always start from the server's resume point, and never reload mid-lesson.
    gcTime: 0,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    retry: false,
  });
}

export function useRecordAttempt() {
  return useMutation({
    mutationFn: (body: AttemptBody) => unwrap(api.POST("/api/v1/learning/attempts", { body })),
  });
}

export function useCompleteLesson(lessonId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () =>
      unwrap(
        api.POST("/api/v1/learning/lessons/{lesson_id}/complete", {
          params: { path: { lesson_id: lessonId } },
        }),
      ),
    // The path shows the new lesson states and hours.
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["learning", "path"] }),
  });
}
