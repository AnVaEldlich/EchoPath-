"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMemo } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";
import { SelectField } from "@/components/shared/select-field";
import { ApiError, type Schemas } from "@/lib/api";
import { applyApiFieldErrors } from "@/lib/form-errors";

import { useUpdateMe } from "../api/use-account";
import { accountSchema, type AccountValues } from "../schemas";
import { FormField } from "./form-field";

const FIELDS = ["display_name", "timezone", "explanation_language"] as const;

function timezoneOptions(current: string) {
  const zones = new Set<string>(Intl.supportedValuesOf?.("timeZone") ?? []);
  zones.add(current);
  return [...zones].sort().map((zone) => ({ value: zone, label: zone.replace(/_/g, " ") }));
}

function formatStart(iso: string, timezone: string) {
  return new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: timezone,
  }).format(new Date(iso));
}

export function AccountSettingsForm({ user }: { user: Schemas["UserOut"] }) {
  const updateMe = useUpdateMe();
  const zones = useMemo(() => timezoneOptions(user.timezone), [user.timezone]);
  const form = useForm<AccountValues>({
    resolver: zodResolver(accountSchema),
    values: {
      display_name: user.display_name,
      timezone: user.pending_timezone ?? user.timezone,
      explanation_language: user.explanation_language,
    },
  });
  const { errors, isSubmitting, isDirty } = form.formState;

  const onSubmit = form.handleSubmit(async (values) => {
    const changed = Object.fromEntries(
      FIELDS.filter((field) => form.formState.dirtyFields[field]).map((field) => [field, values[field]]),
    );
    try {
      await updateMe.mutateAsync(changed);
      toast.success("Account saved");
    } catch (error) {
      if (applyApiFieldErrors(error, form.setError, FIELDS)) return;
      form.setError("root", {
        message: error instanceof ApiError ? error.message : "We couldn't save your account.",
      });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="grid gap-5">
      <FormField
        id="display_name"
        label="Name"
        autoComplete="given-name"
        error={errors.display_name?.message}
        {...form.register("display_name")}
      />
      <FormField id="email" label="Email" value={user.email} readOnly disabled />
      <SelectField
        id="timezone"
        label="Time zone"
        options={zones}
        error={errors.timezone?.message}
        hint={
          user.pending_timezone && user.pending_timezone_from
            ? `${user.pending_timezone.replace(/_/g, " ")} starts on ${formatStart(
                user.pending_timezone_from,
                user.timezone,
              )}, so today's streak stays safe.`
            : "Your day (and your streak) follows this time zone."
        }
        {...form.register("timezone")}
      />
      <SelectField
        id="explanation_language"
        label="Explanations in"
        options={[
          { value: "en", label: "English" },
          { value: "es", label: "Español" },
        ]}
        {...form.register("explanation_language")}
      />
      {errors.root ? (
        <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
          {errors.root.message}
        </p>
      ) : null}
      <ActionButton type="submit" disabled={!isDirty || isSubmitting}>
        {isSubmitting ? "Saving…" : "Save account"}
      </ActionButton>
    </form>
  );
}
