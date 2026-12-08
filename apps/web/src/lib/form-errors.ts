import type { FieldValues, Path, UseFormSetError } from "react-hook-form";

import { ApiError } from "@/lib/api";

type ValidationIssue = { loc?: unknown[]; msg?: string };

/**
 * Puts the API's 422 validation messages on the matching form fields.
 * Returns true when at least one field error was applied.
 */
export function applyApiFieldErrors<T extends FieldValues>(
  error: unknown,
  setError: UseFormSetError<T>,
  fields: readonly Path<T>[],
): boolean {
  if (!(error instanceof ApiError) || error.code !== "validation_error") return false;
  const issues = (error.details.errors ?? []) as ValidationIssue[];
  let applied = false;
  for (const issue of issues) {
    const field = issue.loc?.[1];
    if (typeof field === "string" && (fields as readonly string[]).includes(field)) {
      // Pydantic prefixes some messages ("value is not a valid email address: ...").
      const message = issue.msg?.split(": ").pop() ?? "This value is not valid.";
      setError(field as Path<T>, { message });
      applied = true;
    }
  }
  return applied;
}
