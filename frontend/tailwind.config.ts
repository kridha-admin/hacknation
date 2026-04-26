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
        ink: "#0F172A",
        paper: "#FAFAF9",
        accent: "#0EA5E9",
        warn: "#F59E0B",
        risk: "#DC2626",
        ok: "#16A34A",
      },
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "-apple-system", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
