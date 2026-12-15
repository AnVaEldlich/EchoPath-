import type { Metadata } from "next";

import { Logo } from "@/components/shared/logo";

export const metadata: Metadata = { title: "Set up your path" };

export default function OnboardingLayout({ children }: LayoutProps<"/">) {
  return (
    <div className="flex flex-1 flex-col">
      <header className="flex h-16 items-center justify-center border-b-2">
        <Logo />
      </header>
      {children}
    </div>
  );
}
