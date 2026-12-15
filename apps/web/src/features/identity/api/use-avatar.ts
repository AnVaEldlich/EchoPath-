import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api, unwrap } from "@/lib/api";
import { squareImage } from "@/lib/image/square-image";
import { putToStorage } from "@/lib/storage-upload";

import { meQueryKey } from "./use-me";

/** Crops the picked image, uploads it to storage and makes it the profile photo. */
export function useChangeAvatar() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (file: File) => {
      const photo = await squareImage(file);
      const type = photo.type === "image/jpeg" ? "image/jpeg" : "image/webp";
      const upload = await unwrap(
        api.POST("/api/v1/me/avatar/uploads", { body: { content_type: type, size_bytes: photo.size } }),
      );
      await putToStorage(upload.upload_url, upload.headers, photo);
      return unwrap(api.PUT("/api/v1/me/avatar", { body: { upload_id: upload.upload_id } }));
    },
    onSuccess: (user) => queryClient.setQueryData(meQueryKey, user),
  });
}

export function useRemoveAvatar() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(api.DELETE("/api/v1/me/avatar")),
    onSuccess: (user) => queryClient.setQueryData(meQueryKey, user),
  });
}
