"use client";

import { motion, useReducedMotion } from "framer-motion";
import type { Skill } from "@/lib/api";
import { cn, formatPct } from "@/lib/utils";
import { EvidencePopover } from "./EvidencePopover";

interface Props {
  skill: Skill;
  /** Original raw input — passed through so the popover can show context. */
  sourceText?: string;
  className?: string;
}

function confidenceTone(c: number): string {
  if (c >= 0.8) return "bg-ok/10 text-ok";
  if (c >= 0.6) return "bg-warn/10 text-warn";
  return "bg-slate-200 text-slate-700";
}

export function SkillCard({ skill, sourceText, className }: Props) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      whileHover={reduced ? undefined : { y: -2 }}
      transition={{ type: "spring", stiffness: 320, damping: 24 }}
      className={cn(
        "rounded-lg border border-hair bg-white p-3 shadow-sm",
        "transition-shadow hover:shadow-md",
        className
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="truncate text-sm font-semibold text-ink">
            {skill.label}
          </div>
          {skill.description && (
            <div className="mt-0.5 line-clamp-2 text-xs text-slate-600">
              {skill.description}
            </div>
          )}
        </div>
        <span
          className={cn(
            "shrink-0 rounded-full px-2 py-0.5 text-[11px] font-medium",
            confidenceTone(skill.confidence)
          )}
          title={`Match confidence ${formatPct(skill.confidence, 0)}`}
        >
          {formatPct(skill.confidence, 0)}
        </span>
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-500">
        {skill.isco_groups.length > 0 && (
          <span className="font-mono">
            ISCO {skill.isco_groups.join(", ")}
          </span>
        )}
        <EvidencePopover
          evidence={skill.evidence}
          sourceText={sourceText}
          triggerLabel={
            skill.evidence.length === 1
              ? "1 quote"
              : `${skill.evidence.length} quotes`
          }
        />
      </div>
    </motion.div>
  );
}
