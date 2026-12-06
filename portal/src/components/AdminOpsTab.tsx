"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";

interface HealthResponse {
  services: Record<string, string>;
  projects: Array<{ project_code: string; is_active: boolean; active_version_id: string | null }>;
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
    setBackupMsg(`بکاپ منطقی ثبت شد: ${res.target_dir}`);
  }

  return (
    <div className="space-y-4">
      <div className="rounded-xl border bg-white p-4">
        <h2 className="mb-3 text-base font-bold">وضعیت زنده سرویس‌ها (جایگزین اپلیکیشن دسکتاپ)</h2>
        {health ? (
          <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
            {Object.entries(health.services).map(([svc, st]) => (
              <div key={svc} className="rounded-lg border p-3 text-center">
                <div className="font-mono text-xs text-slate-500">{svc}</div>
                <div className="mt-1 text-sm font-bold text-emerald-700">{st}</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-500">در حال دریافت وضعیت...</p>
        )}
      </div>

      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          onClick={handleBackup}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700"
        >
          اجرای بکاپ منطقی به پوشه Backups
        </button>
        <a
          href="/api/v1/admin/ops/diagnostics-bundle"
          className="rounded-lg bg-slate-800 px-4 py-2 text-sm text-white hover:bg-slate-900"
        >
          دانلود بسته عیب‌یابی سانسورشده (ZIP)
        </a>
      </div>
      {backupMsg && <p className="text-sm text-emerald-700">{backupMsg}</p>}
    </div>
  );
}
