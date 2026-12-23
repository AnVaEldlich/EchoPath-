"use client";

import Link from "next/link";
import { useEffect } from "react";

import { ActionButton } from "@/components/shared/action-button";

/** A page failed while rendering: the rest of the app keeps working. */
export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <main className="grid flex-1 place-items-center px-4 py-12" role="alert">
      <div className="flex max-w-sm flex-col items-center gap-4 text-center">
        <h1 className="text-2xl font-extrabold">Something went wrong on this page</h1>
        <p className="text-muted-foreground">
          Your progress is saved. Try again, or go back to your path.
          {error.digest ? ` (Reference: ${error.digest})` : ""}
        </p>
        <div className="flex w-full flex-col gap-3">
          <ActionButton onClick={reset}>Try again</ActionButton>
          <ActionButton asChild tone="secondary">
            <Link href="/learn">Go to my path</Link>
          </ActionButton>
        </div>
      </div>
    </main>
  );
}
