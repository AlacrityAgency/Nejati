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
  is_system_admin?: boolean;
  active_project_code?: string | null;
  projects: Array<ProjectOption & { role_code?: string }>;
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
  const [accessDenied, setAccessDenied] = useState(false);
  const [authReady, setAuthReady] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [roleCode, setRoleCode] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setChatResetKey((k) => k + 1);
    setAccessDenied(false);
    setAuthReady(false);

    async function initWorkspace() {
      try {
        const me = await apiFetch<MeResponse>("/api/v1/auth/me");
        if (cancelled) return;
        if (me.projects.length > 0) setProjects(me.projects);
        setIsAdmin(Boolean(me.is_system_admin));

        const matched = me.projects.find((p) => p.project_code === projectCode);
        setRoleCode(matched?.role_code || null);

        if (!me.is_system_admin && !matched) {
          setAccessDenied(true);
          setAuthReady(true);
          return;
        }

        if (me.active_project_code !== projectCode) {
          await apiFetch("/api/v1/workspaces/switch", {
            method: "POST",
            body: JSON.stringify({ project_code: projectCode }),
          });
        }
        if (cancelled) return;
        setAuthReady(true);

        const artRes = await apiFetch<{
          items: Array<{ artifact_id: string; artifact_type: string; title_fa: string }>;
        }>(`/api/v1/projects/${projectCode}/artifacts`);
        if (!cancelled) setArtifacts(artRes.items || []);
      } catch (err: unknown) {
        if (cancelled) return;
        const status = (err as { status?: number })?.status;
        if (status === 403) {
          setAccessDenied(true);
        }
        setAuthReady(true);
        setArtifacts([]);
      }
    }

    void initWorkspace();
    return () => {
      cancelled = true;
    };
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
          {(isAdmin || roleCode === "OPERATOR" || roleCode === "MANAGER") && (
            <Link
              href={`/operator/${projectCode}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-subtle px-3 py-1.5 font-medium text-ink transition-colors hover:bg-elevated"
            >
              <ServerIcon className="h-3.5 w-3.5 text-ink-secondary" />
              <span>اپراتور</span>
            </Link>
          )}
          {isAdmin && (
            <Link
              href="/admin"
              className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-subtle px-3 py-1.5 font-medium text-ink transition-colors hover:bg-elevated"
            >
              <ShieldIcon className="h-3.5 w-3.5 text-ink-secondary" />
              <span>مدیریت</span>
            </Link>
          )}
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

      {accessDenied ? (
        <main className="mx-auto mt-16 max-w-md rounded-2xl border border-err/30 bg-surface p-6 text-center shadow-sm">
          <h1 className="text-base font-bold text-err">عدم دسترسی (۴۰۳)</h1>
          <p className="mt-2 text-xs text-ink-secondary">
            شما مجوز دسترسی به پروژه <span className="font-mono" dir="ltr">{projectCode}</span> را ندارید.
          </p>
          {projects[0] && projects[0].project_code !== projectCode && (
            <Link
              href={`/workspace/${projects[0].project_code}`}
              className="mt-4 inline-block rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-brand-on"
            >
              رفتن به پروژه مجاز ({projects[0].project_code})
            </Link>
          )}
        </main>
      ) : !authReady ? (
        <div className="p-8 text-center text-xs text-ink-secondary">در حال بارگذاری فضای کاری...</div>
      ) : (
        <SplitViewport
          primaryReport={
            <PbirsIframe
              projectCode={projectCode}
              mockMode={process.env.NEXT_PUBLIC_MOCK_PBI_MODE === "true"}
              embedUrl={
                process.env.NEXT_PUBLIC_PBI_EMBED_URL ||
                "https://app.powerbi.com/view?r=eyJrIjoiNWFjOTcxNjktODIzNy00OTlkLThjODktMWM1MGYwNzk0NzJlIiwidCI6IjlkMzA2MDc4LThlYTgtNGExZi05NDUyLWU0MzkxZDlkMWI0OSIsImMiOjF9"
              }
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
      )}
    </div>
  );
}
