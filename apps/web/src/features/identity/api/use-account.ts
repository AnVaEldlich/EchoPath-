import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api, unwrap, type Schemas } from "@/lib/api";

import { meQueryKey } from "./use-me";

export type UserUpdateBody = Schemas["UserUpdateIn"];
export type ChangePasswordBody = Schemas["ChangePasswordIn"];

export function useUpdateMe() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: UserUpdateBody) => unwrap(api.PATCH("/api/v1/me", { body })),
    onSuccess: (user) => queryClient.setQueryData(meQueryKey, user),
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (body: ChangePasswordBody) =>
      unwrap(api.POST("/api/v1/auth/change-password", { body })),
  });
}
