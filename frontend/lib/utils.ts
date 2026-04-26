import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatPct(n: number, digits = 0): string {
  return `${(n * 100).toFixed(digits)}%`;
}

export function formatUsd(n: number): string {
  if (n >= 1000) return `$${Math.round(n).toLocaleString()}`;
  return `$${Math.round(n)}`;
}

export function formatLocal(n: number): string {
  return n.toLocaleString();
}

export function riskBand(score: number): "low" | "medium" | "high" {
  if (score < 0.3) return "low";
  if (score < 0.6) return "medium";
  return "high";
}
