"use client";

import { AppShell } from "@/components/shared/app-shell";
import { PathPreview } from "@/features/learning/components/path-preview";

export default function LearnPage() {
  return <AppShell>{({ user }) => <PathPreview displayName={user.display_name} />}</AppShell>;
}
