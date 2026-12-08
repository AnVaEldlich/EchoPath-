"use client";

import { AppShell } from "@/components/shared/app-shell";
import { PathPreview } from "@/features/learning/components/path-preview";

export default function LearnPage() {
  return <AppShell>{({ displayName }) => <PathPreview displayName={displayName} />}</AppShell>;
}
