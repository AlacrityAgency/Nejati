"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { AssistantPanel } from "@/components/AssistantPanel";
import { PbirsIframe } from "@/components/PbirsIframe";
import { SplitViewport } from "@/components/SplitViewport";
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
    <div className="min-h-screen bg-slate-100">
      <header className="flex h-16 items-center justify-between border-b bg-white px-4">
        <div className="flex items-center gap-4">
          <span className="text-base font-bold text-slate-900">پورتال BIM 4D/5D</span>
          <WorkspaceSwitcher
            currentProjectCode={projectCode}
            projects={projects}
            onSwitched={() => setChatResetKey((k) => k + 1)}
          />
          <span className="hidden rounded bg-slate-100 px-2.5 py-1 text-xs text-slate-600 md:inline">
            نسخه فعال و تاریخ برش هم‌تراز با PBIRS
          </span>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <Link
            href={`/operator/${projectCode}`}
            className="rounded-lg border border-slate-300 px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50"
          >
            کنسول اپراتور
          </Link>
          <Link
            href="/admin"
            className="rounded-lg border border-slate-300 px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50"
          >
            پنل مدیریت
          </Link>
        </div>
      </header>

      <SplitViewport
        primaryReport={<PbirsIframe projectCode={projectCode} mockMode={true} />}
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
