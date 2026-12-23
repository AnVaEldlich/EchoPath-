"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";
import { ApiError } from "@/lib/api";

import { useDeleteAccount } from "../api/use-account";
import { deleteAccountSchema, type DeleteAccountValues } from "../schemas";
import { FormField } from "./form-field";

/** Two steps: the button explains what goes away, then the password confirms it. */
export function DeleteAccountForm() {
  const router = useRouter();
  const deleteAccount = useDeleteAccount();
  const [open, setOpen] = useState(false);
  const form = useForm<DeleteAccountValues>({
    resolver: zodResolver(deleteAccountSchema),
    defaultValues: { password: "" },
  });
  const { errors, isSubmitting } = form.formState;

  const onSubmit = form.handleSubmit(async (values) => {
    try {
      await deleteAccount.mutateAsync(values);
      toast.success("Your account was deleted.");
      router.replace("/");
    } catch (error) {
      if (error instanceof ApiError && error.code === "wrong_password") {
        form.setError("password", { message: error.message });
        return;
      }
      form.setError("root", {
        message: error instanceof ApiError ? error.message : "We couldn't delete your account. Try again.",
      });
    }
  });

  if (!open) {
    return (
      <ActionButton type="button" tone="secondary" onClick={() => setOpen(true)}>
        Delete my account
      </ActionButton>
    );
  }

  return (
    <form
      onSubmit={onSubmit}
      noValidate
      aria-labelledby="delete-account-title"
      className="grid gap-5 rounded-3xl border-2 border-destructive/40 bg-destructive/5 p-5"
    >
      <div className="grid gap-2">
        <p id="delete-account-title" className="font-extrabold">
          This deletes everything, for good
        </p>
        <p className="text-sm text-muted-foreground">
          Your progress, streak, XP, answers, recordings and profile photo are removed right away and can&apos;t
          be recovered. Download your data first if you want a copy.
        </p>
      </div>
      <FormField
        id="delete_password"
        label="Your password"
        type="password"
        autoComplete="current-password"
        error={errors.password?.message}
        {...form.register("password")}
      />
      {errors.root ? (
        <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
          {errors.root.message}
        </p>
      ) : null}
      <div className="flex flex-col gap-3 sm:flex-row">
        <ActionButton type="submit" tone="danger" disabled={isSubmitting}>
          {isSubmitting ? "Deleting…" : "Delete everything"}
        </ActionButton>
        <ActionButton
          type="button"
          tone="secondary"
          disabled={isSubmitting}
          onClick={() => {
            form.reset();
            setOpen(false);
          }}
        >
          Keep my account
        </ActionButton>
      </div>
    </form>
  );
}
