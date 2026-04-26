"use client";

import {
  animate,
  motion,
  useInView,
  useMotionValue,
  useReducedMotion,
  useTransform,
} from "framer-motion";
import { useEffect, useRef } from "react";
import { cn } from "@/lib/utils";
import { easeOut } from "@/lib/motion";

// ---------------------------------------------------------------------------
// CountUp — animates a number from 0 to `to` once it scrolls into view.
// Used for the big "weighted exposure" % on passport + compare.
// ---------------------------------------------------------------------------
interface CountUpProps {
  to: number;
  duration?: number;
  format?: (n: number) => string;
  className?: string;
  suffix?: string;
}

export function CountUp({
  to,
  duration = 1.0,
  format,
  className,
  suffix,
}: CountUpProps) {
  const reduced = useReducedMotion();
  const ref = useRef<HTMLSpanElement>(null);
  // `once: true` was holding inView=true after the first run, but on a country
  // switch the prop `to` changes while the element is already on-screen and
  // the inView re-trigger never fires — leaving the displayed number frozen
  // at the prior value (or 0 if the new mount happened off-screen).
  // Drop `once` so any re-entry, and any change to `to`, kicks the animation.
  const inView = useInView(ref, { margin: "-30% 0px" });
  const mv = useMotionValue(reduced ? to : 0);
  const display = useTransform(mv, (v) =>
    format ? format(v) : Math.round(v).toString()
  );

  useEffect(() => {
    if (reduced) {
      mv.set(to);
      return;
    }
    if (!inView) return;
    // Reset to 0 first so the count visibly re-runs on country switch even
    // when the previous and new values are close.
    mv.set(0);
    const controls = animate(mv, to, {
      duration,
      ease: easeOut,
    });
    return () => controls.stop();
  }, [inView, reduced, to, duration, mv]);

  return (
    <span ref={ref} className={cn("tabular-nums", className)}>
      <motion.span>{display}</motion.span>
      {suffix && <span>{suffix}</span>}
    </span>
  );
}

// ---------------------------------------------------------------------------
// Bar — animated fill bar that grows from 0 to `value` (0..1) on enter.
// ---------------------------------------------------------------------------
interface BarProps {
  value: number; // 0..1
  trackClassName?: string;
  fillClassName?: string;
  /** Optional delay before this bar starts (used for staggered task lists). */
  delay?: number;
}

export function Bar({ value, trackClassName, fillClassName, delay = 0 }: BarProps) {
  const reduced = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { margin: "-15% 0px" });
  const pct = Math.max(0, Math.min(1, value)) * 100;

  return (
    <div
      ref={ref}
      className={cn(
        "h-2 overflow-hidden rounded-full bg-slate-100",
        trackClassName
      )}
    >
      <motion.div
        initial={reduced ? { width: `${pct}%` } : { width: 0 }}
        animate={inView ? { width: `${pct}%` } : { width: 0 }}
        transition={{ duration: 0.7, ease: easeOut, delay }}
        className={cn("h-full rounded-full", fillClassName)}
      />
    </div>
  );
}
