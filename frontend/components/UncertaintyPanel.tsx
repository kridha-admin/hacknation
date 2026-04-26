"use client";

import { CheckCircle2, HelpCircle, Search } from "lucide-react";
import type { Uncertainty } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Props {
  uncertainty: Uncertainty;
  className?: string;
}

/**
 * BRIEF §4 differentiator 5 — three-bucket honest panel.
 * NOT a fallback; this is a first-class output.
 */
export function UncertaintyPanel({ uncertainty, className }: Props) {
  return (
    <section
      className={cn(
        "rounded-xl border border-slate-200 bg-white p-5 shadow-sm",
        className
      )}
      aria-label="Uncertainty"
    >
      <header>
        <h2 className="text-lg font-semibold text-ink">What we know · don&rsquo;t</h2>
        <p className="mt-1 text-xs text-slate-600">
          We don&rsquo;t pretend. Honest about what would improve this passport.
        </p>
      </header>

      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <Bucket
          tone="ok"
          icon={<CheckCircle2 className="h-4 w-4" />}
          title="We&rsquo;re confident about"
          items={uncertainty.confident_about}
        />
        <Bucket
          tone="warn"
          icon={<HelpCircle className="h-4 w-4" />}
          title="We&rsquo;re unsure about"
          items={uncertainty.unsure_about}
        />
        <Bucket
          tone="info"
          icon={<Search className="h-4 w-4" />}
          title="Missing info"
          items={uncertainty.missing_info}
        />
      </div>
    </section>
  );
}

function Bucket({
  tone,
  icon,
  title,
  items,
}: {
  tone: "ok" | "warn" | "info";
  icon: React.ReactNode;
  title: string;
  items: string[];
}) {
  const palette = {
    ok: "border-ok/30 bg-ok/5 text-ok",
    warn: "border-warn/30 bg-warn/5 text-warn",
    info: "border-slate-200 bg-slate-50 text-slate-600",
  }[tone];

  return (
    <div className="rounded-lg border border-slate-200 bg-white">
      <div
        className={cn(
          "flex items-center gap-1.5 rounded-t-lg border-b px-3 py-2 text-xs font-semibold",
          palette
        )}
      >
        {icon}
        <span>{title}</span>
        <span className="ml-auto font-mono text-[11px] opacity-70">
          {items.length}
        </span>
      </div>
      <ul className="space-y-1 p-3 text-sm text-slate-800">
        {items.length === 0 && (
          <li className="text-xs italic text-slate-500">— none —</li>
        )}
        {items.map((it, i) => (
          <li key={i} className="leading-snug">
            {it}
          </li>
        ))}
      </ul>
    </div>
  );
}
