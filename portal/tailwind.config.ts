import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class", '[data-theme="dark"]'],
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Vazirmatn", "Tahoma", "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
      colors: {
        canvas: "var(--bg-canvas)",
        chrome: "var(--bg-chrome)",
        surface: "var(--bg-surface)",
        subtle: "var(--bg-surface-subtle)",
        hover: "var(--bg-surface-hover)",
        elevated: "var(--bg-elevated)",
        ink: "var(--text-primary)",
        "ink-secondary": "var(--text-secondary)",
        "ink-muted": "var(--text-muted)",
        line: "var(--border-default)",
        "line-strong": "var(--border-strong)",
        "line-subtle": "var(--border-subtle)",
        brand: "var(--brand-primary)",
        "brand-hover": "var(--brand-primary-hover)",
        "brand-subtle": "var(--brand-primary-subtle)",
        "brand-on": "var(--brand-on-primary)",
        ai: "var(--ai-accent)",
        "ai-hover": "var(--ai-accent-hover)",
        "ai-subtle": "var(--ai-accent-subtle)",
        "ai-on": "var(--ai-accent-on)",
        teal: "var(--accent-teal)",
        "teal-bg": "var(--accent-teal-bg)",
        ok: "var(--status-success)",
        "ok-bg": "var(--status-success-bg)",
        "ok-on": "var(--status-success-on)",
        warn: "var(--status-warning)",
        "warn-bg": "var(--status-warning-bg)",
        "warn-on": "var(--status-warning-on)",
        err: "var(--status-danger)",
        "err-bg": "var(--status-danger-bg)",
        "err-on": "var(--status-danger-on)",
        info: "var(--status-info)",
        "info-bg": "var(--status-info-bg)",
        "info-on": "var(--status-info-on)",
      },
      boxShadow: {
        card: "var(--shadow-card)",
        composer: "var(--shadow-composer)",
        popover: "var(--shadow-popover)",
        modal: "var(--shadow-modal)",
      },
    },
  },
  plugins: [],
};

export default config;
