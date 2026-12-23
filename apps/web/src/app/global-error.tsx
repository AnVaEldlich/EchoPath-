"use client";

import { useEffect } from "react";

import "./globals.css";

/** The root layout itself failed: this replaces the whole document, so it stays plain. */
export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <html lang="en" className="h-full antialiased">
      <body className="grid min-h-full place-items-center px-4">
        <main role="alert" className="flex max-w-sm flex-col items-center gap-4 text-center">
          <h1 className="text-2xl font-extrabold">EchoPath hit a problem</h1>
          <p className="text-muted-foreground">Your progress is saved. Reload to continue.</p>
          <button
            type="button"
            onClick={reset}
            className="h-12 rounded-2xl bg-primary px-6 font-extrabold text-primary-foreground uppercase"
          >
            Reload
          </button>
        </main>
      </body>
    </html>
  );
}
