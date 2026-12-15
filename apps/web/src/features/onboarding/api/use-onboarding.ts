import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, unwrap, type Schemas } from "@/lib/api";

export type OnboardingOptions = Schemas["OnboardingOptionsOut"];
export type LearnerProfile = Schemas["ProfileOut"];
export type ProfileBody = Schemas["ProfileIn"];
export type ProfileUpdateBody = Schemas["ProfileUpdateIn"];
export type DailyGoalMinutes = NonNullable<ProfileBody["daily_goal_minutes"]>;

export const profileQueryKey = ["onboarding", "profile"] as const;

export function useOnboardingOptions() {
  return useQuery({
    queryKey: ["onboarding", "options"],
    queryFn: () => unwrap(api.GET("/api/v1/onboarding/options")),
    staleTime: 60 * 60 * 1000,
  });
}

/** The learner's profile. Fails with a 404 `profile_not_found` ApiError before onboarding. */
export function useLearnerProfile() {
  return useQuery({
    queryKey: profileQueryKey,
    queryFn: () => unwrap(api.GET("/api/v1/onboarding/profile")),
  });
}

export function useSaveProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: ProfileBody) => unwrap(api.PUT("/api/v1/onboarding/profile", { body })),
    onSuccess: (profile) => queryClient.setQueryData(profileQueryKey, profile),
  });
}

export function useUpdateProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: ProfileUpdateBody) =>
      unwrap(api.PATCH("/api/v1/onboarding/profile", { body })),
    onSuccess: (profile) => queryClient.setQueryData(profileQueryKey, profile),
  });
}
