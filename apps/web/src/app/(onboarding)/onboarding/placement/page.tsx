"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { ErrorScreen, LoadingScreen } from "@/components/shared/status-screens";
import { useMe } from "@/features/identity/api/use-me";
import { useLearnerProfile } from "@/features/onboarding/api/use-onboarding";
import { PlacementTest } from "@/features/onboarding/components/placement-test";
import { ApiError } from "@/lib/api";

export default function PlacementPage() {
  const router = useRouter();
  const me = useMe();
  const profile = useLearnerProfile();
  const sessionExpired = [me.error, profile.error].some(
    (error) => error instanceof ApiError && error.status === 401,
  );
  const profileMissing = profile.error instanceof ApiError && profile.error.status === 404;

  useEffect(() => {
    if (sessionExpired) router.replace("/login?next=%2Fonboarding%2Fplacement");
    else if (profileMissing) router.replace("/onboarding");
  }, [sessionExpired, profileMissing, router]);

  if ((me.error || profile.error) && !sessionExpired && !profileMissing) {
    return (
      <ErrorScreen
        what="the placement test"
        onRetry={() => {
          void me.refetch();
          void profile.refetch();
        }}
      />
    );
  }
  if (!me.data || !profile.data) return <LoadingScreen />;
  return <PlacementTest alreadyPlaced={me.data.status === "active"} startStage={profile.data.start_stage} />;
}
