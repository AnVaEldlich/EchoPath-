"use client";

import { AppShell } from "@/components/shared/app-shell";
import { LearningPathView } from "@/features/learning/components/learning-path";

export default function LearnPage() {
  return <AppShell>{({ user }) => <LearningPathView displayName={user.display_name} />}</AppShell>;
}
