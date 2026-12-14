"use client";

import { useEffect, useState } from "react";
import { MoonIcon, SunIcon } from "./Icons";

type ResolvedScheme = "light" | "dark";

function getSystemScheme(): ResolvedScheme {
  if (typeof window === "undefined") return "light";
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function getRenderedScheme(): ResolvedScheme {
  if (typeof window === "undefined") return "light";
  try {
    const stored = localStorage.getItem("color-scheme");
    if (stored === "light" || stored === "dark") return stored;
  } catch {
    // Ignore blocked storage
  }
  return getSystemScheme();
}

function applyScheme(stored: "light" | "dark" | null) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.setAttribute("content", stored ?? "light dark");
  }
  const root = document.documentElement;
  if (stored) {
    root.dataset.theme = stored;
  } else {
    delete root.dataset.theme;
  }
  const resolved = stored ?? getSystemScheme();
  root.classList.toggle("dark", resolved === "dark");
}

export function ThemeToggle() {
  const [mounted, setMounted] = useState(false);
  const [rendered, setRendered] = useState<ResolvedScheme>("light");

  useEffect(() => {
    setMounted(true);
    setRendered(getRenderedScheme());

    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => {
      const next = getRenderedScheme();
      setRendered(next);
      document.documentElement.classList.toggle("dark", next === "dark");
    };
    const onStorage = (e: StorageEvent) => {
      if (e.key === "color-scheme") {
        const val = e.newValue === "light" || e.newValue === "dark" ? e.newValue : null;
        applyScheme(val);
        sync();
      }
    };

    mq.addEventListener("change", sync);
    window.addEventListener("storage", onStorage);
    return () => {
      mq.removeEventListener("change", sync);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  function handleToggle() {
    const target: ResolvedScheme = rendered === "dark" ? "light" : "dark";
    const sys = getSystemScheme();
    const toStore = target === sys ? null : target;
    try {
      if (toStore) {
        localStorage.setItem("color-scheme", toStore);
      } else {
        localStorage.removeItem("color-scheme");
      }
    } catch {
      // Apply in-memory even if storage is blocked
    }
    applyScheme(toStore);
    setRendered(target);
  }

  if (!mounted) {
    return (
      <span
        aria-hidden="true"
        className="inline-flex h-8 w-[72px] items-center justify-center rounded-lg border border-line bg-surface/60"
      />
    );
  }

  const isDark = rendered === "dark";

  return (
    <button
      type="button"
      onClick={handleToggle}
      aria-label={isDark ? "تغییر به تم روشن" : "تغییر به تم تیره"}
      aria-pressed={isDark}
      className="group relative inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 text-xs font-medium text-ink-secondary shadow-sm transition-all duration-150 hover:border-line-strong hover:bg-subtle hover:text-ink active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/50 focus-visible:ring-offset-2 focus-visible:ring-offset-canvas"
    >
      <span className="relative flex h-3.5 w-3.5 items-center justify-center overflow-hidden">
        <SunIcon
          className={`h-3.5 w-3.5 text-warn transition-all duration-200 ${
            isDark ? "rotate-0 scale-100 opacity-100" : "-rotate-90 scale-0 opacity-0 absolute"
          }`}
        />
        <MoonIcon
          className={`h-3.5 w-3.5 text-ai transition-all duration-200 ${
            isDark ? "rotate-90 scale-0 opacity-0 absolute" : "rotate-0 scale-100 opacity-100"
          }`}
        />
      </span>
      <span>{isDark ? "روشن" : "تیره"}</span>
    </button>
  );
}
