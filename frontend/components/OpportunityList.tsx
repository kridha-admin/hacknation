"use client";

import { CheckCircle2, AlertTriangle, XCircle, TrendingUp } from "lucide-react";
import type { CountryConfig, FeasibilityBand, OpportunityMatch } from "@/lib/api";
import { cn, formatLocal, formatPct, formatUsd } from "@/lib/utils";

interface Props {
  opportunities: OpportunityMatch[];
  config: CountryConfig | null;
  className?: string;
  /** Compact mode for the Compare page. */
  dense?: boolean;
  /** Optional cap (Compare page shows top-N). */
  limit?: number;
}

const BAND_ICON: Record<FeasibilityBand, React.ReactNode> = {
  feasible: <CheckCircle2 className="h-4 w-4 text-ok" aria-hidden />,
  stretch: <AlertTriangle className="h-4 w-4 text-warn" aria-hidden />,
  unrealistic: <XCircle className="h-4 w-4 text-risk" aria-hidden />,
};

const BAND_LABEL: Record<FeasibilityBand, string> = {
  feasible: "Feasible",
  stretch: "Stretch",
  unrealistic: "Unrealistic",
};

const BAND_CARD: Record<FeasibilityBand, string> = {
  feasible: "feasibility-feasible",
  stretch: "feasibility-stretch",
  unrealistic: "feasibility-unrealistic",
};

function bandOrder(b: FeasibilityBand): number {
  if (b === "feasible") return 0;
  if (b === "stretch") return 1;
  return 2;
}

/**
 * BRIEF §3 hard requirement: surface ≥2 econometric signals visibly per
 * opportunity. Here we render wage_floor_local (with currency symbol) + USD
 * equivalent + sector_growth_yoy_pct on the front of every card.
 */
export function OpportunityList({
  opportunities,
  config,
  className,
  dense,
  limit,
}: Props) {
  const sorted = [...opportunities].sort((a, b) => {
    const o = bandOrder(a.feasibility) - bandOrder(b.feasibility);
    if (o !== 0) return o;
    return b.match_score - a.match_score;
  });
  const shown = typeof limit === "number" ? sorted.slice(0, limit) : sorted;

  const counts = sorted.reduce(
    (acc, o) => ({ ...acc, [o.feasibility]: acc[o.feasibility] + 1 }),
    { feasible: 0, stretch: 0, unrealistic: 0 } as Record<FeasibilityBand, number>
  );

  return (
    <section
      className={cn(
        "rounded-xl border border-slate-200 bg-white shadow-sm",
        dense ? "p-4" : "p-5",
        className
      )}
      aria-label="Opportunities"
    >
      <header className="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-ink">Opportunities</h2>
          <p className="mt-1 text-xs text-slate-600">
            Filtered for feasibility — not aspirational matching.
          </p>
          {(() => {
            const f = counts.feasible;
            const s = counts.stretch;
            const u = counts.unrealistic;
            if (f + s + u === 0) return null;
            let text: string;
            if (f >= 1) {
              text = `${f} strong match${f === 1 ? "" : "es"} in your existing trade${s > 0 ? `, ${s} reachable with focused training` : ""}.`;
            } else if (s >= 1) {
              text = `No exact matches yet — ${s} entry-level pathway${s === 1 ? "" : "s"} would build toward feasible work.`;
            } else {
              text = `All ${u} options gated by credentials or capital — your skill profile may fit better in a different country context.`;
            }
            return (
              <p className="mt-2 italic text-[13px] leading-snug text-slate-700">
                {text}
              </p>
            );
          })()}
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-700">
          <span className="inline-flex items-center gap-1">
            <CheckCircle2 className="h-3.5 w-3.5 text-ok" aria-hidden />
            {counts.feasible}
          </span>
          <span className="inline-flex items-center gap-1">
            <AlertTriangle className="h-3.5 w-3.5 text-warn" aria-hidden />
            {counts.stretch}
          </span>
          <span className="inline-flex items-center gap-1">
            <XCircle className="h-3.5 w-3.5 text-risk" aria-hidden />
            {counts.unrealistic}
          </span>
        </div>
      </header>

      <ul className={cn("mt-4 space-y-3", dense && "space-y-2")}>
        {shown.map((o) => (
          <OpportunityCard key={o.opportunity_id} opp={o} config={config} dense={dense} />
        ))}
      </ul>
    </section>
  );
}

function OpportunityCard({
  opp,
  config,
  dense,
}: {
  opp: OpportunityMatch;
  config: CountryConfig | null;
  dense?: boolean;
}) {
  const symbol = config?.currency.symbol ?? opp.wage_currency;
  const accentLeft: Record<FeasibilityBand, string> = {
    feasible: "border-l-[rgb(var(--durable))]",
    stretch: "border-l-[rgb(var(--medium))]",
    unrealistic: "border-l-[rgb(var(--unrealistic))]",
  };

  return (
    <li
      className={cn(
        "rounded-lg border border-hair bg-white shadow-[0_1px_0_rgba(15,17,21,0.02)]",
        "border-l-[3px]",
        accentLeft[opp.feasibility],
        "transition-shadow hover:shadow-[0_1px_0_rgba(15,17,21,0.02),0_8px_22px_-12px_rgba(15,17,21,0.18)]",
        dense ? "p-3" : "p-4"
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            {BAND_ICON[opp.feasibility]}
            <span className="text-[11px] font-semibold uppercase tracking-wide">
              {BAND_LABEL[opp.feasibility]}
            </span>
            <span className="font-mono text-[11px] text-muted">
              · match {formatPct(opp.match_score, 0)}
            </span>
          </div>
          <div className="mt-1 truncate text-sm font-semibold text-ink">
            {opp.title}
          </div>
          {!dense && opp.description && (
            <p className="mt-0.5 line-clamp-2 text-xs text-muted">
              {opp.description}
            </p>
          )}
          <p className="mt-1 text-xs italic text-ink/80">
            {opp.feasibility_reason}
          </p>
        </div>
      </div>

      {/* Econometric signals — surfaced visibly per BRIEF §3 */}
      <dl
        className={cn(
          "mt-3 grid grid-cols-2 gap-2 rounded-md border border-hair/60 bg-paper/60 p-2 text-xs",
          dense && "mt-2"
        )}
      >
        <div>
          <dt className="font-mono text-[10px] uppercase tracking-wide text-muted">
            Wage floor (local)
          </dt>
          <dd className="font-mono text-sm font-semibold text-ink">
            {symbol}
            {formatLocal(opp.wage_floor_local)}
            <span className="ml-1 text-[11px] font-normal text-muted">
              ≈ {formatUsd(opp.wage_floor_usd)}
            </span>
          </dd>
        </div>
        <div>
          <dt className="font-mono text-[10px] uppercase tracking-wide text-muted">
            Sector growth (YoY)
          </dt>
          <dd className="flex items-center gap-1 font-mono text-sm font-semibold text-ink">
            <TrendingUp
              className={cn(
                "h-3.5 w-3.5",
                (opp.sector_growth_yoy_pct ?? 0) > 0
                  ? "text-[rgb(var(--durable))]"
                  : "text-muted"
              )}
              aria-hidden
            />
            {opp.sector_growth_yoy_pct === null
              ? "—"
              : `${opp.sector_growth_yoy_pct > 0 ? "+" : ""}${opp.sector_growth_yoy_pct.toFixed(1)}%`}
          </dd>
        </div>
      </dl>

      {!dense && opp.skills_you_need.length > 0 && (
        <div className="mt-2 text-[11px] text-muted">
          <span className="font-medium text-ink">Skills you need: </span>
          {opp.skills_you_need
            .map((s) => s.split("/").pop()?.replace(/-/g, " "))
            .filter(Boolean)
            .join(", ")}
        </div>
      )}

      {/* Honesty footer — applies to unrealistic only */}
      {opp.feasibility === "unrealistic" && (
        <p className="mt-3 border-t border-hair/70 pt-2 text-[11px] italic text-muted">
          Listed for honesty, not endorsement.
        </p>
      )}
    </li>
  );
}
