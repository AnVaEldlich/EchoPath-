import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { meQueryKey } from "@/features/identity/api/use-me";
import { api, unwrap, type Schemas } from "@/lib/api";

import { profileQueryKey } from "./use-onboarding";

export type Placement = Schemas["PlacementOut"];
export type PlacementItem = Schemas["PlacementItemOut"];
export type PlacementResult = Schemas["PlacementResultOut"];
export type PlacementAnswerBody = Schemas["PlacementAnswerIn"];

export const placementQueryKey = ["onboarding", "placement"] as const;

/** The latest placement test. Fails with a 404 `placement_not_found` ApiError before the first one. */
export function usePlacement() {
  return useQuery({
    queryKey: placementQueryKey,
    queryFn: () => unwrap(api.GET("/api/v1/onboarding/placement")),
  });
}

export function useStartPlacement() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(api.POST("/api/v1/onboarding/placement")),
    onSuccess: (placement) => queryClient.setQueryData(placementQueryKey, placement),
  });
}

export function useAnswerPlacement(testId: string) {
  return useMutation({
    mutationFn: (body: PlacementAnswerBody) =>
      unwrap(
        api.POST("/api/v1/onboarding/placement/{test_id}/answers", {
          params: { path: { test_id: testId } },
          body,
        }),
      ),
  });
}

/** Finishing or skipping changes the account status, the profile and the path. */
function useFinishing() {
  const queryClient = useQueryClient();
  return (placement: Placement) => {
    queryClient.setQueryData(placementQueryKey, placement);
    void queryClient.invalidateQueries({ queryKey: meQueryKey });
    void queryClient.invalidateQueries({ queryKey: profileQueryKey });
    void queryClient.invalidateQueries({ queryKey: ["learning"] });
  };
}

export function useCompletePlacement(testId: string) {
  const onSuccess = useFinishing();
  return useMutation({
    mutationFn: () =>
      unwrap(
        api.POST("/api/v1/onboarding/placement/{test_id}/complete", {
          params: { path: { test_id: testId } },
        }),
      ),
    onSuccess,
  });
}

export function useSkipPlacement() {
  const onSuccess = useFinishing();
  return useMutation({
    mutationFn: () => unwrap(api.POST("/api/v1/onboarding/placement/skip")),
    onSuccess,
  });
}
