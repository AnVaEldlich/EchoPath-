"use client";

import { Flame, Loader2 } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useEffect } from "react";

import { ActionButton } from "@/components/shared/action-button";
import { Logo } from "@/components/shared/logo";
import { useMe } from "@/features/identity/api/use-me";
import { UserMenu } from "@/features/identity/components/user-menu";
import { ApiError } from "@/lib/api";

/** Layout for signed-in screens: top bar with streak and account, then the page. */
export function AppShell({ children }: { children: (user: { displayName: string }) => ReactNode }) {
  const { data: user, isPending, error, refetch } = useMe();
  const router = useRouter();
  const pathname = usePathname();
  const sessionExpired = error instanceof ApiError && error.status === 401;

  useEffect(() => {
    if (sessionExpired) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [sessionExpired, router, pathname]);

  if (error && !sessionExpired) {
    return (
      <div className="grid flex-1 place-items-center px-4" role="alert">
        <div className="flex max-w-xs flex-col items-center gap-4 text-center">
          <p className="text-lg font-extrabold">We couldn&apos;t load your account.</p>
          <p className="text-sm text-muted-foreground">Check your connection and try again.</p>
          <ActionButton onClick={() => refetch()}>Try again</ActionButton>
        </div>
      </div>
    );
  }

  if (isPending || error) {
    return (
      <div className="grid flex-1 place-items-center" role="status">
        <Loader2 className="size-8 animate-spin text-primary" aria-label="Loading" />
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col">
      <header className="sticky top-0 z-10 border-b-2 bg-background/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between px-4">
          <Logo href="/learn" />
          <div className="flex items-center gap-4">
            <span className="flex items-center gap-1 font-extrabold text-streak" title="Day streak">
              <Flame className="size-6" aria-hidden />
              <span aria-label="Day streak: 0">0</span>
            </span>
            <UserMenu displayName={user.display_name} />
          </div>
        </div>
      </header>
      <main className="flex-1">{children({ displayName: user.display_name })}</main>
    </div>
  );
}
