"use client";

import type { Transition, Variants } from "framer-motion";

/**
 * Shared motion presets for UNMAPPED. Calm, Apple-ish: small distance, easy
 * curve, short duration. All durations halved automatically by callers that
 * use `useReducedMotion()` — keep these as upper bounds.
 */

export const easeOut: Transition["ease"] = [0.22, 0.61, 0.36, 1];

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 8 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.32, ease: easeOut },
  },
};

export const stagger = (gap = 0.06): Variants => ({
  hidden: {},
  show: {
    transition: { staggerChildren: gap, delayChildren: 0.05 },
  },
});

export const popoverSpring: Transition = {
  type: "spring",
  stiffness: 380,
  damping: 30,
  mass: 0.7,
};
