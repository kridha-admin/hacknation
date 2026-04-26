"use client";

import { useRouter } from "next/navigation";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, FileText, Globe2, Sparkles } from "lucide-react";
import { CountrySwitcher } from "@/components/CountrySwitcher";
import type { CountrySlug } from "@/lib/api";
import { SAMPLE_INPUT_AMARA } from "@/lib/mocks";

const STORAGE_KEY = "unmapped:input";

export default function Home() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [country, setCountry] = useState<CountrySlug>("ghana");
  const [submitting, setSubmitting] = useState(false);

  // Restore in-progress input on revisit (no DB by design — sessionStorage).
  useEffect(() => {
    const saved = sessionStorage.getItem(STORAGE_KEY);
    if (saved) setText(saved);
  }, []);

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const value = text.trim();
    if (value.length === 0) return;
    setSubmitting(true);
    sessionStorage.setItem(STORAGE_KEY, value);
    const params = new URLSearchParams({ country });
    router.push(`/passport?${params.toString()}`);
  }

  function fillSample() {
    setText(SAMPLE_INPUT_AMARA);
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-6 px-5 pb-24 pt-10 sm:gap-8 sm:px-8 sm:pt-14">
      <header className="space-y-2">
        <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-[0.18em] text-slate-500">
          <Sparkles className="h-3.5 w-3.5 text-accent" aria-hidden />
          UNMAPPED · v0.1
        </div>
        <h1 className="text-3xl font-semibold leading-tight tracking-tight text-ink sm:text-4xl">
          Tell us what you do. <br className="hidden sm:block" />
          We&rsquo;ll cite the evidence.
        </h1>
        <p className="text-sm text-slate-600 sm:text-base">
          Open infrastructure for skills-to-opportunity matching in low- and
          middle-income countries. Type messy. We&rsquo;ll handle it.
        </p>
      </header>

      <form
        onSubmit={onSubmit}
        className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5"
      >
        <label
          htmlFor="experience"
          className="mb-2 flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-600"
        >
          <span className="inline-flex items-center gap-1.5">
            <FileText className="h-3.5 w-3.5" aria-hidden />
            Your life experience (any language, broken English fine)
          </span>
          <button
            type="button"
            onClick={fillSample}
            className="text-[11px] font-medium text-accent hover:underline"
          >
            Fill with Amara&rsquo;s example
          </button>
        </label>
        <textarea
          id="experience"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={`fix phones 5 yrs\nspeak twi eng fr\nhelp aunt shop whatsapp\nlearn python youtube`}
          rows={9}
          className="w-full resize-y rounded-lg border border-slate-200 bg-paper p-3 font-mono text-sm leading-relaxed text-ink placeholder:text-slate-400 focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/30"
          required
          minLength={4}
        />

        <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="mb-1.5 inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-600">
              <Globe2 className="h-3.5 w-3.5" aria-hidden />
              Run for
            </div>
            <CountrySwitcher value={country} onChange={setCountry} />
          </div>

          <div className="flex flex-col items-stretch gap-2 sm:flex-row sm:items-center">
            <button
              type="submit"
              disabled={submitting || text.trim().length === 0}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-ink px-4 py-2 text-sm font-semibold text-white shadow-sm transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {submitting ? "Building passport…" : "Build passport"}
              <ArrowRight className="h-4 w-4" aria-hidden />
            </button>
            <Link
              href="/compare"
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50"
            >
              Compare countries
            </Link>
          </div>
        </div>
      </form>

      <section className="grid gap-3 sm:grid-cols-3">
        <Tile
          n="01"
          title="Evidence layer"
          body="Every skill cites the verbatim text it came from. Click to see the quote."
        />
        <Tile
          n="02"
          title="Task-level risk"
          body="Decompose work into 5–8 tasks. Score each. Honest, weighted."
        />
        <Tile
          n="03"
          title="Feasibility filter"
          body="✅ Feasible · ⚠️ Stretch · ❌ Unrealistic — with one-line reasons."
        />
      </section>

      <p className="text-xs text-slate-500">
        We don&rsquo;t store your input. Country parameters are inputs, not
        hardcoded assumptions — switch on the passport page to see them flip.
      </p>
    </main>
  );
}

function Tile({ n, title, body }: { n: string; title: string; body: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3">
      <div className="font-mono text-[10px] uppercase tracking-wide text-slate-400">
        {n}
      </div>
      <div className="mt-1 text-sm font-semibold text-ink">{title}</div>
      <div className="mt-0.5 text-xs leading-snug text-slate-600">{body}</div>
    </div>
  );
}
