"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { AssistantPanel } from "@/components/AssistantPanel";
import { CubeIcon, ServerIcon, ShieldIcon } from "@/components/Icons";
import { PbirsIframe } from "@/components/PbirsIframe";
import { SplitViewport } from "@/components/SplitViewport";
import { ThemeToggle } from "@/components/ThemeToggle";
import { ProjectOption, WorkspaceSwitcher } from "@/components/WorkspaceSwitcher";

interface MeResponse {
  username: string;
  projects: ProjectOption[];
}

export default function WorkspacePage({
  params,
}: {
  params: Promise<{ projectCode: string }>;
}) {
  const { projectCode } = use(params);
  const [projects, setProjects] = useState<ProjectOption[]>([
    { project_id: "p1", project_code: projectCode, project_title_fa: `پروژه ${projectCode}` },
  ]);
  const [artifacts, setArtifacts] = useState<
    Array<{ artifact_id: string; artifact_type: string; title_fa: string }>
  >([]);
  const [chatResetKey, setChatResetKey] = useState(0);

  useEffect(() => {
    setChatResetKey((k) => k + 1);
    apiFetch<MeResponse>("/api/v1/auth/me")
      .then((me) => {
        if (me.projects.length > 0) setProjects(me.projects);
      })
      .catch(() => {});
    apiFetch<{ items: Array<{ artifact_id: string; artifact_type: string; title_fa: string }> }>(
      `/api/v1/projects/${projectCode}/artifacts`
    )
      .then((res) => setArtifacts(res.items || []))
      .catch(() => setArtifacts([]));
  }, [projectCode]);

  return (
    <div className="min-h-screen bg-canvas">
      <header className="flex h-16 items-center justify-between gap-3 border-b border-line bg-surface px-4">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-subtle text-brand">
              <CubeIcon className="h-4 w-4" />
            </span>
            <span className="text-sm font-bold text-ink sm:text-base">پورتال BIM</span>
          </div>

          <WorkspaceSwitcher
            currentProjectCode={projectCode}
            projects={projects}
            onSwitched={() => setChatResetKey((k) => k + 1)}
          />

          <span className="hidden rounded-full bg-ok-bg px-2.5 py-1 text-[11px] font-semibold text-ok md:inline">
            هم‌تراز با گزارش
          </span>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <ThemeToggle />
          <Link
            href={`/operator/${projectCode}`}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-subtle px-3 py-1.5 font-medium text-ink transition-colors hover:bg-elevated"
          >
            <ServerIcon className="h-3.5 w-3.5 text-ink-secondary" />
            <span>اپراتور</span>
          </Link>
          <Link
            href="/admin"
            className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-subtle px-3 py-1.5 font-medium text-ink transition-colors hover:bg-elevated"
          >
            <ShieldIcon className="h-3.5 w-3.5 text-ink-secondary" />
            <span>مدیریت</span>
          </Link>
          <button
            type="button"
            onClick={async () => {
              await fetch("/api/v1/auth/logout", { method: "POST", credentials: "include" }).catch(() => {});
              window.location.href = "/login";
            }}
            className="rounded-lg border border-err/30 bg-err-bg px-3 py-1.5 font-semibold text-err transition-colors hover:opacity-90"
          >
            خروج
          </button>
        </div>
      </header>

      <SplitViewport
        primaryReport={
          <PbirsIframe
            projectCode={projectCode}
            mockMode={process.env.NEXT_PUBLIC_MOCK_PBI_MODE === "true"}
          />
        }
        assistantPanel={
          <AssistantPanel
            key={`${projectCode}-${chatResetKey}`}
            projectCode={projectCode}
            artifacts={artifacts}
          />
        }
      />
    </div>
  );
}
