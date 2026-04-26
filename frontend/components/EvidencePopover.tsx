"use client";

import { useEffect, useRef, useState } from "react";
import { Quote } from "lucide-react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import type { EvidenceSpan } from "@/lib/api";
import { popoverSpring } from "@/lib/motion";
import { cn } from "@/lib/utils";

interface Props {
  /** Verbatim quotes from passport.skills[].evidence — never paraphrased. */
  evidence: EvidenceSpan[];
  /** Trigger label, usually "view evidence" or count. */
  triggerLabel?: string;
  /** Optional source text — when provided, the span context is highlighted. */
  sourceText?: string;
  className?: string;
}

/**
 * Click-to-open popover that surfaces the verbatim text spans an extracted
 * skill cites. No Radix dependency — minimal accessible disclosure with
 * outside-click + Escape close.
 */
export function EvidencePopover({
  evidence,
  triggerLabel,
  sourceText,
  className,
}: Props) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();

  useEffect(() => {
    if (!open) return;
    function onDoc(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const label =
    triggerLabel ??
    (evidence.length === 1
      ? "view evidence"
      : `${evidence.length} pieces of evidence`);

  return (
    <div ref={ref} className={cn("relative inline-block", className)}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-haspopup="dialog"
        className={cn(
          "inline-flex items-center gap-1 text-xs font-medium",
          "text-accent hover:underline focus-visible:underline"
        )}
      >
        <Quote className="h-3 w-3" aria-hidden />
        {label}
      </button>

      <AnimatePresence>
      {open && (
        <motion.div
          role="dialog"
          aria-label="Evidence quotes"
          initial={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.96 }}
          animate={reduced ? { opacity: 1 } : { opacity: 1, y: 0, scale: 1 }}
          exit={reduced ? { opacity: 0 } : { opacity: 0, y: -4, scale: 0.97 }}
          transition={reduced ? { duration: 0.1 } : popoverSpring}
          style={{ transformOrigin: "top left" }}
          className={cn(
            "absolute left-0 z-30 mt-2 w-80 max-w-[90vw] rounded-md border border-hair",
            "bg-white p-3 text-sm shadow-lg ring-1 ring-black/5"
          )}
        >
          <div className="mb-2 font-mono text-[11px] uppercase tracking-wide text-slate-500">
            Why we think you have this skill
          </div>
          <ul className="space-y-2">
            {evidence.map((e, i) => (
              <li
                key={`${e.span[0]}-${e.span[1]}-${i}`}
                className="rounded bg-slate-50 px-2 py-1.5 text-slate-800"
              >
                <span className="block leading-snug">&ldquo;{e.quote}&rdquo;</span>
                <span className="mt-0.5 block font-mono text-[10px] text-slate-500">
                  span [{e.span[0]}, {e.span[1]}]
                </span>
              </li>
            ))}
          </ul>
          {sourceText && evidence[0] && (
            <div className="mt-3 rounded border border-dashed border-hair bg-paper/60 p-2 font-mono text-[11px] leading-relaxed text-ink/80">
              <span>{sourceText.slice(0, evidence[0].span[0])}</span>
              <mark className="evidence-mark">
                {sourceText.slice(evidence[0].span[0], evidence[0].span[1])}
              </mark>
              <span>{sourceText.slice(evidence[0].span[1])}</span>
            </div>
          )}
        </motion.div>
      )}
      </AnimatePresence>
    </div>
  );
}
