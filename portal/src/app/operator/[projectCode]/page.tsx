"use client";

import { use, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import {
  ActivityIcon,
  AlertTriangleIcon,
  ArrowRightIcon,
  CheckCircleIcon,
  FileTextIcon,
  LockIcon,
  RefreshIcon,
  RotateCcwIcon,
  ServerIcon,
  ShieldIcon,
  SpinnerIcon,
} from "@/components/Icons";
import { IngestionErrorRow, IngestionErrorsTable } from "@/components/IngestionErrorsTable";
import { LogoutButton } from "@/components/LogoutButton";
import { ThemeToggle } from "@/components/ThemeToggle";
import {
  Badge,
  type BadgeTone,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  Input,
  Skeleton,
  StatusBanner,
} from "@/components/ui/Primitives";

interface VersionItem {
  version_id: string;
  version_number: number;
  cutoff_date_jalali: string;
  publish_state: string;
  validation_errors_json: IngestionErrorRow[];
  published_at?: string | null;
}

interface JobItem {
  job_id: string;
  pct: number;
  estimated_remaining_sec: number | null;
  current_stage: string;
  status?: string;
}

interface WatcherStatusResponse {
  enabled?: boolean;
  status?: string;
  state?: string;
  inbox_unc_path?: string | null;
  watch_path?: string | null;
  last_scan_at?: string | null;
  last_poll_at?: string | null;
  last_detected_file?: string | null;
  pending_files_count?: number | null;
  error_message?: string | null;
}

interface MeResponse {
  is_system_admin?: boolean;
  active_project_code?: string | null;
  projects?: Array<{
    project_code: string;
    role_code: string;
  }>;
}

type BannerState = {
  tone: "ok" | "warn" | "err" | "info";
  text: string;
};

function mapPublishStateBadge(state: string): { label: string; tone: BadgeTone } {
  switch (state) {
    case "PUBLISHED":
    case "SUCCEEDED":
      return { label: "منتشر شده", tone: "ok" };
    case "VALIDATED":
      return { label: "تایید اعتبار", tone: "teal" };
    case "PBIRS_REFRESHING":
    case "RUNNING":
      return { label: "در حال هم‌ترازی", tone: "info" };
    case "QUEUED":
      return { label: "در صف انتظار", tone: "info" };
    case "DRAFT":
    case "STAGING":
      return { label: "پیش‌نویس", tone: "neutral" };
    case "ROLLED_BACK":
      return { label: "بازگشت‌داده‌شده", tone: "warn" };
    case "FAILED":
      return { label: "ناموفق", tone: "err" };
    default:
      return { label: state, tone: "neutral" };
  }
}

function mapJobStatusBadge(job: JobItem): { label: string; tone: BadgeTone; pulse: boolean } {
  const st = job.status ?? (job.pct >= 100 ? "SUCCEEDED" : "RUNNING");
  switch (st) {
    case "SUCCEEDED":
      return { label: "تکمیل‌شده", tone: "ok", pulse: false };
    case "FAILED":
      return { label: "ناموفق", tone: "err", pulse: false };
    case "QUEUED":
      return { label: "در صف", tone: "neutral", pulse: true };
    case "RUNNING":
    default:
      return { label: "در حال اجرا", tone: "info", pulse: true };
  }
}

function mapWatcherBadge(watcher: WatcherStatusResponse | null): {
  label: string;
  tone: BadgeTone;
  pulse: boolean;
} {
  if (!watcher) return { label: "نامشخص", tone: "neutral", pulse: false };
  const raw = (watcher.status || watcher.state || "").toUpperCase();
  if (raw === "ERROR" || raw === "FAILED" || watcher.error_message) {
    return { label: "خطا در پایش پوشه", tone: "err", pulse: false };
  }
  if (raw === "ACTIVE" || raw === "RUNNING" || raw === "WATCHING" || watcher.enabled) {
    return { label: "پایش پوشه فعال", tone: "ok", pulse: true };
  }
  if (raw === "IDLE" || raw === "PAUSED" || raw === "DISABLED" || watcher.enabled === false) {
    return { label: "پایش غیرفعال", tone: "warn", pulse: false };
  }
  return { label: watcher.status || watcher.state || "آماده", tone: "info", pulse: false };
}

function formatDateTimeCell(val?: string | null): string {
  if (!val) return "—";
  try {
    const dt = new Date(val);
    if (Number.isNaN(dt.getTime())) return val;
    return new Intl.DateTimeFormat("fa-IR", {
      dateStyle: "short",
      timeStyle: "short",
    }).format(dt);
  } catch {
    return val;
  }
}

export default function OperatorConsolePage({
  params,
}: {
  params: Promise<{ projectCode: string }>;
}) {
  const { projectCode } = use(params);
  const [authChecked, setAuthChecked] = useState(false);
  const [authorized, setAuthorized] = useState(false);
  const [fallbackProject, setFallbackProject] = useState(projectCode);

  const [versions, setVersions] = useState<VersionItem[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<string | null>(null);
  const [activeVersionId, setActiveVersionId] = useState<string | null>(null);
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [watcherStatus, setWatcherStatus] = useState<WatcherStatusResponse | null>(null);
  const [unreadableOcrPages, setUnreadableOcrPages] = useState<
    Array<{ file_name: string; pages: number[] }>
  >([]);
  const [refreshing, setRefreshing] = useState(false);
  const [actionLoading, setActionLoading] = useState<"publish" | "rollback" | null>(null);
  const [confirmKind, setConfirmKind] = useState<"publish" | "rollback" | null>(null);
  const [banner, setBanner] = useState<BannerState | null>(null);

  const [uploadingFiles, setUploadingFiles] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [cutoffInput, setCutoffInput] = useState("");
  const uploadInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let active = true;
    async function initAuth() {
      try {
        const me = await apiFetch<MeResponse>("/api/v1/auth/me");
        if (!active) return;
        const projects = me.projects || [];
        if (projects.length > 0) {
          setFallbackProject(projects[0].project_code);
        }
        const hasProjectRole = projects.some(
          (p) =>
            p.project_code === projectCode &&
            (p.role_code === "OPERATOR" || p.role_code === "MANAGER")
        );
        const ok = Boolean(me.is_system_admin || hasProjectRole);
        if (ok && me.active_project_code !== projectCode) {
          await apiFetch("/api/v1/workspaces/switch", {
            method: "POST",
            body: JSON.stringify({ project_code: projectCode }),
          });
        }
        if (!active) return;
        setAuthorized(ok);
        setAuthChecked(true);
      } catch {
        if (!active) return;
        setAuthorized(false);
        setAuthChecked(true);
      }
    }
    void initAuth();
    return () => {
      active = false;
    };
  }, [projectCode]);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      const [statusRes, jobsRes, watcherRes] = await Promise.allSettled([
        apiFetch<{
          active_version_id: string | null;
          versions: VersionItem[];
          unreadable_pages?: Array<{ file_name: string; pages: number[] }>;
        }>(`/api/v1/projects/${projectCode}/ingestion/status`),
        apiFetch<{ jobs: JobItem[] }>(`/api/v1/projects/${projectCode}/jobs`),
        apiFetch<WatcherStatusResponse>(`/api/v1/projects/${projectCode}/ingestion/watcher-status`),
      ]);

      if (statusRes.status === "fulfilled") {
        setActiveVersionId(statusRes.value.active_version_id);
        setVersions(statusRes.value.versions || []);
        setUnreadableOcrPages(statusRes.value.unreadable_pages || []);
      } else {
        setVersions([]);
        setUnreadableOcrPages([]);
      }

      if (jobsRes.status === "fulfilled") {
        setJobs(jobsRes.value.jobs || []);
      } else {
        setJobs([]);
      }

      if (watcherRes.status === "fulfilled") {
        setWatcherStatus(watcherRes.value);
      } else {
        setWatcherStatus(null);
      }
    } finally {
      setRefreshing(false);
    }
  }, [projectCode]);

  useEffect(() => {
    if (!authChecked || !authorized) return;
    void refresh();
  }, [authChecked, authorized, refresh]);

  const hasActiveJobs = jobs.some(
    (j) => j.status === "QUEUED" || j.status === "RUNNING"
  );

  useEffect(() => {
    if (!authChecked || !authorized || !hasActiveJobs) return;
    const timer = window.setInterval(() => {
      void refresh();
    }, 5000);
    return () => window.clearInterval(timer);
  }, [authChecked, authorized, hasActiveJobs, refresh]);

  const latest = versions[versions.length - 1];
  const inspectedVersion =
    versions.find((v) => v.version_id === selectedVersionId) || latest || null;

  const hasErrors = Boolean(latest && latest.validation_errors_json.length > 0);
  const publishDisabled =
    !latest ||
    latest.publish_state !== "VALIDATED" ||
    hasErrors ||
    actionLoading !== null;

  async function handleUploadFiles(fileList: FileList | File[]) {
    const files = Array.from(fileList);
    if (files.length === 0 || uploadingFiles) return;
    setUploadingFiles(true);
    setBanner({
      tone: "info",
      text: `در حال بارگذاری ${formatPersianNumber(files.length)} فایل ورودی...`,
    });

    let successCount = 0;
    let lastError: string | null = null;
    try {
      for (const file of files) {
        const form = new FormData();
        form.append("file", file);
        if (cutoffInput.trim()) {
          form.append("cutoff_date_jalali", cutoffInput.trim());
        }
        const res = await fetch(`/api/v1/projects/${projectCode}/ingestion/upload`, {
          method: "POST",
          body: form,
          credentials: "include",
        });
        if (!res.ok) {
          let detail = `خطا در بارگذاری فایل ${file.name}`;
          try {
            const payload = (await res.json()) as { detail?: string };
            if (payload.detail) detail = `${file.name}: ${payload.detail}`;
          } catch {
            // keep default detail
          }
          lastError = detail;
        } else {
          successCount += 1;
        }
      }

      if (successCount > 0 && !lastError) {
        setBanner({
          tone: "ok",
          text: `${formatPersianNumber(successCount)} فایل با موفقیت بارگذاری و در صف پردازش ثبت شد.`,
        });
      } else if (successCount > 0 && lastError) {
        setBanner({
          tone: "warn",
          text: `${formatPersianNumber(successCount)} فایل بارگذاری شد؛ اما خطا رخ داد: ${lastError}`,
        });
      } else {
        setBanner({
          tone: "err",
          text: lastError || "بارگذاری فایل‌ها با خطا مواجه شد.",
        });
      }
      await refresh();
    } catch {
      setBanner({
        tone: "err",
        text: "ارتباط با سرویس بارگذاری فایل برقرار نشد.",
      });
    } finally {
      setUploadingFiles(false);
      if (uploadInputRef.current) uploadInputRef.current.value = "";
    }
  }

  async function executePublish() {
    if (!latest) return;
    setActionLoading("publish");
    setBanner({ tone: "info", text: "در حال انتشار و هم‌ترازی گزارش..." });
    try {
      await apiFetch(`/api/v1/projects/${projectCode}/versions/${latest.version_id}/publish`, {
        method: "POST",
      });
      setBanner({ tone: "ok", text: "نسخه جدید با موفقیت منتشر و فعال شد." });
      await refresh();
    } catch {
      setBanner({
        tone: "err",
        text: "انتشار با خطا مواجه شد؛ نسخه سالم قبلی بدون تغییر حفظ شد.",
      });
    } finally {
      setActionLoading(null);
      setConfirmKind(null);
    }
  }

  async function executeRollback() {
    setActionLoading("rollback");
    setBanner({ tone: "info", text: "در حال بازگشت به آخرین نسخه سالم..." });
    try {
      await apiFetch(`/api/v1/projects/${projectCode}/versions/latest-healthy/rollback`, {
        method: "POST",
      });
      setBanner({ tone: "ok", text: "بازگشت به آخرین نسخه سالم با موفقیت انجام شد." });
      await refresh();
    } catch {
      setBanner({ tone: "err", text: "نسخه سالم قبلی یافت نشد یا بازگشت ناموفق بود." });
    } finally {
      setActionLoading(null);
      setConfirmKind(null);
    }
  }

  const watcherBadge = mapWatcherBadge(watcherStatus);
  const watcherPath = watcherStatus?.inbox_unc_path || watcherStatus?.watch_path;
  const watcherLastScan = watcherStatus?.last_scan_at || watcherStatus?.last_poll_at;

  return (
    <div className="min-h-screen bg-canvas">
      <header className="sticky top-0 z-30 border-b border-line bg-chrome/90 backdrop-blur-md">
        <div className="mx-auto flex h-[52px] max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-2.5">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-line bg-surface text-ink shadow-sm">
              <ServerIcon className="h-3.5 w-3.5" />
            </span>
            <h1 className="truncate text-sm font-bold text-ink">کنسول اپراتور</h1>
            <Badge tone="neutral" className="ltr-island font-mono">
              {projectCode}
            </Badge>
            {activeVersionId && (
              <span className="hidden items-center gap-1.5 text-xs text-ink-muted md:inline-flex">
                <span>نسخه فعال:</span>
                <code className="ltr-island rounded border border-line bg-surface px-1.5 py-0.5 font-mono text-[11px] text-ink">
                  {activeVersionId}
                </code>
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {authorized && (
              <Button
                variant="secondary"
                size="sm"
                onClick={() => void refresh()}
                disabled={refreshing}
                aria-label="به‌روزرسانی وضعیت"
                icon={<RefreshIcon className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />}
              >
                <span className="hidden sm:inline">به‌روزرسانی</span>
              </Button>
            )}
            <ThemeToggle />
            <Link
              href={`/workspace/${projectCode}`}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 text-xs font-medium text-ink shadow-sm transition-colors hover:border-line-strong hover:bg-subtle"
            >
              <ArrowRightIcon className="h-3.5 w-3.5 rtl:rotate-180" />
              <span className="hidden sm:inline">فضای کاری</span>
            </Link>
            <LogoutButton />
          </div>
        </div>
      </header>

      {!authChecked ? (
        <main className="mx-auto max-w-6xl space-y-4 p-4 sm:p-6">
          <Skeleton className="h-28 w-full rounded-2xl" />
          <Skeleton className="h-52 w-full rounded-2xl" />
          <Skeleton className="h-44 w-full rounded-2xl" />
        </main>
      ) : !authorized ? (
        <main className="mx-auto mt-14 max-w-md px-4">
          <Card className="border-err/30 p-6 text-center">
            <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-err-bg text-err">
              <ShieldIcon className="h-5 w-5" />
            </div>
            <h2 className="text-base font-bold text-err">عدم دسترسی (۴۰۳)</h2>
            <p className="mt-2 text-xs leading-6 text-ink-secondary">
              دسترسی به کنسول اپراتور پروژه{" "}
              <span className="ltr-island font-mono text-ink">{projectCode}</span> تنها برای
              اپراتورها، مدیران پروژه یا مدیر سامانه مجاز است.
            </p>
            <div className="mt-5 flex justify-center">
              <Link
                href={`/workspace/${fallbackProject}`}
                className="inline-flex h-9 items-center gap-1.5 rounded-xl bg-brand px-4 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
              >
                <ArrowRightIcon className="h-3.5 w-3.5 rtl:rotate-180" />
                <span>بازگشت به فضای کاری</span>
              </Link>
            </div>
          </Card>
        </main>
      ) : (
        <main className="mx-auto max-w-6xl space-y-5 p-4 sm:p-6">
          {/* هشدار پایدار در صورت شکست انتشار آخرین نسخه */}
          {latest?.publish_state === "FAILED" && (
            <StatusBanner
              tone="err"
              message={`انتشار نسخه شماره ${formatPersianNumber(latest.version_number)} (${latest.version_id}) ناموفق بوده است. خطاهای زیر را بررسی کرده یا در صورت نیاز به آخرین نسخه سالم بازگردید.`}
            />
          )}

          {banner && (
            <StatusBanner
              tone={banner.tone}
              message={banner.text}
              onDismiss={() => setBanner(null)}
            />
          )}

          {/* نوار وضعیت پایشگر پوشه ورودی (Folder Watcher) */}
          <Card className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5">
            <div className="flex flex-wrap items-center gap-2.5 text-xs">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg border border-line bg-subtle text-teal">
                <ActivityIcon className="h-3.5 w-3.5" />
              </span>
              <span className="font-bold text-ink">وضعیت پایشگر خودکار پوشه (Inbox)</span>
              <Badge tone={watcherBadge.tone} dot pulse={watcherBadge.pulse}>
                {watcherBadge.label}
              </Badge>
              {watcherPath && (
                <code className="ltr-island rounded-md border border-line bg-subtle px-2 py-0.5 font-mono text-[11px] text-ink-secondary">
                  {watcherPath}
                </code>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-3 text-[11px] text-ink-muted">
              {watcherStatus?.last_detected_file && (
                <span>
                  آخرین فایل:{" "}
                  <code className="ltr-island font-mono text-ink">
                    {watcherStatus.last_detected_file}
                  </code>
                </span>
              )}
              {watcherStatus?.pending_files_count !== undefined &&
                watcherStatus?.pending_files_count !== null && (
                  <span className="metric-num">
                    در انتظار: {formatPersianNumber(watcherStatus.pending_files_count)} فایل
                  </span>
                )}
              <span className="metric-num">
                آخرین بررسی: {formatDateTimeCell(watcherLastScan)}
              </span>
            </div>
          </Card>

          {/* ناحیه بارگذاری مستقیم فایل‌ها (Drag & Drop Upload) */}
          <Card className="p-5">
            <div className="mb-3.5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-sm font-bold text-ink">بارگذاری مستقیم فایل‌های ورودی پروژه</h2>
                <p className="mt-0.5 text-xs text-ink-muted">
                  بارگذاری فایل‌های زمان‌بندی، مالی، تدارکات و اسناد پروژه جهت اعتبارسنجی و ایجاد نسخه جدید
                </p>
              </div>
              <div className="w-60">
                <Input
                  type="text"
                  value={cutoffInput}
                  onChange={(e) => setCutoffInput(e.target.value)}
                  placeholder="تاریخ برش (مثلاً 1405-09-15)"
                  aria-label="تاریخ برش شمسی (اختیاری)"
                  className="metric-num h-8 text-xs"
                />
              </div>
            </div>

            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                if (e.dataTransfer.files?.length) {
                  void handleUploadFiles(e.dataTransfer.files);
                }
              }}
              className={`flex flex-col items-center justify-center gap-2.5 rounded-2xl border-2 border-dashed p-6 text-center transition-colors ${
                dragOver
                  ? "border-ai bg-ai-subtle/40"
                  : "border-line-strong bg-subtle/35 hover:border-ai/50"
              }`}
            >
              <input
                ref={uploadInputRef}
                type="file"
                multiple
                accept=".xlsx,.xls,.mpp,.pdf,.docx,.csv,.zip,.pbix"
                onChange={(e) => {
                  if (e.target.files?.length) {
                    void handleUploadFiles(e.target.files);
                  }
                }}
                className="hidden"
              />
              <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-line bg-surface text-ai shadow-sm">
                {uploadingFiles ? (
                  <SpinnerIcon className="h-5 w-5" />
                ) : (
                  <FileTextIcon className="h-5 w-5" />
                )}
              </span>
              <div className="space-y-1">
                <p className="text-xs font-semibold text-ink">
                  فایل‌های اکسل، زمان‌بندی یا اسناد PDF را اینجا رها کنید
                </p>
                <p className="text-[11px] text-ink-muted">
                  یا برای انتخاب فایل از رایانه کلیک کنید (پشتیبانی از XLSX، XLS، MPP، PDF، PBIX، DOCX)
                </p>
              </div>
              <Button
                variant="secondary"
                size="sm"
                loading={uploadingFiles}
                disabled={uploadingFiles}
                onClick={() => uploadInputRef.current?.click()}
              >
                انتخاب و بارگذاری فایل‌ها
              </Button>
            </div>
          </Card>

          {/* صف پردازش */}
          <Card className="p-5">
            <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-bold text-ink">صف پردازش فایل‌ها</h2>
                <Badge tone="neutral" className="metric-num">
                  {formatPersianNumber(jobs.length)} کار
                </Badge>
              </div>
              {hasActiveJobs && (
                <Badge tone="info" dot pulse>
                  پایش زنده (هر ۵ ثانیه)
                </Badge>
              )}
            </div>

            {jobs.length === 0 ? (
              <p className="text-xs text-ink-secondary">
                در حال حاضر پردازش فعالی در صف پروژه ثبت نشده است.
              </p>
            ) : (
              <div className="space-y-3">
                {jobs.map((j) => {
                  const st = mapJobStatusBadge(j);
                  return (
                    <div
                      key={j.job_id}
                      className="rounded-xl border border-line bg-subtle/50 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2 font-medium text-ink">
                        <div className="flex items-center gap-2">
                          <span>{j.current_stage}</span>
                          <Badge tone={st.tone} dot pulse={st.pulse}>
                            {st.label}
                          </Badge>
                        </div>
                        <span className="metric-num font-semibold text-ink">
                          {formatPersianNumber(j.pct)}٪
                          {j.estimated_remaining_sec !== null
                            ? ` · ${formatPersianNumber(j.estimated_remaining_sec)} ثانیه`
                            : ""}
                        </span>
                      </div>
                      <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-line">
                        <div
                          className="h-full rounded-full bg-ai transition-all duration-300"
                          style={{ width: `${Math.max(0, Math.min(100, j.pct))}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </Card>

          {/* نسخه‌های پروژه (با قابلیت انتخاب ردیف جهت بررسی خطاها) */}
          <Card className="p-5">
            <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-bold text-ink">نسخه‌های پروژه</h2>
                <p className="mt-0.5 text-[11px] text-ink-muted">
                  برای مشاهده جزئیات خطاهای اعتبارسنجی هر نسخه، روی ردیف آن کلیک کنید.
                </p>
              </div>
              <Badge tone="neutral" className="metric-num">
                {formatPersianNumber(versions.length)} نسخه
              </Badge>
            </div>

            {versions.length === 0 ? (
              <EmptyState
                title="هنوز نسخه‌ای ثبت نشده است"
                description="پس از بارگذاری و پردازش داده‌های پروژه، فهرست نسخه‌ها در این بخش نمایش داده می‌شود."
                className="py-8"
              />
            ) : (
              <div className="overflow-x-auto rounded-xl border border-line">
                <table className="w-full text-start text-xs">
                  <thead className="border-b border-line bg-subtle font-semibold text-ink-secondary">
                    <tr>
                      <th className="px-3.5 py-2.5 text-start">شماره نسخه</th>
                      <th className="px-3.5 py-2.5 text-start">شناسه</th>
                      <th className="px-3.5 py-2.5 text-start">تاریخ برش</th>
                      <th className="px-3.5 py-2.5 text-start">زمان انتشار</th>
                      <th className="px-3.5 py-2.5 text-start">خطاها</th>
                      <th className="px-3.5 py-2.5 text-start">وضعیت</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line-subtle">
                    {versions.map((v) => {
                      const isActive = v.version_id === activeVersionId;
                      const isSelected = inspectedVersion?.version_id === v.version_id;
                      const stateMeta = mapPublishStateBadge(v.publish_state);
                      const errCount = v.validation_errors_json?.length || 0;
                      return (
                        <tr
                          key={v.version_id}
                          onClick={() => setSelectedVersionId(v.version_id)}
                          className={`cursor-pointer transition-colors ${
                            isSelected
                              ? "bg-ai-subtle/45"
                              : isActive
                              ? "bg-ok-bg/40 hover:bg-ok-bg/60"
                              : "hover:bg-subtle/60"
                          }`}
                        >
                          <td className="metric-num px-3.5 py-2.5 font-semibold text-ink">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span>{formatPersianNumber(v.version_number)}</span>
                              {isActive && (
                                <Badge tone="ok" dot>
                                  فعال
                                </Badge>
                              )}
                              {isSelected && (
                                <Badge tone="ai">در حال مشاهده</Badge>
                              )}
                            </div>
                          </td>
                          <td className="px-3.5 py-2.5">
                            <span className="ltr-island font-mono text-[11px] text-ink-secondary">
                              {v.version_id}
                            </span>
                          </td>
                          <td className="metric-num px-3.5 py-2.5 text-ink">
                            {v.cutoff_date_jalali}
                          </td>
                          <td className="metric-num px-3.5 py-2.5 text-ink-secondary">
                            {formatDateTimeCell(v.published_at)}
                          </td>
                          <td className="metric-num px-3.5 py-2.5">
                            {errCount > 0 ? (
                              <Badge tone="err">{formatPersianNumber(errCount)} خطا</Badge>
                            ) : (
                              <span className="text-ok">بدون خطا</span>
                            )}
                          </td>
                          <td className="px-3.5 py-2.5">
                            <Badge tone={stateMeta.tone}>{stateMeta.label}</Badge>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          {/* خطاهای اعتبارسنجی و صفحات ناخوانا */}
          <Card className="space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold text-ink">خطاهای اعتبارسنجی</h2>
              {inspectedVersion && (
                <span className="text-xs text-ink-muted">
                  مربوط به نسخه{" "}
                  <span className="metric-num font-semibold text-ink">
                    {formatPersianNumber(inspectedVersion.version_number)}
                  </span>{" "}
                  (
                  <span className="ltr-island font-mono text-[11px]">
                    {inspectedVersion.version_id}
                  </span>
                  )
                </span>
              )}
            </div>

            {unreadableOcrPages.length > 0 && (
              <div className="space-y-2 rounded-xl border border-warn/30 bg-warn-bg p-3.5 text-xs text-warn">
                <div className="flex items-center gap-2 font-bold">
                  <AlertTriangleIcon className="h-4 w-4 shrink-0" />
                  <span>هشدار صفحات ناخوانا در استخراج OCR</span>
                </div>
                <ul className="list-disc space-y-1 ps-5 text-ink">
                  {unreadableOcrPages.map((u, idx) => (
                    <li key={`${u.file_name}-${idx}`}>
                      <span className="ltr-island font-mono text-[11px] font-medium">
                        {u.file_name}
                      </span>
                      <span>: صفحات </span>
                      <span className="metric-num font-medium">
                        {u.pages.map((p) => formatPersianNumber(p)).join("، ")}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <IngestionErrorsTable errors={inspectedVersion?.validation_errors_json || []} />
          </Card>

          {/* نوار عملیات انتشار و بازگشت */}
          <Card className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div className="text-xs text-ink-secondary">
              {!latest
                ? "نسخه‌ای برای انتشار وجود ندارد."
                : hasErrors
                ? "تا زمان رفع خطاهای اعتبارسنجی نسخه آخر، امکان انتشار غیرفعال است."
                : latest.publish_state === "PUBLISHED"
                ? `نسخه ${formatPersianNumber(latest.version_number)} هم‌اکنون منتشر و فعال است.`
                : latest.publish_state === "VALIDATED"
                ? `آماده انتشار نسخه ${formatPersianNumber(latest.version_number)} (${latest.cutoff_date_jalali})`
                : `امکان انتشار تنها در وضعیت «تایید اعتبار» وجود دارد (وضعیت فعلی: ${mapPublishStateBadge(latest.publish_state).label}).`}
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <Button
                variant="success"
                size="md"
                loading={actionLoading === "publish"}
                disabled={publishDisabled}
                onClick={() => setConfirmKind("publish")}
                icon={
                  publishDisabled ? (
                    <LockIcon className="h-4 w-4" />
                  ) : (
                    <CheckCircleIcon className="h-4 w-4" />
                  )
                }
              >
                انتشار نسخه
              </Button>

              <Button
                variant="secondary"
                size="md"
                loading={actionLoading === "rollback"}
                disabled={!activeVersionId || actionLoading !== null}
                onClick={() => setConfirmKind("rollback")}
                icon={<RotateCcwIcon className="h-4 w-4 text-warn" />}
              >
                بازگشت نسخه
              </Button>
            </div>
          </Card>
        </main>
      )}

      <ConfirmDialog
        open={confirmKind === "publish"}
        title="تایید انتشار نسخه جدید"
        description={
          latest
            ? `آیا از انتشار نسخه شماره ${formatPersianNumber(latest.version_number)} برای پروژه ${projectCode} و جایگزینی آن به‌عنوان نسخه فعال اطمینان دارید؟`
            : ""
        }
        confirmLabel="انتشار نسخه"
        tone="success"
        loading={actionLoading === "publish"}
        onConfirm={() => void executePublish()}
        onCancel={() => {
          if (actionLoading === null) setConfirmKind(null);
        }}
      />

      <ConfirmDialog
        open={confirmKind === "rollback"}
        title="تایید بازگشت به نسخه سالم قبلی"
        description={`نسخه فعال فعلی پروژه ${projectCode} به حالت بازگشت‌داده‌شده تغییر یافته و آخرین نسخه سالم قبلی دوباره فعال می‌شود. ادامه می‌دهید؟`}
        confirmLabel="بازگشت نسخه"
        tone="danger"
        loading={actionLoading === "rollback"}
        onConfirm={() => void executeRollback()}
        onCancel={() => {
          if (actionLoading === null) setConfirmKind(null);
        }}
      />
    </div>
  );
}
