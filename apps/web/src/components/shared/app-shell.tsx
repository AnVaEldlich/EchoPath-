"use client";

import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useEffect } from "react";

import { Logo } from "@/components/shared/logo";
import { ErrorScreen, LoadingScreen } from "@/components/shared/status-screens";
import { StreakBadge } from "@/features/gamification/components/streak-badge";
import { useMe } from "@/features/identity/api/use-me";
import { UserMenu } from "@/features/identity/components/user-menu";
import { type LearnerProfile, useLearnerProfile } from "@/features/onboarding/api/use-onboarding";
import { ApiError, type Schemas } from "@/lib/api";

export type ShellContext = { user: Schemas["UserOut"]; profile: LearnerProfile };

function isApiError(error: unknown, status: number): error is ApiError {
  return error instanceof ApiError && error.status === status;
}

/**
 * Layout for signed-in screens: top bar with streak and account, then the page.
 * Sends the user to /login when the session is gone, to /onboarding until the profile exists,
 * and to the placement test until it is done or skipped.
 */
export function AppShell({ children }: { children: (context: ShellContext) => ReactNode }) {
  const me = useMe();
  const profile = useLearnerProfile();
  const router = useRouter();
  const pathname = usePathname();
  const sessionExpired = isApiError(me.error, 401) || isApiError(profile.error, 401);
  const needsOnboarding = isApiError(profile.error, 404);
  // Until the placement test is done (or skipped) there is no path to show.
  const needsPlacement = Boolean(me.data && me.data.status !== "active");

  useEffect(() => {
    if (sessionExpired) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    else if (needsOnboarding) router.replace("/onboarding");
    else if (needsPlacement) router.replace("/onboarding/placement");
  }, [sessionExpired, needsOnboarding, needsPlacement, router, pathname]);

  const failed = me.error ?? profile.error;
  if (failed && !sessionExpired && !needsOnboarding) {
    return (
      <ErrorScreen
        onRetry={() => {
          void me.refetch();
          void profile.refetch();
        }}
      />
    );
  }
  if (!me.data || !profile.data || needsPlacement) return <LoadingScreen />;

  return (
    <div className="flex flex-1 flex-col">
      <header className="sticky top-0 z-10 border-b-2 bg-background/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between px-4">
          <Logo href="/learn" />
          <div className="flex items-center gap-4">
            <StreakBadge />
            <UserMenu displayName={me.data.display_name} avatarUrl={me.data.avatar_url} />
          </div>
        </div>
      </header>
      <main className="flex-1">{children({ user: me.data, profile: profile.data })}</main>
    </div>
  );
}
