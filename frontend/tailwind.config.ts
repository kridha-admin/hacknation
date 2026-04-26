import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // UNMAPPED palette — calm, evidence-first
        ink: "#0F1115",
        paper: "#F6F7F9",
        accent: "#0EA5E9",
        // semantic
        warn: "#D97706",
        risk: "#DC2626",
        ok: "#16A34A",
        durable: "#16A34A",
        coral: "#DC2626",
        // hairline border token (paired with border-hair class)
        hair: "#D7DBE2",
        muted: "#6E7482",
      },
      fontFamily: {
        sans: [
          "var(--font-sans)",
          "-apple-system",
          "BlinkMacSystemFont",
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "sans-serif",
        ],
        mono: [
          "var(--font-mono)",
          "ui-monospace",
          "SFMono-Regular",
          "monospace",
        ],
      },
      letterSpacing: {
        tightish: "-0.01em",
      },
    },
  },
  plugins: [],
};

export default config;
