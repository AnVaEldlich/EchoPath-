import { Loader2 } from "lucide-react";

import { ActionButton } from "@/components/shared/action-button";

export function LoadingScreen() {
  return (
    <div className="grid flex-1 place-items-center" role="status">
      <Loader2 className="size-8 animate-spin text-primary" aria-label="Loading" />
    </div>
  );
}

export function ErrorScreen({ onRetry, what = "your account" }: { onRetry: () => void; what?: string }) {
  return (
    <div className="grid flex-1 place-items-center px-4" role="alert">
      <div className="flex max-w-xs flex-col items-center gap-4 text-center">
        <p className="text-lg font-extrabold">We couldn&apos;t load {what}.</p>
        <p className="text-sm text-muted-foreground">Check your connection and try again.</p>
        <ActionButton onClick={onRetry}>Try again</ActionButton>
      </div>
    </div>
  );
}
