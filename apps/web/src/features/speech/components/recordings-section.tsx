"use client";

import { Mic } from "lucide-react";

import { Button } from "@/components/ui/button";

import { useRecordings } from "../api/use-recordings";
import { RecordingItem } from "./recording-item";

/** Every spoken answer the learner saved, newest first. */
export function RecordingsSection() {
  const recordings = useRecordings();
  const items = recordings.data?.pages.flatMap((page) => page.items) ?? [];

  if (recordings.isPending) return <p className="text-muted-foreground">Loading your recordings…</p>;
  if (recordings.isError) {
    return (
      <div role="alert" className="flex flex-col items-start gap-2">
        <p className="font-bold">We couldn&apos;t load your recordings.</p>
        <Button variant="outline" onClick={() => void recordings.refetch()}>
          Try again
        </Button>
      </div>
    );
  }
  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center gap-2 rounded-2xl border-2 border-dashed p-6 text-center">
        <Mic className="size-8 text-muted-foreground" aria-hidden />
        <p className="font-bold">No recordings yet</p>
        <p className="max-w-sm text-sm text-muted-foreground">
          When you check a spoken answer in a lesson, your recording is saved here so you can listen to it again.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      <ul className="flex flex-col gap-3">
        {items.map((recording) => (
          <RecordingItem key={recording.id} recording={recording} />
        ))}
      </ul>
      {recordings.hasNextPage ? (
        <Button
          variant="outline"
          className="self-center"
          disabled={recordings.isFetchingNextPage}
          onClick={() => void recordings.fetchNextPage()}
        >
          {recordings.isFetchingNextPage ? "Loading…" : "Show older recordings"}
        </Button>
      ) : null}
    </div>
  );
}
