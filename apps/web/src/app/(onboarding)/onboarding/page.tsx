"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ErrorScreen, LoadingScreen } from "@/components/shared/status-screens";
import { useMe } from "@/features/identity/api/use-me";
import { useLearnerProfile, useOnboardingOptions } from "@/features/onboarding/api/use-onboarding";
import { OnboardingWizard } from "@/features/onboarding/components/onboarding-wizard";
import { ApiError } from "@/lib/api";

export default function OnboardingPage() {
  const router = useRouter();
  const options = useOnboardingOptions();
  const profile = useLearnerProfile();
  const me = useMe();
  const status = me.data?.status;
  const sessionExpired = [options.error, profile.error].some(
    (error) => error instanceof ApiError && error.status === 401,
  );
  const hasProfile = Boolean(profile.data);
  const profileMissing = profile.error instanceof ApiError && profile.error.status === 404;
  // A refetch (e.g. on window focus) clears the 404 while it runs. Remember it, or the wizard
  // would unmount and lose what the learner already chose.
  const [wasMissing, setWasMissing] = useState(false);
  if (profileMissing && !wasMissing) setWasMissing(true);

  useEffect(() => {
    if (sessionExpired) router.replace("/login?next=%2Fonboarding");
    else if (hasProfile && status) router.replace(status === "active" ? "/learn" : "/onboarding/placement");
  }, [sessionExpired, hasProfile, status, router]);

  if ((options.error || (profile.error && !profileMissing)) && !sessionExpired) {
    return (
      <ErrorScreen
        what="the setup"
        onRetry={() => {
          void options.refetch();
          void profile.refetch();
        }}
      />
    );
  }
  if (!options.data || !(profileMissing || wasMissing)) return <LoadingScreen />;
  return <OnboardingWizard options={options.data} />;
}
