"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { IngestionErrorRow, IngestionErrorsTable } from "@/components/IngestionErrorsTable";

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
  const [unreadableOcrPages] = useState<Array<{ file_name: string; pages: number[] }>>([]);
  const [msg, setMsg] = useState<string | null>(null);

  async function refresh() {
    try {
      const st = await apiFetch<{ active_version_id: string | null; versions: VersionItem[] }>(
        `/api/v1/projects/${projectCode}/ingestion/status`
      );
      setActiveVersionId(st.active_version_id);
      setVersions(st.versions || []);
    } catch {
      setVersions([]);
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

  async function handlePublish() {
    if (!latest) return;
    setMsg("در حال انتشار و رفرش PBIRS...");
    try {
      await apiFetch(`/api/v1/projects/${projectCode}/versions/${latest.version_id}/publish`, {
        method: "POST",
      });
      setMsg("نسخه جدید با موفقیت منتشر شد.");
      await refresh();
    } catch {
      setMsg("انتشار با خطا مواجه شد؛ نسخه سالم قبلی دست‌نخورده باقی ماند.");
    }
  }

  async function handleRollback() {
    setMsg("در حال بازگشت به آخرین نسخه سالم...");
    try {
      await apiFetch(`/api/v1/projects/${projectCode}/versions/latest-healthy/rollback`, {
        method: "POST",
      });
      setMsg("بازگشت به آخرین نسخه سالم (Rollback) انجام شد.");
      await refresh();
    } catch {
      setMsg("نسخه سالم قبلی برای بازگشت یافت نشد.");
    }
  }

  return (
    <main className="mx-auto max-w-6xl space-y-6 p-6">
      <div className="flex items-center justify-between border-b pb-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            کنسول اپراتور پروژه ({projectCode})
          </h1>
          <p className="text-sm text-slate-500">
            نسخه فعال جاری: <span className="font-mono">{activeVersionId || "—"}</span>
          </p>
        </div>
        <Link
          href={`/workspace/${projectCode}`}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-50"
        >
          بازگشت به فضای کاری
        </Link>
      </div>

      {msg && <div className="rounded-lg bg-blue-50 p-3 text-sm text-blue-900">{msg}</div>}

      {/* Background Jobs ETA */}
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="mb-3 text-base font-bold">صف پردازش پس‌زمینه (ETA زنده)</h2>
        {jobs.length === 0 ? (
          <p className="text-sm text-slate-500">در حال حاضر کار فعالی در صف نیست.</p>
        ) : (
          <div className="space-y-2">
            {jobs.map((j) => (
              <div key={j.job_id} className="rounded-lg border p-3 text-sm">
                <div className="flex justify-between font-medium">
                  <span>{j.current_stage}</span>
                  <span>
                    {j.pct}% {j.estimated_remaining_sec !== null ? `(حدود ${j.estimated_remaining_sec} ثانیه)` : ""}
                  </span>
                </div>
                <div className="mt-1.5 h-2 w-full rounded bg-slate-200">
                  <div className="h-2 rounded bg-blue-600" style={{ width: `${j.pct}%` }} />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Validation Errors */}
      <section className="space-y-2">
        <h2 className="text-base font-bold">خطاهای اعتبارسنجی نقطه‌ای فایل‌ها</h2>
        <IngestionErrorsTable errors={latest?.validation_errors_json || []} />
      </section>

      {/* OCR Unreadable Pages */}
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="mb-2 text-base font-bold">صفحات ناخوانای OCR</h2>
        {unreadableOcrPages.length === 0 ? (
          <p className="text-sm text-slate-500">صفحه ناخوانایی گزارش نشده است.</p>
        ) : (
          <ul className="list-disc pr-5 text-sm text-amber-800">
            {unreadableOcrPages.map((u, idx) => (
              <li key={idx}>
                {u.file_name}: صفحات {u.pages.join("، ")}
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Publish & Rollback Actions */}
      <div className="flex gap-4">
        <button
          type="button"
          onClick={handlePublish}
          disabled={!latest || hasErrors}
          className="rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          انتشار نسخه جدید
        </button>
        <button
          type="button"
          onClick={handleRollback}
          className="rounded-lg bg-amber-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-amber-700"
        >
          بازگشت به آخرین نسخه سالم (Rollback)
        </button>
      </div>
    </main>
  );
}
