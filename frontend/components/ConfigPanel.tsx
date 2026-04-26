"use client";

import { useState } from "react";
import { ChevronDown, Database, Globe, Languages, SlidersHorizontal } from "lucide-react";
import type { CountryConfig } from "@/lib/api";
import { cn } from "@/lib/utils";

function CalibrationRationale({ text }: { text: string }) {
  const [expanded, setExpanded] = useState(false);
  if (!text) return null;
  return (
    <button
      type="button"
      onClick={() => setExpanded((v) => !v)}
      aria-expanded={expanded}
      className="mt-1 block w-full text-left"
    >
      <span className="mb-0.5 inline-flex items-center gap-1 text-[10px] font-mono uppercase tracking-wide text-slate-500 hover:text-ink">
        Why this factor?
        <ChevronDown
          className={cn(
            "h-3 w-3 transition-transform",
            expanded && "rotate-180"
          )}
          aria-hidden
        />
      </span>
      <p
        className={cn(
          "text-[11px] leading-snug text-slate-600",
          !expanded && "line-clamp-2"
        )}
      >
        {text}
      </p>
    </button>
  );
}

interface Props {
  config: CountryConfig | null;
  loading?: boolean;
  className?: string;
}

/**
 * Persistent right-side panel — values flip when the country switches.
 * Demonstrates localizability *as a design feature*, per BRIEF §4 differentiator 4.
 */
export function ConfigPanel({ config, loading, className }: Props) {
  return (
    <aside
      className={cn(
        "rounded-xl border border-slate-200 bg-white p-4 shadow-sm",
        "text-sm",
        className
      )}
      aria-label="Active country configuration"
    >
      <div className="flex items-center gap-2 border-b border-slate-100 pb-2">
        <SlidersHorizontal className="h-4 w-4 text-accent" aria-hidden />
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-700">
          Active country config
        </h3>
      </div>

      {loading || !config ? (
        <div className="space-y-3 py-3">
          <div className="h-3 w-2/3 animate-pulse rounded bg-slate-100" />
          <div className="h-3 w-1/2 animate-pulse rounded bg-slate-100" />
          <div className="h-3 w-3/4 animate-pulse rounded bg-slate-100" />
        </div>
      ) : (
        <dl className="mt-3 space-y-3">
          <Row icon={<Globe className="h-3.5 w-3.5" />} label="Country">
            <span className="font-medium text-ink">
              {config.country.display_name}
            </span>
            <span className="ml-2 font-mono text-[11px] text-slate-500">
              {config.country.code}
            </span>
          </Row>

          <Row
            icon={<Languages className="h-3.5 w-3.5" />}
            label="Languages"
          >
            <span className="font-mono">
              {config.languages.join(" · ")}
            </span>
            <span className="ml-2 text-[11px] text-slate-500">
              UI: {config.ui_language}
            </span>
          </Row>

          <Row
            icon={<Database className="h-3.5 w-3.5" />}
            label="Data sources"
          >
            <ul className="space-y-0.5 font-mono text-[11px] text-slate-700">
              <li>wages: {config.data_sources.wages}</li>
              <li>employment: {config.data_sources.employment}</li>
              <li>auto: {config.data_sources.automation_baseline}</li>
            </ul>
          </Row>

          <Row
            icon={<SlidersHorizontal className="h-3.5 w-3.5" />}
            label="Automation calibration"
          >
            <div className="font-mono text-base font-semibold text-ink">
              ×{config.automation_calibration.factor.toFixed(2)}
            </div>
            <CalibrationRationale text={config.automation_calibration.rationale} />
          </Row>

          <Row icon={<span className="font-mono">{config.currency.symbol}</span>} label="Currency">
            <span className="font-mono">
              {config.currency.code} {config.currency.symbol}
            </span>
            <span className="ml-2 text-[11px] text-slate-500">
              1 {config.currency.code} ≈ ${config.currency.usd_rate.toFixed(3)}
            </span>
          </Row>

          <Row label="Opportunity types">
            <div className="flex flex-wrap gap-1">
              {config.opportunity_types.map((t) => (
                <span
                  key={t}
                  className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-700"
                >
                  {t}
                </span>
              ))}
            </div>
          </Row>

          {/* Country-specific honest annotations — only render when defensible. */}
          {config.country.code === "GHA" && (
            <p className="mt-1 border-t border-hair pt-3 text-[11px] leading-snug text-muted">
              + foreign-language signal underweighted (Twi/Fr have low
              <em> formal-economy</em> demand within Ghana, despite high local
              utility).
            </p>
          )}
          {config.country.code === "IND-RUR" && (
            <p className="mt-1 border-t border-hair pt-3 text-[11px] leading-snug text-muted">
              + agricultural-labour weighted profile; calibration would shift if
              a clerical/digital profile were dominant.
            </p>
          )}
        </dl>
      )}
    </aside>
  );
}

function Row({
  icon,
  label,
  children,
}: {
  icon?: React.ReactNode;
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <dt className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide text-slate-500">
        {icon}
        <span>{label}</span>
      </dt>
      <dd className="mt-0.5 text-slate-800">{children}</dd>
    </div>
  );
}
