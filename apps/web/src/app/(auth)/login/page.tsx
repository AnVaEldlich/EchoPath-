import type { Metadata } from "next";
import { Suspense } from "react";

import { LoginForm } from "@/features/identity/components/login-form";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <>
      <h1 className="mb-6 text-center text-2xl font-extrabold">Welcome back</h1>
      <Suspense>
        <LoginForm />
      </Suspense>
    </>
  );
}
