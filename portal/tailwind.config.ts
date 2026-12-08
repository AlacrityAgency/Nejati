import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Vazirmatn", "Tahoma", "sans-serif"],
      },
      colors: {
        canvas: "var(--bg-canvas)",
        surface: "var(--bg-surface)",
        subtle: "var(--bg-surface-subtle)",
        elevated: "var(--bg-elevated)",
        ink: "var(--text-primary)",
        "ink-secondary": "var(--text-secondary)",
        "ink-muted": "var(--text-muted)",
        line: "var(--border-default)",
        "line-strong": "var(--border-strong)",
        brand: "var(--brand-primary)",
        "brand-hover": "var(--brand-primary-hover)",
        "brand-subtle": "var(--brand-primary-subtle)",
        "brand-on": "var(--brand-on-primary)",
        teal: "var(--accent-teal)",
        "teal-bg": "var(--accent-teal-bg)",
        ok: "var(--status-success)",
        "ok-bg": "var(--status-success-bg)",
        warn: "var(--status-warning)",
        "warn-bg": "var(--status-warning-bg)",
        err: "var(--status-danger)",
        "err-bg": "var(--status-danger-bg)",
        info: "var(--status-info)",
        "info-bg": "var(--status-info-bg)",
      },
    },
  },
  plugins: [],
};

export default config;
