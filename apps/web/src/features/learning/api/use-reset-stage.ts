import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api, unwrap } from "@/lib/api";

/** Starts the current stage again; every path and lesson the learner sees changes. */
export function useResetStage() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (stageId: string) =>
      unwrap(api.POST("/api/v1/learning/stages/{stage_id}/reset", { params: { path: { stage_id: stageId } } })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["learning"] }),
  });
}
