import type { ComponentProps } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const tones = {
  primary:
    "bg-primary text-primary-foreground shadow-[0_4px_0_var(--color-primary-shadow)] hover:bg-primary/90",
  secondary:
    "border-2 border-border bg-card text-foreground shadow-[0_4px_0_var(--color-border)] hover:bg-muted",
  danger:
    "bg-destructive text-white shadow-[0_4px_0_color-mix(in_oklch,var(--color-destructive),black_25%)] hover:bg-destructive/90",
} as const;

type ActionButtonProps = ComponentProps<typeof Button> & { tone?: keyof typeof tones };

/** Large, tactile "3D" button for primary actions (design-ux: height >= 48px). */
export function ActionButton({ className, tone = "primary", ...props }: ActionButtonProps) {
  return (
    <Button
      className={cn(
        "h-12 rounded-2xl px-6 text-base font-extrabold tracking-wide uppercase transition-[transform,box-shadow] active:translate-y-1 active:shadow-none disabled:shadow-none",
        tones[tone],
        className,
      )}
      {...props}
    />
  );
}
