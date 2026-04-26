"use client";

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
 * Segmented two-way switch. Changing it should re-issue the full pipeline
 * — that orchestration lives on the parent page, not in here.
 */
export function CountrySwitcher({ value, onChange, disabled, className }: Props) {
  return (
    <div
      role="radiogroup"
      aria-label="Country"
      className={cn(
        "inline-flex rounded-lg border border-slate-200 bg-white p-0.5 text-sm shadow-sm",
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
              "flex items-center gap-1.5 rounded-md px-3 py-1.5 transition-colors",
              "disabled:cursor-not-allowed disabled:opacity-60",
              active
                ? "bg-ink text-white shadow-sm"
                : "text-slate-700 hover:bg-slate-50"
            )}
          >
            <span aria-hidden>{COUNTRY_FLAG[c]}</span>
            <span>{COUNTRY_LABEL[c]}</span>
          </button>
        );
      })}
    </div>
  );
}
