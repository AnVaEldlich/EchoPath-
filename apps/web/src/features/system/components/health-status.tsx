"use client";

import { CheckCircle2, CircleAlert, Loader2 } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

import { useHealth } from "../api/use-health";

function Row({ label, ok }: { label: string; ok: boolean }) {
  return (
    <li className="flex items-center justify-between py-2">
      <span className="font-semibold">{label}</span>
      {ok ? (
        <span className="flex items-center gap-1 font-bold text-success">
          <CheckCircle2 className="size-5" /> OK
        </span>
      ) : (
        <span className="flex items-center gap-1 font-bold text-destructive">
          <CircleAlert className="size-5" /> Down
        </span>
      )}
    </li>
  );
}

export function HealthStatus() {
  const { data, isPending, isError } = useHealth();

  return (
    <Card className="w-full max-w-sm">
      <CardHeader>
        <CardTitle className="text-xl font-extrabold">System status</CardTitle>
      </CardHeader>
      <CardContent>
        {isPending ? (
          <p className="flex items-center gap-2 text-muted-foreground">
            <Loader2 className="size-4 animate-spin" /> Checking…
          </p>
        ) : (
          <ul className="divide-y">
            <Row label="Web" ok />
            <Row label="API" ok={!isError} />
            <Row label="Database" ok={data?.database === "ok"} />
            <Row label="Redis" ok={data?.redis === "ok"} />
          </ul>
        )}
        {data ? <p className="mt-4 text-xs text-muted-foreground">API v{data.version}</p> : null}
      </CardContent>
    </Card>
  );
}
