"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, Loader2, RefreshCw } from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { ConfigPanel } from "@/components/ConfigPanel";
import { CountrySwitcher } from "@/components/CountrySwitcher";
import { CountUp } from "@/components/Motion";
import { OpportunityList } from "@/components/OpportunityList";
import { RiskBreakdown } from "@/components/RiskBreakdown";
import { SkillCard } from "@/components/SkillCard";
import { UncertaintyPanel } from "@/components/UncertaintyPanel";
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

type Stage = "idle" | "config" | "extract" | "risk" | "opportunities" | "done";

interface PageState {
  config: CountryConfig | null;
  passport: SkillPassport | null;
  opportunities: OpportunityMatch[] | null;
  stage: Stage;
  error: string | null;
}

const INITIAL: PageState = {
  config: null,
  passport: null,
  opportunities: null,
  stage: "idle",
  error: null,
};

const VALID_COUNTRIES: CountrySlug[] = ["ghana", "india_rural"];

function isCountrySlug(v: string | null): v is CountrySlug {
  return v !== null && (VALID_COUNTRIES as string[]).includes(v);
}

export default function PassportPage() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto w-full max-w-7xl px-4 pt-6">
          <div className="h-12 animate-pulse rounded bg-slate-100" />
        </main>
      }
    >
      <PassportContent />
    </Suspense>
  );
}

function PassportContent() {
  const router = useRouter();
  const search = useSearchParams();
  const [country, setCountry] = useState<CountrySlug>(() => {
    const fromUrl = search.get("country");
    return isCountrySlug(fromUrl) ? fromUrl : "ghana";
  });
  const [text, setText] = useState<string | null>(null);
  const [state, setState] = useState<PageState>(INITIAL);
  // Token to ignore stale results when the user double-clicks the switcher.
  const runId = useRef(0);

  // Pull text from sessionStorage on mount.
  useEffect(() => {
    const stored = sessionStorage.getItem("unmapped:input");
    if (!stored) {
      router.replace("/");
      return;
    }
    setText(stored);
  }, [router]);

  const run = useCallback(async (c: CountrySlug, raw: string) => {
    const my = ++runId.current;
    setState({ ...INITIAL, stage: "config" });

    const result = await runPipeline(raw, c);
    if (my !== runId.current) return; // stale

    if (!result.ok) {
      setState({
        ...INITIAL,
        stage: "idle",
        error: `Failed during ${result.stage}: ${result.error}`,
      });
      return;
    }
    setState({
      config: result.config,
      passport: result.passport,
      opportunities: result.opportunities,
      stage: "done",
      error: null,
    });
  }, []);

  // Initial + country-change runs.
  useEffect(() => {
    if (text === null) return;
    run(country, text);
    // Update URL so refresh keeps the country.
    const params = new URLSearchParams({ country });
    router.replace(`/passport?${params.toString()}`);
  }, [country, text, run, router]);

  function onSwitchCountry(next: CountrySlug) {
    if (next === country) return;
    setCountry(next);
  }

  function onRetry() {
    if (text !== null) run(country, text);
  }

  const loading = state.stage !== "done" && state.stage !== "idle";

  return (
    <main className="mx-auto w-full max-w-7xl px-4 pb-16 sm:px-6 lg:px-8">
      <div className="glass sticky top-0 z-20 -mx-4 mb-4 px-4 py-3 sm:-mx-6 sm:px-6 lg:-mx-8 lg:px-8">
        <TopBar
          country={country}
          onSwitchCountry={onSwitchCountry}
          loading={loading}
        />
      </div>

      {state.error && (
        <div className="mt-4 flex items-center justify-between rounded-lg border border-risk/30 bg-risk/5 p-3 text-sm text-risk">
          <span>{state.error}</span>
          <button
            onClick={onRetry}
            className="inline-flex items-center gap-1 rounded-md border border-risk/30 bg-white px-2 py-1 text-xs font-medium text-risk hover:bg-risk/10"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Retry
          </button>
        </div>
      )}

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        {/* Main column */}
        <div className="space-y-6">
          <PassportHeader
            text={text}
            country={country}
            passport={state.passport}
            stage={state.stage}
          />

          <SkillsSection
            passport={state.passport}
            text={text}
            loading={loading}
          />

          <RiskSection
            passport={state.passport}
            config={state.config}
            loading={loading}
          />

          <OpportunitySection
            opportunities={state.opportunities}
            config={state.config}
            loading={loading}
          />

          {state.passport && (
            <UncertaintyPanel uncertainty={state.passport.uncertainty} />
          )}
        </div>

        {/* Sticky right config panel — desktop only */}
        <div className="lg:sticky lg:top-6 lg:self-start">
          <ConfigPanel
            config={state.config}
            loading={state.stage === "config"}
          />
        </div>
      </div>
    </main>
  );
}

// -------- Sub-components confined to this page --------

function TopBar({
  country,
  onSwitchCountry,
  loading,
}: {
  country: CountrySlug;
  onSwitchCountry: (next: CountrySlug) => void;
  loading: boolean;
}) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-3">
        <Link
          href="/"
          className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          Edit input
        </Link>
        <div className="font-mono text-xs uppercase tracking-[0.18em] text-slate-500">
          UNMAPPED · skills passport
        </div>
      </div>
      <div className="flex items-center gap-3">
        {loading && (
          <span className="inline-flex items-center gap-1 text-xs text-slate-500">
            <Loader2 className="h-3.5 w-3.5 animate-spin" /> recomputing
          </span>
        )}
        <CountrySwitcher
          value={country}
          onChange={onSwitchCountry}
          disabled={loading}
        />
        <Link
          href="/compare"
          className="hidden rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm hover:bg-slate-50 sm:inline-flex"
        >
          Compare ↔
        </Link>
      </div>
    </div>
  );
}

function PassportHeader({
  text,
  country,
  passport,
  stage,
}: {
  text: string | null;
  country: CountrySlug;
  passport: SkillPassport | null;
  stage: Stage;
}) {
  const exposure = passport?.weighted_automation_exposure ?? null;
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center gap-2 font-mono text-xs uppercase tracking-wide text-slate-500">
        <span aria-hidden>{COUNTRY_FLAG[country]}</span>
        <span>{COUNTRY_LABEL[country]}</span>
        {passport && (
          <span className="text-slate-400">
            · hash {passport.user_input_hash}
          </span>
        )}
      </div>
      <h1 className="mt-1 text-2xl font-semibold text-ink">Skills passport</h1>
      <div className="mt-3 grid gap-4 sm:grid-cols-3">
        <Stat
          label="Skills extracted"
          value={passport?.skills.length.toString() ?? "—"}
          loading={stage === "extract" || stage === "config"}
        />
        <Stat
          label="Tasks scored"
          value={passport?.tasks.length.toString() ?? "—"}
          loading={
            stage === "extract" || stage === "config" || stage === "risk"
          }
        />
        <Stat
          label="Automation exposure"
          value={exposure === null ? "—" : `${Math.round(exposure * 100)}%`}
          loading={stage !== "done"}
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
      </div>
      {text && (
        <details className="mt-4 rounded-lg border border-slate-100 bg-slate-50/60 p-3 text-xs text-slate-700">
          <summary className="cursor-pointer font-semibold text-slate-700">
            Original input
          </summary>
          <pre className="mt-2 whitespace-pre-wrap break-words font-mono text-[11px] leading-relaxed text-slate-700">
            {text}
          </pre>
        </details>
      )}
    </section>
  );
}

function Stat({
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
  /** When provided, render an animated CountUp instead of the static value. */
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
    <div className="rounded-lg border border-hair bg-paper p-3">
      <div className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </div>
      <div className={`mt-1 font-mono text-2xl font-semibold ${colour}`}>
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

function SkillsSection({
  passport,
  text,
  loading,
}: {
  passport: SkillPassport | null;
  text: string | null;
  loading: boolean;
}) {
  const skills = useMemo(() => passport?.skills ?? [], [passport]);
  const insight = useMemo(() => {
    if (skills.length === 0) return null;
    const high = skills.filter((s) => s.confidence >= 0.8).length;
    const total = skills.length;
    if (total < 3) return null;
    return `${high} of ${total} skills extracted with high confidence — each cites verbatim text from your input.`;
  }, [skills]);

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <header className="flex items-end justify-between">
        <div>
          <h2 className="text-lg font-semibold text-ink">Extracted skills</h2>
          <p className="mt-1 text-xs text-slate-600">
            Click any skill to see the verbatim quote it came from.
          </p>
        </div>
        {skills.length > 0 && (
          <span className="text-xs text-slate-500">{skills.length} skills</span>
        )}
      </header>
      {insight && (
        <p className="mt-2 italic text-[13px] leading-snug text-slate-700">
          {insight}
        </p>
      )}
      {loading && skills.length === 0 ? (
        <SkillSkeleton />
      ) : (
        <motion.ul
          className="mt-4 grid gap-3 sm:grid-cols-2"
          variants={stagger(0.05)}
          initial="hidden"
          animate="show"
          // Re-stagger when the skill set changes (country switch)
          key={skills.map((s) => s.esco_uri).join("|")}
        >
          {skills.map((s) => (
            <motion.li key={s.esco_uri} variants={fadeUp}>
              <SkillCard skill={s} sourceText={text ?? undefined} />
            </motion.li>
          ))}
        </motion.ul>
      )}
    </section>
  );
}

function SkillSkeleton() {
  return (
    <ul className="mt-4 grid gap-3 sm:grid-cols-2">
      {Array.from({ length: 4 }).map((_, i) => (
        <li
          key={i}
          className="h-20 animate-pulse rounded-lg border border-slate-200 bg-slate-50"
        />
      ))}
    </ul>
  );
}

function RiskSection({
  passport,
  config,
  loading,
}: {
  passport: SkillPassport | null;
  config: CountryConfig | null;
  loading: boolean;
}) {
  if (!passport || passport.tasks.length === 0) {
    return (
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-semibold text-ink">Automation risk</h2>
        <p className="mt-2 text-xs text-slate-600">
          {loading ? "Scoring tasks…" : "Risk not yet computed."}
        </p>
        <div className="mt-4 h-32 animate-pulse rounded-lg bg-slate-50" />
      </section>
    );
  }
  return (
    <RiskBreakdown
      tasks={passport.tasks}
      weightedExposure={passport.weighted_automation_exposure}
      calibrationFactor={config?.automation_calibration.factor}
      countryLabel={config?.country.display_name}
    />
  );
}

function OpportunitySection({
  opportunities,
  config,
  loading,
}: {
  opportunities: OpportunityMatch[] | null;
  config: CountryConfig | null;
  loading: boolean;
}) {
  if (!opportunities) {
    return (
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-semibold text-ink">Opportunities</h2>
        <p className="mt-2 text-xs text-slate-600">
          {loading ? "Matching opportunities…" : "No opportunities yet."}
        </p>
        <div className="mt-4 h-40 animate-pulse rounded-lg bg-slate-50" />
      </section>
    );
  }
  return <OpportunityList opportunities={opportunities} config={config} />;
}
