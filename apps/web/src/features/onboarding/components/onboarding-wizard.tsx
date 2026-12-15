"use client";

import { ArrowLeft } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { ActionButton } from "@/components/shared/action-button";
import { ChoiceGroup } from "@/components/shared/choice-group";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { useUpdateMe } from "@/features/identity/api/use-account";
import { ApiError } from "@/lib/api";
import { fadeUp } from "@/lib/motion";

import {
  type DailyGoalMinutes,
  type OnboardingOptions,
  type ProfileBody,
  useSaveProfile,
} from "../api/use-onboarding";
import { LANGUAGE_TEXT, TARGET_LEVEL_TEXT, monthsText, subdomainLabel } from "./labels";

type Language = keyof typeof LANGUAGE_TEXT;
type Draft = Pick<Partial<ProfileBody>, "domain" | "subdomain" | "goal"> & {
  target_level: NonNullable<ProfileBody["target_level"]>;
  daily_goal_minutes: DailyGoalMinutes;
  language: Language;
};

const STEPS = [
  { title: "What do you work on?", subtitle: "Lessons and conversations will use your field." },
  { title: "How far do you want to go?", subtitle: "You can change your goal any time." },
  { title: "How much will you practise each day?", subtitle: "Minutes of practice. Each lesson you finish counts its time." },
  { title: "Last details", subtitle: "How Echo should explain things to you." },
] as const;

export function OnboardingWizard({ options }: { options: OnboardingOptions }) {
  const router = useRouter();
  const saveProfile = useSaveProfile();
  const updateMe = useUpdateMe();
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft>({
    domain: options.domains.length === 1 ? options.domains[0].id : undefined,
    target_level: "C1",
    daily_goal_minutes: 20,
    language: "en",
  });

  const domain = options.domains.find((d) => d.id === draft.domain);
  const canContinue = [
    Boolean(draft.domain && draft.subdomain),
    Boolean(draft.target_level),
    Boolean(draft.daily_goal_minutes),
    true,
  ][step];
  const isLast = step === STEPS.length - 1;
  const pending = saveProfile.isPending || updateMe.isPending;

  const update = (patch: Partial<Draft>) => setDraft((current) => ({ ...current, ...patch }));

  async function finish() {
    setError(null);
    try {
      await saveProfile.mutateAsync({
        domain: draft.domain!,
        subdomain: draft.subdomain!,
        target_level: draft.target_level,
        daily_goal_minutes: draft.daily_goal_minutes,
        goal: draft.goal?.trim() || null,
      });
      await updateMe.mutateAsync({ explanation_language: draft.language });
      router.replace("/onboarding/placement");
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "We couldn't save your profile.");
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-lg flex-1 flex-col gap-6 px-4 py-6">
      <div className="flex items-center gap-3">
        <Button
          variant="ghost"
          size="icon-lg"
          aria-label="Back"
          disabled={step === 0 || pending}
          onClick={() => setStep((s) => s - 1)}
        >
          <ArrowLeft />
        </Button>
        <Progress
          value={((step + 1) / STEPS.length) * 100}
          className="h-3"
          aria-label={`Step ${step + 1} of ${STEPS.length}`}
        />
      </div>

      <AnimatePresence mode="wait">
        <motion.section
          key={step}
          variants={fadeUp}
          initial="hidden"
          animate="visible"
          exit="hidden"
          aria-labelledby="step-title"
          className="flex flex-col gap-6"
        >
          <header>
            <h1 id="step-title" className="text-2xl font-extrabold">
              {STEPS[step].title}
            </h1>
            <p className="mt-1 text-muted-foreground">{STEPS[step].subtitle}</p>
          </header>

          {step === 0 ? (
            <>
              {options.domains.length > 1 ? (
                <ChoiceGroup
                  name="domain"
                  legend="Area"
                  columns={2}
                  value={draft.domain}
                  onChange={(id) => update({ domain: id, subdomain: undefined })}
                  choices={options.domains.map((d) => ({ value: d.id, label: d.title }))}
                />
              ) : (
                <p className="rounded-2xl bg-secondary px-4 py-3 font-bold text-secondary-foreground">
                  {domain?.title ?? "No areas available yet"}
                  <span className="block text-sm font-normal">More areas are coming soon.</span>
                </p>
              )}
              {domain ? (
                <ChoiceGroup
                  name="subdomain"
                  legend="Your role"
                  columns={3}
                  value={draft.subdomain}
                  onChange={(subdomain) => update({ subdomain })}
                  choices={domain.subdomains.map((id) => ({ value: id, label: subdomainLabel(id) }))}
                />
              ) : null}
            </>
          ) : null}

          {step === 1 ? (
            <ChoiceGroup
              name="target_level"
              legend="Target level"
              hideLegend
              value={draft.target_level}
              onChange={(target_level) => update({ target_level })}
              choices={options.target_levels.map((level) => ({
                value: level,
                label: TARGET_LEVEL_TEXT[level].title,
                hint: TARGET_LEVEL_TEXT[level].hint,
              }))}
            />
          ) : null}

          {step === 2 ? (
            <ChoiceGroup<DailyGoalMinutes>
              name="daily_goal_minutes"
              legend="Daily goal"
              hideLegend
              value={draft.daily_goal_minutes}
              onChange={(daily_goal_minutes) => update({ daily_goal_minutes })}
              choices={options.daily_goals.map((goal) => ({
                value: goal.minutes,
                label: `${goal.minutes} min a day`,
                hint: `${draft.target_level ?? "C1"} from B1 in ${monthsText(
                  draft.target_level === "C2" ? goal.months_to_c2 : goal.months_to_c1,
                )}`,
              }))}
            />
          ) : null}

          {step === 3 ? (
            <>
              <ChoiceGroup<Language>
                name="language"
                legend="Explanations in"
                columns={2}
                value={draft.language}
                onChange={(language) => update({ language })}
                choices={(Object.keys(LANGUAGE_TEXT) as Language[]).map((language) => ({
                  value: language,
                  label: LANGUAGE_TEXT[language].title,
                  hint: LANGUAGE_TEXT[language].hint,
                }))}
              />
              <div className="grid gap-2">
                <Label htmlFor="goal" className="font-bold">
                  Your goal <span className="font-normal text-muted-foreground">(optional)</span>
                </Label>
                <Input
                  id="goal"
                  maxLength={200}
                  placeholder="e.g. Lead my team's stand-ups in English"
                  className="h-12 rounded-xl border-2 px-4 text-base"
                  value={draft.goal ?? ""}
                  onChange={(event) => update({ goal: event.target.value })}
                />
              </div>
            </>
          ) : null}
        </motion.section>
      </AnimatePresence>

      <div className="mt-auto grid gap-3">
        {error ? (
          <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
            {error}
          </p>
        ) : null}
        <ActionButton
          disabled={!canContinue || pending}
          onClick={() => (isLast ? void finish() : setStep((s) => s + 1))}
        >
          {isLast ? (pending ? "Saving…" : "Start my path") : "Continue"}
        </ActionButton>
      </div>
    </div>
  );
}
