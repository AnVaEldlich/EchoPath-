"use client";

import { useState } from "react";
import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";
import { ChoiceGroup } from "@/components/shared/choice-group";
import { SelectField } from "@/components/shared/select-field";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError } from "@/lib/api";

import {
  type DailyGoalMinutes,
  type LearnerProfile,
  type OnboardingOptions,
  type ProfileUpdateBody,
  useUpdateProfile,
} from "../api/use-onboarding";
import { TARGET_LEVEL_TEXT, monthsText, subdomainLabel } from "./labels";

type Values = Pick<LearnerProfile, "domain" | "subdomain" | "target_level" | "daily_goal_minutes"> & {
  goal: string;
};

function initialValues(profile: LearnerProfile): Values {
  return {
    domain: profile.domain,
    subdomain: profile.subdomain,
    target_level: profile.target_level,
    daily_goal_minutes: profile.daily_goal_minutes,
    goal: profile.goal ?? "",
  };
}

/** Only the fields that changed: the API keeps everything else. */
function changes(profile: LearnerProfile, values: Values): ProfileUpdateBody {
  const body: ProfileUpdateBody = {};
  if (values.domain !== profile.domain || values.subdomain !== profile.subdomain) {
    if (values.domain !== profile.domain) body.domain = values.domain;
    body.subdomain = values.subdomain;
  }
  if (values.target_level !== profile.target_level) body.target_level = values.target_level;
  if (values.daily_goal_minutes !== profile.daily_goal_minutes) {
    body.daily_goal_minutes = values.daily_goal_minutes;
  }
  if (values.goal.trim() !== (profile.goal ?? "")) body.goal = values.goal.trim() || null;
  return body;
}

export function LearningSettingsForm({
  profile,
  options,
}: {
  profile: LearnerProfile;
  options: OnboardingOptions;
}) {
  const updateProfile = useUpdateProfile();
  const [values, setValues] = useState<Values>(() => initialValues(profile));
  const [error, setError] = useState<string | null>(null);
  const domain = options.domains.find((d) => d.id === values.domain);
  const body = changes(profile, values);
  const dirty = Object.keys(body).length > 0;
  const subdomainValid = Boolean(domain?.subdomains.includes(values.subdomain));

  const set = (patch: Partial<Values>) => setValues((current) => ({ ...current, ...patch }));

  async function save(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      const saved = await updateProfile.mutateAsync(body);
      setValues(initialValues(saved));
      toast.success("Learning plan saved");
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "We couldn't save your plan.");
    }
  }

  return (
    <form onSubmit={save} noValidate className="grid gap-6">
      {options.domains.length > 1 ? (
        <SelectField
          id="domain"
          label="Area"
          value={values.domain}
          onChange={(event) => set({ domain: event.target.value, subdomain: "" })}
          options={options.domains.map((d) => ({ value: d.id, label: d.title }))}
          hint="Changing area keeps your hours and stage; new lessons use the new area."
        />
      ) : null}
      {domain ? (
        <ChoiceGroup
          name="subdomain"
          legend={`Your role in ${domain.title}`}
          columns={3}
          value={values.subdomain}
          onChange={(subdomain) => set({ subdomain })}
          choices={domain.subdomains.map((id) => ({ value: id, label: subdomainLabel(id) }))}
        />
      ) : null}
      <ChoiceGroup
        name="target_level"
        legend="Target level"
        columns={2}
        value={values.target_level}
        onChange={(target_level) => set({ target_level })}
        choices={options.target_levels.map((level) => ({
          value: level,
          label: TARGET_LEVEL_TEXT[level].title,
          hint: TARGET_LEVEL_TEXT[level].hint,
        }))}
      />
      <ChoiceGroup<DailyGoalMinutes>
        name="daily_goal_minutes"
        legend="Daily goal"
        columns={3}
        value={values.daily_goal_minutes}
        onChange={(daily_goal_minutes) => set({ daily_goal_minutes })}
        choices={options.daily_goals.map((goal) => ({
          value: goal.minutes,
          label: `${goal.minutes} min`,
          hint: `${values.target_level} in ~${
            values.target_level === "C2" ? goal.months_to_c2 : goal.months_to_c1
          } mo`,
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
          value={values.goal}
          onChange={(event) => set({ goal: event.target.value })}
        />
      </div>
      <p className="rounded-2xl bg-secondary px-4 py-3 text-sm text-secondary-foreground">
        At {profile.daily_goal_minutes} minutes a day you reach{" "}
        <strong>{profile.estimate.target_level}</strong> in{" "}
        <strong>{monthsText(profile.estimate.months)}</strong> ({profile.estimate.hours} hours of
        practice from B1). After the placement test this will count from your stage.
      </p>
      {error ? (
        <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
          {error}
        </p>
      ) : null}
      <ActionButton type="submit" disabled={!dirty || !subdomainValid || updateProfile.isPending}>
        {updateProfile.isPending ? "Saving…" : "Save learning plan"}
      </ActionButton>
    </form>
  );
}
