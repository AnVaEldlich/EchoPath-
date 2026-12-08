import type { Transition, Variants } from "motion/react";

/** Shared motion presets. Keep durations between 150 and 400 ms (design-ux rule). */
export const spring: Transition = { type: "spring", stiffness: 420, damping: 30 };

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 12 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3, ease: "easeOut" } },
};

export const stagger: Variants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.06 } },
};
