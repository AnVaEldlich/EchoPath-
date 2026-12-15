"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";
import { ApiError } from "@/lib/api";
import { applyApiFieldErrors } from "@/lib/form-errors";

import { useChangePassword } from "../api/use-account";
import { changePasswordSchema, type ChangePasswordValues } from "../schemas";
import { FormField } from "./form-field";

const EMPTY: ChangePasswordValues = { current_password: "", new_password: "", confirm_password: "" };

export function ChangePasswordForm() {
  const changePassword = useChangePassword();
  const form = useForm<ChangePasswordValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: EMPTY,
  });
  const { errors, isSubmitting } = form.formState;

  const onSubmit = form.handleSubmit(async ({ current_password, new_password }) => {
    try {
      await changePassword.mutateAsync({ current_password, new_password });
      form.reset(EMPTY);
      toast.success("Password changed. Other devices were signed out.");
    } catch (error) {
      if (applyApiFieldErrors(error, form.setError, ["current_password", "new_password"] as const)) return;
      if (error instanceof ApiError && error.code === "wrong_password") {
        form.setError("current_password", { message: error.message });
        return;
      }
      form.setError("root", {
        message: error instanceof ApiError ? error.message : "We couldn't change your password.",
      });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="grid gap-5">
      <FormField
        id="current_password"
        label="Current password"
        type="password"
        autoComplete="current-password"
        error={errors.current_password?.message}
        {...form.register("current_password")}
      />
      <FormField
        id="new_password"
        label="New password"
        type="password"
        autoComplete="new-password"
        error={errors.new_password?.message}
        {...form.register("new_password")}
      />
      <FormField
        id="confirm_password"
        label="Repeat the new password"
        type="password"
        autoComplete="new-password"
        error={errors.confirm_password?.message}
        {...form.register("confirm_password")}
      />
      {errors.root ? (
        <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
          {errors.root.message}
        </p>
      ) : null}
      <ActionButton type="submit" tone="secondary" disabled={isSubmitting}>
        {isSubmitting ? "Changing…" : "Change password"}
      </ActionButton>
    </form>
  );
}
