import type { Metadata } from "next";
import Link from "next/link";

import { ActionButton } from "@/components/shared/action-button";
import { Logo } from "@/components/shared/logo";

export const metadata: Metadata = { title: "Page not found" };

export default function NotFound() {
  return (
    <main className="grid flex-1 place-items-center px-4 py-12">
      <div className="flex max-w-sm flex-col items-center gap-4 text-center">
        <Logo />
        <h1 className="text-2xl font-extrabold">We can&apos;t find that page</h1>
        <p className="text-muted-foreground">The link may be old or mistyped.</p>
        <ActionButton asChild className="w-full">
          <Link href="/learn">Go to my path</Link>
        </ActionButton>
      </div>
    </main>
  );
}
