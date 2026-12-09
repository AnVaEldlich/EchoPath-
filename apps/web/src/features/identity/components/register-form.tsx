"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";

import { ActionButton } from "@/components/shared/action-button";
import { ApiError } from "@/lib/api";
import { applyApiFieldErrors } from "@/lib/form-errors";

import { useRegister } from "../api/use-session";
import { registerSchema, type RegisterValues } from "../schemas";
import { FormField } from "./form-field";

export function RegisterForm() {
  const router = useRouter();
  const register = useRegister();
  const form = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { display_name: "", email: "", password: "" },
  });
  const { errors, isSubmitting } = form.formState;

  const onSubmit = form.handleSubmit(async (values) => {
    try {
      await register.mutateAsync(values);
      router.replace("/onboarding");
    } catch (error) {
      if (applyApiFieldErrors(error, form.setError, ["display_name", "email", "password"] as const)) return;
      if (error instanceof ApiError && error.code === "email_taken") {
        form.setError("email", { message: error.message });
        return;
      }
      const message = error instanceof ApiError ? error.message : "Could not create your account.";
      form.setError("root", { message });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="grid gap-5">
      <FormField
        id="display_name"
        label="Your name"
        autoComplete="given-name"
        error={errors.display_name?.message}
        {...form.register("display_name")}
      />
      <FormField
        id="email"
        label="Email"
        type="email"
        autoComplete="email"
        error={errors.email?.message}
        {...form.register("email")}
      />
      <FormField
        id="password"
        label="Password"
        type="password"
        autoComplete="new-password"
        error={errors.password?.message}
        {...form.register("password")}
      />
      {errors.root ? (
        <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
          {errors.root.message}
        </p>
      ) : null}
      <ActionButton type="submit" disabled={isSubmitting}>
        {isSubmitting ? "Creating account…" : "Create account"}
      </ActionButton>
      <p className="text-center text-sm text-muted-foreground">
        Already have an account?{" "}
        <Link href="/login" className="font-bold text-primary hover:underline">
          Sign in
        </Link>
      </p>
    </form>
  );
}
