import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

export type Choice<T extends string | number> = {
  value: T;
  label: ReactNode;
  hint?: ReactNode;
};

type ChoiceGroupProps<T extends string | number> = {
  name: string;
  legend: string;
  choices: readonly Choice<T>[];
  value: T | undefined;
  onChange: (value: T) => void;
  columns?: 1 | 2 | 3;
  hideLegend?: boolean;
};

/**
 * Big tappable cards backed by native radio inputs, so arrow keys and screen readers work.
 */
export function ChoiceGroup<T extends string | number>({
  name,
  legend,
  choices,
  value,
  onChange,
  columns = 1,
  hideLegend = false,
}: ChoiceGroupProps<T>) {
  return (
    <fieldset className="grid gap-3">
      <legend className={cn("mb-3 font-bold", hideLegend && "sr-only")}>{legend}</legend>
      <div
        className={cn(
          "grid gap-3",
          columns === 2 && "sm:grid-cols-2",
          columns === 3 && "grid-cols-2 sm:grid-cols-3",
        )}
      >
        {choices.map((choice) => {
          const checked = choice.value === value;
          return (
            <label
              key={String(choice.value)}
              className={cn(
                "flex min-h-14 cursor-pointer flex-col justify-center rounded-2xl border-2 px-4 py-3 transition-[transform,box-shadow,border-color] active:translate-y-0.5 has-[:focus-visible]:ring-3 has-[:focus-visible]:ring-ring/50",
                checked
                  ? "border-primary bg-primary/10 shadow-[0_3px_0_var(--color-primary)]"
                  : "border-border bg-card shadow-[0_3px_0_var(--color-border)] hover:bg-muted",
              )}
            >
              <input
                type="radio"
                name={name}
                className="sr-only"
                checked={checked}
                onChange={() => onChange(choice.value)}
              />
              <span className="font-extrabold">{choice.label}</span>
              {choice.hint ? (
                <span className="text-sm text-muted-foreground">{choice.hint}</span>
              ) : null}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
