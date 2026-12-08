"use client";

import { Lock, Mic } from "lucide-react";
import { motion } from "motion/react";

import { fadeUp, stagger } from "@/lib/motion";
import { cn } from "@/lib/utils";

// Horizontal offsets that give the path its winding shape.
const OFFSETS = [0, 56, 84, 56, 0, -56, -84, -56];

/**
 * Empty learning path shown until the placement test (Phase 1) places the learner in a stage.
 * Real nodes, states and unlocks will come from GET /learning/path.
 */
export function PathPreview({ displayName }: { displayName: string }) {
  return (
    <motion.section
      initial="hidden"
      animate="visible"
      variants={stagger}
      aria-labelledby="path-title"
      className="mx-auto flex w-full max-w-md flex-col items-center gap-8 px-4 py-8"
    >
      <motion.div variants={fadeUp} className="w-full rounded-3xl bg-primary p-6 text-primary-foreground shadow-[0_5px_0_var(--color-primary-shadow)]">
        <p className="text-sm font-bold tracking-wide uppercase opacity-80">Welcome, {displayName}</p>
        <h1 id="path-title" className="mt-1 text-2xl font-extrabold">
          Your speaking path starts here
        </h1>
        <p className="mt-2 text-sm opacity-90">
          A short placement test will find your level (B1–B2) and unlock your first stage.
        </p>
      </motion.div>

      <ol className="flex flex-col items-center gap-5" aria-label="Lessons">
        {OFFSETS.map((offset, index) => {
          const isFirst = index === 0;
          return (
            <motion.li
              key={index}
              variants={fadeUp}
              style={{ translate: `${offset}px 0` }}
              className="list-none"
            >
              <span
                className={cn(
                  "grid size-[4.5rem] place-items-center rounded-full border-b-[6px]",
                  isFirst
                    ? "border-primary-shadow bg-primary text-primary-foreground"
                    : "border-black/10 bg-locked text-muted-foreground",
                )}
                aria-label={isFirst ? "Placement test, coming soon" : "Locked lesson"}
              >
                {isFirst ? <Mic className="size-8" /> : <Lock className="size-7" />}
              </span>
            </motion.li>
          );
        })}
      </ol>
    </motion.section>
  );
}
