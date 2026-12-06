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
      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-800"
    >
      {projects.map((p) => (
        <option key={p.project_code} value={p.project_code}>
          {p.project_title_fa} ({p.project_code})
        </option>
      ))}
    </select>
  );
}
