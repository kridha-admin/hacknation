"use client";

import { useEffect, useRef, useState } from "react";
import { Quote } from "lucide-react";
import type { EvidenceSpan } from "@/lib/api";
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

      {open && (
        <div
          role="dialog"
          aria-label="Evidence quotes"
          className={cn(
            "absolute left-0 z-30 mt-2 w-80 max-w-[90vw] rounded-md border border-slate-200",
            "bg-white p-3 text-sm shadow-lg ring-1 ring-black/5"
          )}
        >
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Evidence (verbatim from input)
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
            <div className="mt-3 rounded border border-dashed border-slate-200 bg-slate-50/50 p-2 font-mono text-[11px] leading-relaxed text-slate-600">
              <span>{sourceText.slice(0, evidence[0].span[0])}</span>
              <mark className="rounded bg-amber-200/70 px-0.5 text-slate-900">
                {sourceText.slice(evidence[0].span[0], evidence[0].span[1])}
              </mark>
              <span>{sourceText.slice(evidence[0].span[1])}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
