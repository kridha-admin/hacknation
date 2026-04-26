"use client";

import { motion } from "framer-motion";
import type { TaskRisk } from "@/lib/api";
import { Bar, CountUp } from "./Motion";
import { fadeUp, stagger } from "@/lib/motion";
import { cn, formatPct } from "@/lib/utils";

interface Props {
  tasks: TaskRisk[];
  /** Aggregate weighted automation exposure (post-calibration). */
  weightedExposure: number | null;
  /** Country calibration factor for the explanation footer. */
  calibrationFactor?: number;
  /** Localised label for the country (for the footnote only). */
  countryLabel?: string;
  className?: string;
}

const BAND_BAR: Record<TaskRisk["risk_band"], string> = {
  low: "bg-ok",
  medium: "bg-warn",
  high: "bg-risk",
};

const BAND_PILL: Record<TaskRisk["risk_band"], string> = {
  low: "risk-low",
  medium: "risk-medium",
  high: "risk-high",
};

const BAND_LABEL: Record<TaskRisk["risk_band"], string> = {
  low: "low",
  medium: "med",
  high: "high",
};

export function RiskBreakdown({
  tasks,
  weightedExposure,
  calibrationFactor,
  countryLabel,
  className,
}: Props) {
  const sorted = [...tasks].sort((a, b) => b.weight - a.weight);

  // Plain-English insight, computed strictly from the data on screen.
  const insight = (() => {
    if (tasks.length === 0) return null;
    const lowCount = tasks.filter((t) => t.risk_band === "low").length;
    const highCount = tasks.filter((t) => t.risk_band === "high").length;
    const total = tasks.length;
    if (lowCount >= total - highCount && lowCount >= 2) {
      return `${lowCount} of ${total} tasks score low risk — these are your durable skills.`;
    }
    if (highCount >= 2) {
      return `${highCount} of ${total} tasks score high risk — the routine parts are most exposed.`;
    }
    return `Mixed exposure across ${total} tasks — your durable skills offset the routine ones.`;
  })();

  return (
    <section
      className={cn(
        "rounded-xl border border-slate-200 bg-white p-5 shadow-sm",
        className
      )}
      aria-label="Task-level automation risk breakdown"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-ink">Automation risk</h2>
          <p className="mt-1 text-xs text-slate-600">
            Task-level, not whole-occupation. Each task scored against curated
            O*NET statements with Frey-Osborne risk.
          </p>
          {insight && (
            <p className="mt-2 italic text-[13px] leading-snug text-slate-700">
              {insight}
            </p>
          )}
        </div>
        {weightedExposure !== null && (
          <div className="text-right">
            <div className="text-[11px] uppercase tracking-wide text-slate-500">
              Weighted exposure
            </div>
            <div
              className={cn(
                "font-mono text-4xl font-semibold leading-none tabular-nums",
                weightedExposure < 0.3
                  ? "text-ok"
                  : weightedExposure < 0.6
                    ? "text-warn"
                    : "text-risk"
              )}
            >
              <CountUp to={Math.round(weightedExposure * 100)} suffix="%" />
            </div>
          </div>
        )}
      </div>

      <motion.ul
        className="mt-5 space-y-3"
        variants={stagger(0.05)}
        initial="hidden"
        animate="show"
        // Re-stagger when the task set changes (country switch).
        key={sorted.map((t) => t.task_id).join("|")}
      >
        {sorted.map((t, i) => (
          <motion.li key={t.task_id} variants={fadeUp} className="text-sm">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0 flex-1">
                <div className="text-slate-800">{t.statement}</div>
                <div className="mt-1 flex items-center gap-2 text-[11px] text-slate-500">
                  <span className="font-mono">{t.task_id}</span>
                  <span>·</span>
                  <span>weight {formatPct(t.weight, 0)}</span>
                </div>
              </div>
              <span
                className={cn(
                  "shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold",
                  BAND_PILL[t.risk_band]
                )}
              >
                {formatPct(t.risk_score, 0)} {BAND_LABEL[t.risk_band]}
              </span>
            </div>
            <Bar
              value={t.risk_score}
              fillClassName={BAND_BAR[t.risk_band]}
              trackClassName="mt-2"
              delay={i * 0.04}
            />
          </motion.li>
        ))}
      </motion.ul>

      {calibrationFactor !== undefined && (
        <p className="mt-4 border-t border-slate-100 pt-3 text-[11px] text-slate-500">
          {countryLabel ? `${countryLabel}: ` : ""}US Frey-Osborne risks
          discounted by calibration factor{" "}
          <span className="font-mono">{calibrationFactor.toFixed(2)}</span>.
        </p>
      )}
    </section>
  );
}
