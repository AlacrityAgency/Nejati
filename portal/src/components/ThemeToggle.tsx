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
  if (stored) {
    document.documentElement.dataset.theme = stored;
  } else {
    delete document.documentElement.dataset.theme;
  }
}

export function ThemeToggle() {
  const [rendered, setRendered] = useState<ResolvedScheme>("light");

  useEffect(() => {
    setRendered(getRenderedScheme());

    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => setRendered(getRenderedScheme());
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

  const isDark = rendered === "dark";

  return (
    <button
      type="button"
      onClick={handleToggle}
      aria-label={isDark ? "تغییر به تم روشن" : "تغییر به تم تیره"}
      className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-subtle px-2.5 py-1.5 text-xs font-medium text-ink transition-colors hover:border-line-strong hover:bg-elevated"
    >
      {isDark ? <SunIcon className="h-3.5 w-3.5 text-warn" /> : <MoonIcon className="h-3.5 w-3.5 text-brand" />}
      <span>{isDark ? "روشن" : "تیره"}</span>
    </button>
  );
}
