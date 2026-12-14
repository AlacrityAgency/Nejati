"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { AssistantPanel } from "@/components/AssistantPanel";
import { CubeIcon, ServerIcon, ShieldIcon, UserIcon } from "@/components/Icons";
import { LogoutButton } from "@/components/LogoutButton";
import { PbirsIframe, ProjectSummary } from "@/components/PbirsIframe";
import { SplitViewport } from "@/components/SplitViewport";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Badge, type BadgeTone, Skeleton } from "@/components/ui/Primitives";
import { ProjectOption, WorkspaceSwitcher } from "@/components/WorkspaceSwitcher";

interface MeResponse {
  username: string;
  is_system_admin?: boolean;
  active_project_code?: string | null;
  projects: Array<ProjectOption & { role_code?: string }>;
}

function mapSyncBadge(summary: ProjectSummary | null): {
  label: string;
  tone: BadgeTone;
} {
  if (!summary) {
    return { label: "در حال بررسی هم‌ترازی", tone: "neutral" };
  }
  switch (summary.pbirs_sync_state) {
    case "SYNCED":
      return { label: "هم‌تراز با گزارش", tone: "ok" };
    case "REFRESH_FAILED":
      return { label: "هشدار عدم هم‌ترازی نسخه", tone: "err" };
    case "PENDING":
      return { label: "در انتظار انتشار نسخه", tone: "warn" };
    default:
      return summary.active_version_id
        ? { label: "هم‌تراز با گزارش", tone: "ok" }
        : { label: "در انتظار انتشار نسخه", tone: "warn" };
  }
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
  const [summary, setSummary] = useState<ProjectSummary | null>(null);
  const [chatResetKey, setChatResetKey] = useState(0);
  const [accessDenied, setAccessDenied] = useState(false);
  const [authReady, setAuthReady] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [roleCode, setRoleCode] = useState<string | null>(null);
  const [username, setUsername] = useState<string>("");

  useEffect(() => {
    let cancelled = false;
    setArtifacts([]);
    setSummary(null);
    setChatResetKey((k) => k + 1);
    setAccessDenied(false);
    setAuthReady(false);

    async function initWorkspace() {
      try {
        const me = await apiFetch<MeResponse>("/api/v1/auth/me");
        if (cancelled) return;
        setUsername(me.username || "");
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

        const [artRes, sumRes] = await Promise.allSettled([
          apiFetch<{
            items: Array<{ artifact_id: string; artifact_type: string; title_fa: string }>;
          }>(`/api/v1/projects/${projectCode}/artifacts`),
          apiFetch<ProjectSummary>(`/api/v1/projects/${projectCode}/summary`),
        ]);

        if (cancelled) return;
        if (artRes.status === "fulfilled") {
          setArtifacts(artRes.value.items || []);
        } else {
          setArtifacts([]);
        }
        if (sumRes.status === "fulfilled") {
          setSummary(sumRes.value);
        } else {
          setSummary(null);
        }
      } catch (err: unknown) {
        if (cancelled) return;
        const status = (err as { status?: number })?.status;
        if (status === 403) {
          setAccessDenied(true);
        }
        setAuthReady(true);
        setArtifacts([]);
        setSummary(null);
      }
    }

    void initWorkspace();
    return () => {
      cancelled = true;
    };
  }, [projectCode]);

  const configuredEmbedUrl =
    process.env.NEXT_PUBLIC_PBI_EMBED_URL || summary?.embed_url || undefined;
  const canOperate = isAdmin || roleCode === "OPERATOR" || roleCode === "MANAGER";
  const syncBadge = mapSyncBadge(summary);

  return (
    <div className="min-h-screen bg-canvas">
      <header className="sticky top-0 z-20 flex min-h-[52px] flex-wrap items-center justify-between gap-2 border-b border-line bg-chrome/90 px-3 py-1.5 backdrop-blur-md sm:h-[52px] sm:flex-nowrap sm:px-4 sm:py-0">
        {/* خوشه شروع: لوگو + انتخابگر پروژه + وضعیت هم‌ترازی */}
        <div className="flex min-w-0 items-center gap-2 sm:gap-2.5">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-line-strong bg-surface text-ink shadow-sm">
              <CubeIcon className="h-4 w-4 text-ai" />
            </span>
            <span className="hidden text-sm font-bold tracking-tight text-ink sm:inline">
              پورتال BIM
            </span>
          </div>

          <div className="min-w-0 max-w-[180px] sm:max-w-none">
            <WorkspaceSwitcher
              currentProjectCode={projectCode}
              projects={projects}
              onSwitched={() => setChatResetKey((k) => k + 1)}
            />
          </div>

          <Badge tone={syncBadge.tone} dot className="hidden md:inline-flex">
            {syncBadge.label}
          </Badge>
        </div>

        {/* خوشه پایان: کاربر فعلی + مسیرهای نقش‌محور + تم + خروج */}
        <div className="flex shrink-0 items-center gap-1.5 text-xs sm:gap-2">
          {username && (
            <span
              title={username}
              className="hidden h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 text-xs font-medium text-ink-secondary shadow-sm md:inline-flex"
            >
              <UserIcon className="h-3.5 w-3.5 text-ink-muted" />
              <span dir="ltr" className="ltr-island max-w-[110px] truncate font-mono text-[11px]">
                {username}
              </span>
            </span>
          )}

          {canOperate && (
            <Link
              href={`/operator/${projectCode}`}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 font-medium text-ink-secondary shadow-sm transition-colors hover:border-line-strong hover:bg-subtle hover:text-ink"
            >
              <ServerIcon className="h-3.5 w-3.5 text-teal" />
              <span className="hidden sm:inline">اپراتور</span>
            </Link>
          )}

          {isAdmin && (
            <Link
              href="/admin"
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 font-medium text-ink-secondary shadow-sm transition-colors hover:border-line-strong hover:bg-subtle hover:text-ink"
            >
              <ShieldIcon className="h-3.5 w-3.5 text-ai" />
              <span className="hidden sm:inline">مدیریت</span>
            </Link>
          )}

          <ThemeToggle />
          <LogoutButton />
        </div>
      </header>

      {accessDenied ? (
        <main className="mx-auto mt-16 max-w-md rounded-2xl border border-err/30 bg-surface p-6 text-center shadow-card">
          <h1 className="text-base font-bold text-err">عدم دسترسی (۴۰۳)</h1>
          <p className="mt-2 text-xs leading-6 text-ink-secondary">
            شما مجوز دسترسی به پروژه{" "}
            <span className="ltr-island font-mono" dir="ltr">
              {projectCode}
            </span>{" "}
            را ندارید.
          </p>
          {projects[0] && projects[0].project_code !== projectCode && (
            <Link
              href={`/workspace/${projects[0].project_code}`}
              className="mt-4 inline-flex h-9 items-center rounded-xl bg-brand px-4 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
            >
              رفتن به پروژه مجاز ({projects[0].project_code})
            </Link>
          )}
        </main>
      ) : !authReady ? (
        <div
          aria-label="در حال بارگذاری فضای کاری"
          className="flex h-[calc(100dvh-52px)] flex-col gap-3 p-3 lg:flex-row"
        >
          {/* اسکلت پنل دستیار */}
          <div className="flex h-[420px] w-full flex-col justify-between rounded-2xl border border-line bg-surface p-4 lg:h-full lg:w-[33%] lg:min-w-[360px] lg:max-w-[680px] lg:shrink-0">
            <div className="flex items-center justify-between border-b border-line pb-3">
              <div className="flex items-center gap-2">
                <Skeleton className="h-6 w-6 rounded-lg" />
                <Skeleton className="h-4 w-32" />
              </div>
              <Skeleton className="h-5 w-16 rounded-full" />
            </div>
            <div className="my-auto flex flex-col items-center gap-3 py-8">
              <Skeleton className="h-12 w-12 rounded-2xl" />
              <Skeleton className="h-4 w-48" />
              <Skeleton className="h-3 w-64" />
              <div className="mt-3 w-full space-y-2">
                <Skeleton className="h-10 w-full rounded-xl" />
                <Skeleton className="h-10 w-full rounded-xl" />
                <Skeleton className="h-10 w-full rounded-xl" />
              </div>
            </div>
            <Skeleton className="h-20 w-full rounded-[20px]" />
          </div>

          {/* اسکلت پنل داشبورد گزارش */}
          <div className="flex flex-1 flex-col gap-3 rounded-2xl border border-line bg-surface p-4">
            <div className="flex items-center justify-between border-b border-line pb-3">
              <div className="flex items-center gap-2">
                <Skeleton className="h-6 w-6 rounded-md" />
                <Skeleton className="h-4 w-36" />
                <Skeleton className="h-5 w-16 rounded-md" />
              </div>
              <div className="flex items-center gap-2">
                <Skeleton className="h-8 w-44 rounded-xl" />
                <Skeleton className="h-8 w-20 rounded-lg" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <Skeleton className="h-24 rounded-xl" />
              <Skeleton className="h-24 rounded-xl" />
              <Skeleton className="h-24 rounded-xl" />
              <Skeleton className="h-24 rounded-xl" />
            </div>
            <Skeleton className="flex-1 rounded-2xl" />
          </div>
        </div>
      ) : (
        <SplitViewport
          primaryReport={
            <PbirsIframe
              projectCode={projectCode}
              embedUrl={configuredEmbedUrl}
              reportPath={summary?.pbirs_report_path}
              summary={summary}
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
