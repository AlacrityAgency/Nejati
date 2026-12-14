"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ChevronDownIcon, CubeIcon, SpinnerIcon } from "@/components/Icons";
import { apiFetch } from "@/lib/api-client";

export interface ProjectOption {
  project_id: string;
  project_code: string;
  project_title_fa: string;
}

interface WorkspaceSwitcherProps {
  currentProjectCode: string;
  projects: ProjectOption[];
  onSwitched?: () => void;
}

export function WorkspaceSwitcher({
  currentProjectCode,
  projects,
  onSwitched,
}: WorkspaceSwitcherProps) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const nextCode = e.target.value;
    if (!nextCode || nextCode === currentProjectCode || loading) return;
    setError(null);
    setLoading(true);
    try {
      await apiFetch("/api/v1/workspaces/switch", {
        method: "POST",
        body: JSON.stringify({ project_code: nextCode }),
      });
      if (onSwitched) onSwitched();
      router.push(`/workspace/${nextCode}`);
    } catch {
      setError("خطا در تغییر فضای پروژه");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="inline-flex flex-wrap items-center gap-2">
      <div className="relative inline-flex items-center">
        <span className="pointer-events-none absolute start-2.5 flex items-center text-ink-muted">
          {loading ? (
            <SpinnerIcon className="h-3.5 w-3.5 text-ai" />
          ) : (
            <CubeIcon className="h-3.5 w-3.5" />
          )}
        </span>

        <select
          aria-label="انتخاب فضای پروژه"
          value={currentProjectCode}
          disabled={loading || projects.length === 0}
          onChange={handleChange}
          className="h-8 cursor-pointer appearance-none rounded-xl border border-line bg-surface ps-8 pe-8 text-xs font-semibold text-ink shadow-sm transition-all duration-150 hover:border-line-strong hover:bg-subtle focus:border-ai focus:outline-none focus:ring-2 focus:ring-ai/20 disabled:cursor-not-allowed disabled:opacity-55 sm:text-xs"
        >
          {projects.map((p) => (
            <option key={p.project_code} value={p.project_code}>
              {p.project_title_fa} ({p.project_code})
            </option>
          ))}
        </select>

        <ChevronDownIcon className="pointer-events-none absolute end-2.5 h-3.5 w-3.5 text-ink-muted" />
      </div>

      {error && (
        <span
          role="alert"
          className="rounded-lg border border-err/25 bg-err-bg px-2 py-0.5 text-[11px] font-medium text-err"
        >
          {error}
        </span>
      )}
    </div>
  );
}
