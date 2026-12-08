import Link from "next/link";

import { cn } from "@/lib/utils";

export function Logo({ className, href = "/" }: { className?: string; href?: string }) {
  return (
    <Link
      href={href}
      className={cn("inline-flex items-center gap-2 text-xl font-extrabold tracking-tight", className)}
      aria-label="EchoPath home"
    >
      <span
        aria-hidden
        className="grid size-9 place-items-center rounded-xl bg-primary text-primary-foreground shadow-[0_3px_0_var(--color-primary-shadow)]"
      >
        <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round">
          <path d="M4 12h2M9 7v10M14 4v16M19 9v6" />
        </svg>
      </span>
      <span>
        Echo<span className="text-primary">Path</span>
      </span>
    </Link>
  );
}
