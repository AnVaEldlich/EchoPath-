"use client";

import { toast } from "sonner";

import { ActionButton } from "@/components/shared/action-button";

import { useExportData } from "../api/use-export";

export function ExportDataButton() {
  const exportData = useExportData();
  return (
    <div className="grid gap-2">
      <ActionButton
        type="button"
        tone="secondary"
        disabled={exportData.isPending}
        onClick={() =>
          exportData.mutate(undefined, {
            onError: () => toast.error("We couldn't prepare your data. Try again."),
          })
        }
      >
        {exportData.isPending ? "Preparing…" : "Download my data"}
      </ActionButton>
      <p className="text-sm text-muted-foreground">
        A JSON file with your profile, progress, answers and recordings. The audio links in it work for 15
        minutes.
      </p>
    </div>
  );
}
