"use client";

import type { Uncertainty } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Props {
  uncertainty: Uncertainty;
  className?: string;
}

/**
 * BRIEF §4 differentiator 5 — honest panel.
 *
 * Split into "Limits of the input" (what the user gave us is incomplete) and
 * "Limits of the model" (what we genuinely cannot know yet). Verbatim line at
 * the bottom: "This is an aid to a conversation, not a decision."
 *
 * The tri-bucket payload from the backend (confident / unsure / missing) is
 * mapped:
 *   confident_about → small lede pill
 *   unsure_about    → "Limits of the model" (we extracted but aren't sure)
 *   missing_info    → "Limits of the input" (more from the user would fix this)
 */
export function UncertaintyPanel({ uncertainty, className }: Props) {
  const limitsOfInput = uncertainty.missing_info;
  const limitsOfModel = uncertainty.unsure_about;
  const confident = uncertainty.confident_about;

  return (
    <section
      className={cn(
        "rounded-2xl border border-hair bg-white p-5 shadow-sm",
        className
      )}
      aria-label="Uncertainty"
    >
      <header>
        <h2 className="text-lg font-semibold tracking-tightish text-ink">
          What we&rsquo;re honest about
        </h2>
        <p className="mt-1 text-xs text-muted">
          We don&rsquo;t pretend. These are the parts of the passport you should
          read with a fingertip on the table.
        </p>
      </header>

      {confident.length > 0 && (
        <div className="mt-4 rounded-lg border border-durable/20 bg-[rgb(var(--durable-bg))] px-3 py-2 text-xs">
          <span className="font-mono text-[10px] uppercase tracking-wide text-[rgb(var(--durable))]">
            We&rsquo;re confident about
          </span>
          <span className="ml-2 text-ink">{confident.join(" · ")}</span>
        </div>
      )}

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <Bucket
          tone="model"
          title="Limits of the model"
          subtitle="What we extracted but can't fully verify."
          items={limitsOfModel}
        />
        <Bucket
          tone="input"
          title="Limits of the input"
          subtitle="What more from you would sharpen this passport."
          items={limitsOfInput}
        />
      </div>

      <p className="mt-5 border-t border-hair pt-4 text-center text-[13px] italic text-muted">
        This is an aid to a conversation, not a decision.
      </p>
    </section>
  );
}

function Bucket({
  tone,
  title,
  subtitle,
  items,
}: {
  tone: "model" | "input";
  title: string;
  subtitle: string;
  items: string[];
}) {
  return (
    <div className="rounded-lg border border-hair bg-white">
      <div className="border-b border-hair px-3 pb-2 pt-3">
        <div className="flex items-center justify-between">
          <h3 className="font-mono text-[11px] font-semibold uppercase tracking-wide text-ink">
            {title}
          </h3>
          <span className="font-mono text-[11px] text-muted">{items.length}</span>
        </div>
        <p className="mt-0.5 text-[11px] leading-snug text-muted">{subtitle}</p>
      </div>
      <ul className="space-y-1.5 p-3 text-sm leading-snug text-ink">
        {items.length === 0 ? (
          <li className="text-xs italic text-muted">— none surfaced —</li>
        ) : (
          items.map((it, i) => (
            <li key={i} className="flex gap-2">
              <span
                aria-hidden
                className={
                  tone === "model"
                    ? "mt-1 h-1 w-1 shrink-0 rounded-full bg-[rgb(var(--medium))]"
                    : "mt-1 h-1 w-1 shrink-0 rounded-full bg-[rgb(var(--unrealistic))]"
                }
              />
              <span>{it}</span>
            </li>
          ))
        )}
      </ul>
    </div>
  );
}
