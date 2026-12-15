"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";

import { ActionButton } from "@/components/shared/action-button";
import { ApiError } from "@/lib/api";
import { applyApiFieldErrors } from "@/lib/form-errors";
import { safeNextPath } from "@/lib/safe-redirect";

import { useLogin } from "../api/use-session";
import { loginSchema, type LoginValues } from "../schemas";
import { FormField } from "./form-field";

export function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const login = useLogin();
  const form = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });
  const { errors, isSubmitting } = form.formState;

  const onSubmit = form.handleSubmit(async (values) => {
    try {
      await login.mutateAsync(values);
      router.replace(safeNextPath(searchParams.get("next")));
    } catch (error) {
      if (applyApiFieldErrors(error, form.setError, ["email", "password"] as const)) return;
      const message = error instanceof ApiError ? error.message : "Could not sign in. Try again.";
      form.setError("root", { message });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="grid gap-5">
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
        autoComplete="current-password"
        error={errors.password?.message}
        {...form.register("password")}
      />
      {errors.root ? (
        <p role="alert" className="rounded-xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
          {errors.root.message}
        </p>
      ) : null}
      <ActionButton type="submit" disabled={isSubmitting}>
        {isSubmitting ? "Signing in…" : "Sign in"}
      </ActionButton>
      <p className="text-center text-sm text-muted-foreground">
        New here?{" "}
        <Link href="/register" className="font-bold text-primary hover:underline">
          Create an account
        </Link>
      </p>
    </form>
  );
}
