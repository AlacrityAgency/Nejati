"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import {
  AlertTriangleIcon,
  ArrowRightIcon,
  CheckCircleIcon,
  LockIcon,
  RotateCcwIcon,
  ServerIcon,
} from "@/components/Icons";
import { IngestionErrorRow, IngestionErrorsTable } from "@/components/IngestionErrorsTable";
import { LogoutButton } from "@/components/LogoutButton";
import { ThemeToggle } from "@/components/ThemeToggle";

interface VersionItem {
  version_id: string;
  version_number: number;
  cutoff_date_jalali: string;
  publish_state: string;
  validation_errors_json: IngestionErrorRow[];
}

interface JobItem {
  job_id: string;
  pct: number;
  estimated_remaining_sec: number | null;
  current_stage: string;
}

export default function OperatorConsolePage({
  params,
}: {
  params: Promise<{ projectCode: string }>;
}) {
  const { projectCode } = use(params);
  const [versions, setVersions] = useState<VersionItem[]>([]);
  const [activeVersionId, setActiveVersionId] = useState<string | null>(null);
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [unreadableOcrPages, setUnreadableOcrPages] = useState<
    Array<{ file_name: string; pages: number[] }>
  >([]);
  const [msg, setMsg] = useState<string | null>(null);

  async function refresh() {
    try {
      const st = await apiFetch<{
        active_version_id: string | null;
        versions: VersionItem[];
        unreadable_pages?: Array<{ file_name: string; pages: number[] }>;
      }>(`/api/v1/projects/${projectCode}/ingestion/status`);
      setActiveVersionId(st.active_version_id);
      setVersions(st.versions || []);
      setUnreadableOcrPages(st.unreadable_pages || []);
    } catch {
      setVersions([]);
      setUnreadableOcrPages([]);
    }
    try {
      const jb = await apiFetch<{ jobs: JobItem[] }>(`/api/v1/projects/${projectCode}/jobs`);
      setJobs(jb.jobs || []);
    } catch {
      setJobs([]);
    }
  }

  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectCode]);

  const latest = versions[versions.length - 1];
  const hasErrors = Boolean(latest && latest.validation_errors_json.length > 0);
  const publishDisabled = !latest || hasErrors;

  async function handlePublish() {
    if (!latest) return;
    setMsg("در حال انتشار و هم‌ترازی گزارش...");
    try {
      await apiFetch(`/api/v1/projects/${projectCode}/versions/${latest.version_id}/publish`, {
        method: "POST",
      });
      setMsg("نسخه جدید منتشر شد.");
      await refresh();
    } catch {
      setMsg("انتشار با خطا مواجه شد؛ نسخه سالم قبلی حفظ شد.");
    }
  }

  async function handleRollback() {
    setMsg("در حال بازگشت به نسخه سالم...");
    try {
      await apiFetch(`/api/v1/projects/${projectCode}/versions/latest-healthy/rollback`, {
        method: "POST",
      });
      setMsg("بازگشت به آخرین نسخه سالم انجام شد.");
      await refresh();
    } catch {
      setMsg("نسخه سالم قبلی یافت نشد.");
    }
  }

  return (
    <div className="min-h-screen bg-canvas">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-subtle text-brand">
              <ServerIcon className="h-4 w-4" />
            </span>
            <h1 className="text-sm font-bold text-ink sm:text-base">کنسول اپراتور</h1>
            <span
              dir="ltr"
              className="rounded-md border border-line bg-subtle px-2 py-0.5 font-mono text-xs text-ink-secondary"
            >
              {projectCode}
            </span>
            <span className="hidden text-xs text-ink-secondary sm:inline">
              نسخه فعال: <span className="font-mono text-ink">{activeVersionId || "—"}</span>
            </span>
          </div>

          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link
              href={`/workspace/${projectCode}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-subtle px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-elevated"
            >
              <ArrowRightIcon className="h-3.5 w-3.5" />
              <span>فضای کاری</span>
            </Link>
            <LogoutButton />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 p-4 sm:p-6">
        {msg && (
          <div className="rounded-xl border border-info/30 bg-info-bg p-3 text-xs font-medium text-info">
            {msg}
          </div>
        )}

        {/* صف پردازش */}
        <section className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
          <h2 className="mb-3 text-sm font-bold text-ink">صف پردازش فایل‌ها</h2>
          {jobs.length === 0 ? (
            <p className="text-xs text-ink-secondary">در حال حاضر پردازش فعالی در صف نیست.</p>
          ) : (
            <div className="space-y-3">
              {jobs.map((j) => (
                <div key={j.job_id} className="rounded-xl border border-line bg-subtle p-3.5 text-xs">
                  <div className="flex items-center justify-between font-medium text-ink">
                    <span>{j.current_stage}</span>
                    <span className="tabular-nums text-brand">
                      {formatPersianNumber(j.pct)}٪
                      {j.estimated_remaining_sec !== null
                        ? ` · ${formatPersianNumber(j.estimated_remaining_sec)} ثانیه`
                        : ""}
                    </span>
                  </div>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-line">
                    <div
                      className="h-2 rounded-full bg-brand transition-all"
                      style={{ width: `${j.pct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* نسخه‌های پروژه */}
        <section className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
          <h2 className="mb-3 text-sm font-bold text-ink">نسخه‌های پروژه</h2>
          {versions.length === 0 ? (
            <p className="text-xs text-ink-secondary">هنوز نسخه‌ای ثبت نشده است.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-start text-xs">
                <thead className="border-b border-line bg-subtle font-bold text-ink-secondary">
                  <tr>
                    <th className="px-3 py-2 text-start">شماره نسخه</th>
                    <th className="px-3 py-2 text-start">شناسه</th>
                    <th className="px-3 py-2 text-start">تاریخ برش</th>
                    <th className="px-3 py-2 text-start">وضعیت</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {versions.map((v) => (
                    <tr key={v.version_id} className="hover:bg-subtle">
                      <td className="px-3 py-2 font-semibold tabular-nums">
                        {formatPersianNumber(v.version_number)}
                      </td>
                      <td className="px-3 py-2 font-mono text-[11px] text-ink-secondary" dir="ltr">
                        {v.version_id}
                      </td>
                      <td className="px-3 py-2 tabular-nums">{v.cutoff_date_jalali}</td>
                      <td className="px-3 py-2">
                        <span className="rounded-full bg-brand-subtle px-2 py-0.5 text-[11px] font-semibold text-brand">
                          {v.publish_state}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* خطاهای اعتبارسنجی */}
        <section className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
          <h2 className="mb-3 text-sm font-bold text-ink">خطاهای اعتبارسنجی</h2>
          <IngestionErrorsTable errors={latest?.validation_errors_json || []} />
        </section>

        {/* صفحات ناخوانا */}
        <section className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
          <div className="mb-2 flex items-center gap-2">
            <AlertTriangleIcon className="h-4 w-4 text-warn" />
            <h2 className="text-sm font-bold text-ink">صفحات ناخوانا</h2>
          </div>
          {unreadableOcrPages.length === 0 ? (
            <p className="text-xs text-ink-secondary">صفحه ناخوانایی گزارش نشده است.</p>
          ) : (
            <ul className="list-disc space-y-1 ps-5 text-xs text-warn">
              {unreadableOcrPages.map((u, idx) => (
                <li key={idx}>
                  {u.file_name}: صفحات {u.pages.map((p) => formatPersianNumber(p)).join("، ")}
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* دکمه‌های انتشار و بازگشت */}
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handlePublish}
            disabled={publishDisabled}
            className="inline-flex items-center gap-2 rounded-xl bg-ok px-5 py-2.5 text-xs font-semibold text-white transition-colors hover:opacity-90 disabled:cursor-not-allowed disabled:bg-subtle disabled:text-ink-muted disabled:border disabled:border-line"
          >
            {publishDisabled ? <LockIcon className="h-4 w-4" /> : <CheckCircleIcon className="h-4 w-4" />}
            <span>انتشار نسخه</span>
          </button>

          <button
            type="button"
            onClick={handleRollback}
            disabled={!activeVersionId}
            className="inline-flex items-center gap-2 rounded-xl border border-warn/40 bg-warn-bg px-5 py-2.5 text-xs font-semibold text-warn transition-colors hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RotateCcwIcon className="h-4 w-4" />
            <span>بازگشت نسخه</span>
          </button>
        </div>
      </main>
    </div>
  );
}
