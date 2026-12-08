"use client";

import { useRouter } from "next/navigation";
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

  async function handleChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const nextCode = e.target.value;
    if (!nextCode || nextCode === currentProjectCode) return;
    await apiFetch("/api/v1/workspaces/switch", {
      method: "POST",
      body: JSON.stringify({ project_code: nextCode }),
    });
    if (onSwitched) onSwitched();
    router.push(`/workspace/${nextCode}`);
  }

  return (
    <select
      aria-label="انتخاب فضای پروژه"
      value={currentProjectCode}
      onChange={handleChange}
      className="rounded-xl border border-line-strong bg-subtle px-3 py-1.5 text-xs font-semibold text-ink outline-none transition-colors hover:border-brand focus:border-brand sm:text-sm"
    >
      {projects.map((p) => (
        <option key={p.project_code} value={p.project_code}>
          {p.project_title_fa} ({p.project_code})
        </option>
      ))}
    </select>
  );
}
