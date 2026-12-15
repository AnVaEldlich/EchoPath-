import { type QueryClient, useInfiniteQuery, useMutation, useQueryClient } from "@tanstack/react-query";

import { api, unwrap, type Schemas } from "@/lib/api";
import { putToStorage } from "@/lib/storage-upload";

export type Recording = Schemas["RecordingOut"];

export const recordingsQueryKey = ["speech", "recordings"] as const;

export function useRecordings() {
  return useInfiniteQuery({
    queryKey: recordingsQueryKey,
    initialPageParam: undefined as string | undefined,
    queryFn: ({ pageParam }) =>
      unwrap(api.GET("/api/v1/speech/recordings", { params: { query: { cursor: pageParam, limit: 10 } } })),
    getNextPageParam: (page) => page.next_cursor ?? undefined,
  });
}

export function useDeleteRecording() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      unwrap(api.DELETE("/api/v1/speech/recordings/{recording_id}", { params: { path: { recording_id: id } } })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: recordingsQueryKey }),
  });
}

/** A short-lived URL (it expires in minutes, so ask again instead of keeping it). */
export function fetchRecordingUrl(id: string, download = false) {
  return unwrap(
    api.GET("/api/v1/speech/recordings/{recording_id}/url", {
      params: { path: { recording_id: id }, query: { download } },
    }),
  );
}

export type NewRecording = {
  blob: Blob;
  seconds: number;
  exerciseId: string;
};

/**
 * Saves the learner's take in their profile: announce it, upload straight to storage, confirm.
 * Plain function (not a hook) so it keeps going after the exercise screen is gone.
 */
export async function saveRecording(queryClient: QueryClient, { blob, seconds, exerciseId }: NewRecording) {
  const upload = await unwrap(
    api.POST("/api/v1/speech/uploads", {
      body: {
        mime_type: blob.type || "audio/webm",
        size_bytes: blob.size,
        duration_seconds: Math.max(0.1, Math.round(seconds * 10) / 10),
        exercise_id: exerciseId,
      },
    }),
  );
  await putToStorage(upload.upload_url, upload.headers, blob);
  await unwrap(
    api.POST("/api/v1/speech/recordings/{recording_id}/complete", {
      params: { path: { recording_id: upload.recording_id } },
    }),
  );
  await queryClient.invalidateQueries({ queryKey: recordingsQueryKey });
}
