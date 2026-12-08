import type { Metadata } from "next";

import { HealthStatus } from "@/features/system/components/health-status";

export const metadata: Metadata = { title: "Status" };

export default function HealthPage() {
  return (
    <main className="grid flex-1 place-items-center px-4 py-12">
      <HealthStatus />
    </main>
  );
}
