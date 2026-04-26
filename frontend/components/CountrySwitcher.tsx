"use client";

import { motion, useReducedMotion } from "framer-motion";
import { COUNTRY_FLAG, COUNTRY_LABEL, type CountrySlug } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Props {
  value: CountrySlug;
  onChange: (next: CountrySlug) => void;
  disabled?: boolean;
  className?: string;
}

const COUNTRIES: CountrySlug[] = ["ghana", "india_rural"];

/**
 * Segmented two-way switch. The active pill slides between countries via
 * a shared `layoutId` — one of the most defensible bits of UI delight.
 * Changing the value should re-issue the full pipeline — that orchestration
 * lives on the parent page, not in here.
 */
export function CountrySwitcher({ value, onChange, disabled, className }: Props) {
  const reduced = useReducedMotion();
  return (
    <div
      role="radiogroup"
      aria-label="Country"
      className={cn(
        "inline-flex rounded-lg border border-hair bg-white p-0.5 text-sm shadow-sm",
        className
      )}
    >
      {COUNTRIES.map((c) => {
        const active = c === value;
        return (
          <button
            key={c}
            type="button"
            role="radio"
            aria-checked={active}
            disabled={disabled}
            onClick={() => !active && onChange(c)}
            className={cn(
              "relative flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors",
              "disabled:cursor-not-allowed disabled:opacity-60",
              active ? "text-white" : "text-ink hover:bg-paper"
            )}
          >
            {active && (
              <motion.span
                layoutId="country-switcher-pill"
                aria-hidden
                className="absolute inset-0 rounded-md bg-ink shadow-sm"
                transition={
                  reduced
                    ? { duration: 0 }
                    : { type: "spring", stiffness: 380, damping: 32 }
                }
              />
            )}
            <span className="relative z-10" aria-hidden>
              {COUNTRY_FLAG[c]}
            </span>
            <span className="relative z-10">{COUNTRY_LABEL[c]}</span>
          </button>
        );
      })}
    </div>
  );
}
