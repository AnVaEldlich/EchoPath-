import type { Metadata } from "next";

import { RegisterForm } from "@/features/identity/components/register-form";

export const metadata: Metadata = { title: "Create your account" };

export default function RegisterPage() {
  return (
    <>
      <h1 className="mb-2 text-center text-2xl font-extrabold">Create your account</h1>
      <p className="mb-6 text-center text-sm text-muted-foreground">
        For B1–B2 learners who want to speak at C1 and beyond.
      </p>
      <RegisterForm />
    </>
  );
}
