"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, Loader2, Play } from "lucide-react";
import { motion } from "framer-motion";
import { ConfigPanel } from "@/components/ConfigPanel";
import { CountUp } from "@/components/Motion";
import { OpportunityList } from "@/components/OpportunityList";
import { RiskBreakdown } from "@/components/RiskBreakdown";
import { SkillCard } from "@/components/SkillCard";
import { fadeUp, stagger } from "@/lib/motion";
import {
  COUNTRY_FLAG,
  COUNTRY_LABEL,
  type CountryConfig,
  type CountrySlug,
  type OpportunityMatch,
  type SkillPassport,
  runPipeline,
} from "@/lib/api";
import { SAMPLE_INPUT_AMARA } from "@/lib/mocks";

interface SidePayload {
  config: CountryConfig | null;
  passport: SkillPassport | null;
  opportunities: OpportunityMatch[] | null;
  error: string | null;
  loading: boolean;
}

const EMPTY: SidePayload = {
  config: null,
  passport: null,
  opportunities: null,
  error: null,
  loading: false,
};

const SIDES: CountrySlug[] = ["ghana", "india_rural"];

export default function ComparePage() {
  const [text, setText] = useState<string>("");
  const [sides, setSides] = useState<Record<CountrySlug, SidePayload>>({
    ghana: EMPTY,
    india_rural: EMPTY,
  });
  const runId = useRef(0);

  // Default to anything stashed by the input form, otherwise Amara sample.
  useEffect(() => {
    const stored =
      typeof window !== "undefined"
        ? sessionStorage.getItem("unmapped:input")
        : null;
    setText(stored && stored.trim().length > 0 ? stored : SAMPLE_INPUT_AMARA);
  }, []);

  async function runBoth(raw: string) {
    if (!raw.trim()) return;
    const my = ++runId.current;
    setSides({
      ghana: { ...EMPTY, loading: true },
      india_rural: { ...EMPTY, loading: true },
    });

    const results = await Promise.all(
      SIDES.map(async (c) => {
        const r = await runPipeline(raw, c);
        return [c, r] as const;
      })
    );
    if (my !== runId.current) return; // stale

    const next: Record<CountrySlug, SidePayload> = {
      ghana: EMPTY,
      india_rural: EMPTY,
    };
    for (const [c, r] of results) {
      if (r.ok) {
        next[c] = {
          config: r.config,
          passport: r.passport,
          opportunities: r.opportunities,
          error: null,
          loading: false,
        };
      } else {
        next[c] = {
          ...EMPTY,
          error: `Failed during ${r.stage}: ${r.error}`,
          loading: false,
        };
      }
    }
    setSides(next);
  }

  // Auto-run on first text load — instant deck-cover demo.
  useEffect(() => {
    if (text.trim().length > 0) runBoth(text);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text]);

  const exposureDelta = useMemo(() => {
    const a = sides.ghana.passport?.weighted_automation_exposure;
    const b = sides.india_rural.passport?.weighted_automation_exposure;
    if (a == null || b == null) return null;
    return Math.round((a - b) * 100); // pp
  }, [sides]);

  return (
    <main className="mx-auto w-full max-w-[1400px] px-4 pb-16 sm:px-6 lg:px-8">
      <div className="glass sticky top-0 z-20 -mx-4 mb-6 px-4 py-3 sm:-mx-6 sm:px-6 lg:-mx-8 lg:px-8">
        <div className="flex items-center justify-between">
          <div className="font-mono text-xs uppercase tracking-[0.18em] text-muted">
            UNMAPPED · compare
          </div>
          <Link
            href="/"
            className="inline-flex items-center gap-1 rounded-md border border-hair bg-white px-3 py-1.5 text-xs font-medium text-ink hover:bg-paper"
          >
            ← Edit input
          </Link>
        </div>
      </div>

      <header className="fade-up">
        <h1 className="text-2xl font-semibold leading-tight tracking-tightish text-ink sm:text-3xl">
          Same person. Different country. Different future.
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-muted">
          One messy input runs through both country configs in parallel — no
          code changes, just a different YAML.
        </p>
      </header>

      <section className="mt-6 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <label
          htmlFor="compare-input"
          className="mb-2 block text-xs font-semibold uppercase tracking-wide text-slate-600"
        >
          Shared input (used for both countries)
        </label>
        <textarea
          id="compare-input"
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={4}
          className="w-full resize-y rounded-lg border border-slate-200 bg-paper p-3 font-mono text-xs leading-relaxed text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/30"
        />
        <div className="mt-3 flex items-center justify-between">
          <div className="text-[11px] text-slate-500">
            {sides.ghana.loading || sides.india_rural.loading ? (
              <span className="inline-flex items-center gap-1">
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Running both pipelines…
              </span>
            ) : exposureDelta !== null ? (
              <span>
                Automation exposure differs by{" "}
                <span className="font-mono font-semibold text-ink">
                  {Math.abs(exposureDelta)} pp
                </span>{" "}
                between Ghana and India rural.
              </span>
            ) : (
              "Ready."
            )}
          </div>
          <button
            type="button"
            onClick={() => runBoth(text)}
            disabled={sides.ghana.loading || sides.india_rural.loading}
            className="inline-flex items-center gap-1.5 rounded-lg bg-ink px-3 py-1.5 text-xs font-semibold text-white shadow-sm hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            Run on both
          </button>
        </div>
      </section>

      <motion.div
        className="mt-6 grid gap-6 lg:grid-cols-2"
        variants={stagger(0.12)}
        initial="hidden"
        animate="show"
        key={SIDES.map((c) => sides[c].passport?.user_input_hash ?? "").join("|")}
      >
        {SIDES.map((c) => (
          <motion.div key={c} variants={fadeUp}>
            <CountryColumn
              country={c}
              payload={sides[c]}
              sourceText={text}
            />
          </motion.div>
        ))}
      </motion.div>

      <p className="mt-8 text-center text-xs text-slate-500">
        Two configs · zero code changes · open infrastructure
      </p>
    </main>
  );
}

function CountryColumn({
  country,
  payload,
  sourceText,
}: {
  country: CountrySlug;
  payload: SidePayload;
  sourceText: string;
}) {
  const passport = payload.passport;
  const exposure = passport?.weighted_automation_exposure ?? null;

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <header className="flex items-center justify-between border-b border-slate-100 pb-3">
        <div className="flex items-center gap-2">
          <span className="text-2xl" aria-hidden>
            {COUNTRY_FLAG[country]}
          </span>
          <div>
            <div className="text-xs font-mono uppercase tracking-wide text-slate-500">
              {country}
            </div>
            <div className="text-base font-semibold text-ink">
              {COUNTRY_LABEL[country]}
            </div>
          </div>
        </div>
        <Link
          href={`/passport?country=${country}`}
          className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
        >
          Open full passport
          <ArrowRight className="h-3 w-3" aria-hidden />
        </Link>
      </header>

      {payload.error && (
        <div className="mt-3 rounded-lg border border-risk/30 bg-risk/5 p-3 text-xs text-risk">
          {payload.error}
        </div>
      )}

      {/* Topline stats — the row that sells the country switch */}
      <dl className="mt-4 grid grid-cols-3 gap-2">
        <Topline
          label="Skills"
          value={passport?.skills.length.toString() ?? "—"}
          loading={payload.loading}
        />
        <Topline
          label="Tasks"
          value={passport?.tasks.length.toString() ?? "—"}
          loading={payload.loading}
        />
        <Topline
          label="Exposure"
          value={exposure === null ? "—" : `${Math.round(exposure * 100)}%`}
          loading={payload.loading}
          tone={
            exposure === null
              ? undefined
              : exposure < 0.3
                ? "ok"
                : exposure < 0.6
                  ? "warn"
                  : "risk"
          }
          countUpTo={exposure === null ? undefined : Math.round(exposure * 100)}
          countUpSuffix={exposure === null ? undefined : "%"}
        />
      </dl>

      {/* Compact config strip */}
      <div className="mt-4">
        <ConfigPanel config={payload.config} loading={payload.loading} />
      </div>

      {/* Top 3 skills with evidence */}
      <section className="mt-4">
        <h3 className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
          Top skills
        </h3>
        {payload.loading && !passport ? (
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <div
                key={i}
                className="h-16 animate-pulse rounded-lg border border-slate-200 bg-slate-50"
              />
            ))}
          </div>
        ) : (
          <ul className="mt-2 grid gap-2 sm:grid-cols-2">
            {(passport?.skills ?? []).slice(0, 4).map((s) => (
              <li key={s.esco_uri}>
                <SkillCard skill={s} sourceText={sourceText} />
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Risk */}
      {passport && passport.tasks.length > 0 && (
        <div className="mt-4">
          <RiskBreakdown
            tasks={passport.tasks.slice(0, 4)}
            weightedExposure={passport.weighted_automation_exposure}
            calibrationFactor={
              payload.config?.automation_calibration.factor
            }
            countryLabel={payload.config?.country.display_name}
          />
        </div>
      )}

      {/* Top 3 opportunities with the two econ signals */}
      <div className="mt-4">
        <OpportunityList
          opportunities={payload.opportunities ?? []}
          config={payload.config}
          dense
          limit={3}
        />
      </div>
    </article>
  );
}

function Topline({
  label,
  value,
  loading,
  tone,
  countUpTo,
  countUpSuffix,
}: {
  label: string;
  value: string;
  loading?: boolean;
  tone?: "ok" | "warn" | "risk";
  countUpTo?: number;
  countUpSuffix?: string;
}) {
  const colour =
    tone === "ok"
      ? "text-ok"
      : tone === "warn"
        ? "text-warn"
        : tone === "risk"
          ? "text-risk"
          : "text-ink";
  return (
    <div className="rounded-lg border border-slate-100 bg-paper p-3 text-center">
      <div className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </div>
      <div className={`mt-1 font-mono text-xl font-semibold tabular-nums ${colour}`}>
        {loading ? (
          <span className="text-slate-300">…</span>
        ) : typeof countUpTo === "number" ? (
          <CountUp to={countUpTo} suffix={countUpSuffix} />
        ) : (
          value
        )}
      </div>
    </div>
  );
}
