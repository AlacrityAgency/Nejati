"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { DatabaseIcon, DownloadIcon, ServerIcon } from "./Icons";

interface HealthResponse {
  services: Record<string, string>;
  disk?: { total_bytes: number; used_bytes: number; free_bytes: number };
  projects: Array<{
    project_code: string;
    is_active: boolean;
    active_version_id: string | null;
    quota_gb?: number;
    used_bytes?: number;
  }>;
}

function statusClass(st: string): string {
  if (st === "DOWN") return "text-err";
  if (st === "MOCK" || st === "IN_MEMORY") return "text-warn";
  return "text-ok";
}

function formatGb(bytes?: number): string {
  if (!bytes) return "0.00 GB";
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export function AdminOpsTab() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backupMsg, setBackupMsg] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<HealthResponse>("/api/v1/admin/ops/health")
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  async function handleBackup() {
    const res = await apiFetch<{ backup_id: string; target_dir: string }>(
      "/api/v1/admin/ops/backup-trigger",
      { method: "POST" }
    );
    setBackupMsg(`بکاپ ثبت شد: ${res.target_dir}`);
  }

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <ServerIcon className="h-4 w-4 text-brand" />
          <h2 className="text-sm font-bold text-ink">وضعیت سرویس‌ها</h2>
        </div>

        {health ? (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-5">
            {Object.entries(health.services).map(([svc, st]) => (
              <div key={svc} className="rounded-xl border border-line bg-subtle p-3.5 text-center">
                <div className="font-mono text-xs text-ink-secondary" dir="ltr">
                  {svc}
                </div>
                <div className={`mt-1.5 text-sm font-bold ${statusClass(st)}`}>{st}</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-ink-secondary">در حال دریافت وضعیت سرویس‌ها...</p>
        )}
      </div>

      {health?.disk && (
        <div className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
          <h3 className="mb-3 text-sm font-bold text-ink">فضای دیسک و سهمیه پروژه‌ها</h3>
          <div className="mb-4 grid grid-cols-3 gap-3 text-xs">
            <div className="rounded-xl border border-line bg-subtle p-3">
              <div className="text-ink-secondary">کل فضا</div>
              <div className="mt-1 font-mono font-bold text-ink" dir="ltr">{formatGb(health.disk.total_bytes)}</div>
            </div>
            <div className="rounded-xl border border-line bg-subtle p-3">
              <div className="text-ink-secondary">مصرف‌شده</div>
              <div className="mt-1 font-mono font-bold text-warn" dir="ltr">{formatGb(health.disk.used_bytes)}</div>
            </div>
            <div className="rounded-xl border border-line bg-subtle p-3">
              <div className="text-ink-secondary">آزاد</div>
              <div className="mt-1 font-mono font-bold text-ok" dir="ltr">{formatGb(health.disk.free_bytes)}</div>
            </div>
          </div>

          {health.projects.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-start text-xs">
                <thead className="border-b border-line bg-subtle font-bold text-ink-secondary">
                  <tr>
                    <th className="px-3 py-2 text-start">کد پروژه</th>
                    <th className="px-3 py-2 text-start">وضعیت</th>
                    <th className="px-3 py-2 text-start">مصرف فعلی</th>
                    <th className="px-3 py-2 text-start">سهمیه (GB)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {health.projects.map((p) => (
                    <tr key={p.project_code}>
                      <td className="px-3 py-2 font-mono text-brand" dir="ltr">{p.project_code}</td>
                      <td className="px-3 py-2">{p.is_active ? "فعال" : "غیرفعال"}</td>
                      <td className="px-3 py-2 font-mono" dir="ltr">{formatGb(p.used_bytes)}</td>
                      <td className="px-3 py-2 font-mono" dir="ltr">{p.quota_gb ?? 5.0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          onClick={handleBackup}
          className="inline-flex items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
        >
          <DatabaseIcon className="h-4 w-4" />
          <span>تهیه بکاپ</span>
        </button>

        <a
          href="/api/v1/admin/ops/diagnostics-bundle"
          className="inline-flex items-center gap-2 rounded-xl border border-line-strong bg-surface px-4 py-2.5 text-xs font-semibold text-ink transition-colors hover:bg-elevated"
        >
          <DownloadIcon className="h-4 w-4 text-ink-secondary" />
          <span>بسته عیب‌یابی</span>
        </a>
      </div>

      {backupMsg && (
        <div className="rounded-xl border border-ok/30 bg-ok-bg p-3 text-xs font-medium text-ok">
          {backupMsg}
        </div>
      )}
    </div>
  );
}
