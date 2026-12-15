"use client";

import { AppShell } from "@/components/shared/app-shell";
import { SettingsSection } from "@/components/shared/settings-section";
import { LoadingScreen } from "@/components/shared/status-screens";
import { ProgressOverview } from "@/features/gamification/components/progress-overview";
import { AccountSettingsForm } from "@/features/identity/components/account-settings-form";
import { AvatarEditor } from "@/features/identity/components/avatar-editor";
import { ChangePasswordForm } from "@/features/identity/components/change-password-form";
import { DeleteAccountForm } from "@/features/identity/components/delete-account-form";
import { CurrentStage } from "@/features/learning/components/current-stage";
import { ResetStage } from "@/features/learning/components/reset-stage";
import { useOnboardingOptions } from "@/features/onboarding/api/use-onboarding";
import { subdomainLabel } from "@/features/onboarding/components/labels";
import { LearningSettingsForm } from "@/features/onboarding/components/learning-settings-form";
import { PlacementCard } from "@/features/onboarding/components/placement-card";
import { ExportDataButton } from "@/features/privacy/components/export-data-button";
import { RecordingsSection } from "@/features/speech/components/recordings-section";

/** Progress (read only), then account, learning plan and password, each saved on its own. */
export default function ProfilePage() {
  const options = useOnboardingOptions();

  return (
    <AppShell>
      {({ user, profile }) => (
        <div className="mx-auto flex w-full max-w-2xl flex-col gap-6 px-4 py-8">
          <header className="flex items-center gap-4">
            <AvatarEditor user={user} />
            <div>
              <h1 className="text-2xl font-extrabold">{user.display_name}</h1>
              <p className="text-muted-foreground">
                {profile.domain_title} · {subdomainLabel(profile.subdomain)} · Goal {profile.target_level}
              </p>
            </div>
          </header>

          <SettingsSection id="progress-title" title="Your progress" description="Streak, XP and practice time so far.">
            <div className="grid gap-4">
              <CurrentStage />
              <ProgressOverview />
              <ResetStage />
            </div>
          </SettingsSection>

          <SettingsSection
            id="recordings-title"
            title="Your recordings"
            description="The spoken answers you saved in your lessons. Listen again, download or share them."
          >
            <RecordingsSection />
          </SettingsSection>

          <SettingsSection
            id="learning-title"
            title="Learning plan"
            description="Your field, your target level and how much you practise each day."
          >
            <div className="grid gap-6">
              <PlacementCard />
              {options.data ? (
                <LearningSettingsForm profile={profile} options={options.data} />
              ) : (
                <LoadingScreen />
              )}
            </div>
          </SettingsSection>

          <SettingsSection id="account-title" title="Account" description="Your name, time zone and language.">
            <AccountSettingsForm user={user} />
          </SettingsSection>

          <SettingsSection
            id="password-title"
            title="Password"
            description="Changing it signs you out on every other device."
          >
            <ChangePasswordForm />
          </SettingsSection>

          <SettingsSection
            id="data-title"
            title="Your data"
            description="Take a copy of everything we keep about you, or delete your account."
          >
            <div className="grid gap-6">
              <ExportDataButton />
              <DeleteAccountForm />
            </div>
          </SettingsSection>
        </div>
      )}
    </AppShell>
  );
}
