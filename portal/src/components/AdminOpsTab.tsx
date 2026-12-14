"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { DatabaseIcon, DownloadIcon, RefreshIcon, ServerIcon } from "./Icons";
import {
  Badge,
  type BadgeTone,
  Button,
  Card,
  EmptyState,
  Skeleton,
  StatusBanner,
} from "./ui/Primitives";

interface HealthResponse {
  services: Record<string, string>;
  disk?: { total_bytes: number; used_bytes: number; free_bytes: number };
  projects: Array<{
    project_code: string;
    is_active: boolean;
    active_version_id: string | null;
    docs_indexed?: number;
    quota_gb?: number;
    used_bytes?: number;
  }>;
}

type BannerState = {
  tone: "ok" | "warn" | "err" | "info";
  text: string;
};

function mapServiceStatus(st: string): { label: string; tone: BadgeTone; dot: boolean } {
  const upper = st.toUpperCase();
  if (upper === "OK" || upper === "HEALTHY" || upper === "UP") {
    return { label: "سالم", tone: "ok", dot: true };
  }
  if (upper === "DOWN" || upper === "ERROR") {
    return { label: "قطع", tone: "err", dot: true };
  }
  if (upper === "MOCK") {
    return { label: "شبیه‌سازی", tone: "warn", dot: false };
  }
  if (upper === "IN_MEMORY") {
    return { label: "حافظه موقت", tone: "info", dot: false };
  }
  return { label: st, tone: "neutral", dot: false };
}

function formatGb(bytes?: number): string {
  if (!bytes) return "0.00 GB";
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export function AdminOpsTab() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loadingHealth, setLoadingHealth] = useState(true);
  const [backingUp, setBackingUp] = useState(false);
  const [banner, setBanner] = useState<BannerState | null>(null);

  const loadHealth = useCallback(async () => {
    setLoadingHealth(true);
    try {
      const data = await apiFetch<HealthResponse>("/api/v1/admin/ops/health");
      setHealth(data);
    } catch {
      setHealth(null);
      setBanner({ tone: "err", text: "دریافت وضعیت سلامت سرویس‌ها ناموفق بود." });
    } finally {
      setLoadingHealth(false);
    }
  }, []);

  useEffect(() => {
    void loadHealth();
  }, [loadHealth]);

  async function handleBackup() {
    setBackingUp(true);
    setBanner(null);
    try {
      const res = await apiFetch<{ status?: string; backup_id: string; target_dir: string }>(
        "/api/v1/admin/ops/backup-trigger",
        { method: "POST" }
      );
      if (res.status === "BACKUP_FAILED") {
        setBanner({
          tone: "err",
          text: `پشتیبان‌گیری با خطا متوقف شد (شناسه: ${res.backup_id}). لاگ‌های سامانه را بررسی کنید.`,
        });
      } else {
        setBanner({
          tone: "ok",
          text: `پشتیبان‌گیری با شناسه ${res.backup_id} در مسیر ${res.target_dir} ثبت شد (${res.status || "OK"}).`,
        });
      }
    } catch {
      setBanner({ tone: "err", text: "خطا در اجرای فرآیند پشتیبان‌گیری." });
    } finally {
      setBackingUp(false);
    }
  }

  const diskPct =
    health?.disk && health.disk.total_bytes > 0
      ? Math.min(100, Math.round((health.disk.used_bytes / health.disk.total_bytes) * 1000) / 10)
      : 0;

  const diskBarColor =
    diskPct > 90 ? "bg-err" : diskPct > 75 ? "bg-warn" : "bg-teal";

  return (
    <div className="space-y-5">
      {banner && (
        <StatusBanner
          tone={banner.tone}
          message={banner.text}
          onDismiss={() => setBanner(null)}
        />
      )}

      {/* وضعیت سرویس‌ها */}
      <Card className="p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ServerIcon className="h-4 w-4 text-ink-secondary" />
            <h2 className="text-sm font-bold text-ink">وضعیت سرویس‌ها</h2>
          </div>
          <Button
            size="xs"
            variant="secondary"
            disabled={loadingHealth}
            onClick={() => void loadHealth()}
            icon={<RefreshIcon className={`h-3.5 w-3.5 ${loadingHealth ? "animate-spin" : ""}`} />}
          >
            به‌روزرسانی
          </Button>
        </div>

        {loadingHealth ? (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-5">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-20 rounded-xl" />
            ))}
          </div>
        ) : health ? (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-5">
            {Object.entries(health.services).map(([svc, st]) => {
              const mapped = mapServiceStatus(st);
              return (
                <div
                  key={svc}
                  className="flex flex-col items-center justify-center gap-2 rounded-xl border border-line bg-subtle/40 p-3.5 text-center"
                >
                  <div className="ltr-island font-mono text-xs font-medium text-ink-secondary">
                    {svc}
                  </div>
                  <Badge tone={mapped.tone} dot={mapped.dot}>
                    {mapped.label}
                  </Badge>
                </div>
              );
            })}
          </div>
        ) : (
          <EmptyState
            icon={<ServerIcon className="h-5 w-5 text-ink-muted" />}
            title="وضعیت سرویس‌ها در دسترس نیست"
            description="ارتباط با نقطه پایانی پایش سلامت سامانه برقرار نشد."
            className="py-8"
          />
        )}
      </Card>

      {/* دیسک و پروژه‌ها */}
      {health?.disk && (
        <Card className="space-y-5 p-5">
          <div>
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-ink">فضای دیسک و سهمیه پروژه‌ها</h3>
              <span className="metric-num tabular-nums text-xs font-semibold text-ink-secondary">
                {formatPersianNumber(diskPct)}٪ اشغال‌شده
              </span>
            </div>

            <div className="mb-4 h-2 w-full overflow-hidden rounded-full bg-subtle">
              <div
                className={`h-full rounded-full transition-all duration-500 ${diskBarColor}`}
                style={{ width: `${diskPct}%` }}
              />
            </div>

            <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
              <div className="rounded-xl border border-line bg-subtle/40 p-3.5">
                <div className="text-ink-muted">کل فضا</div>
                <div className="ltr-island metric-num mt-1 font-mono text-sm font-bold text-ink">
                  {formatGb(health.disk.total_bytes)}
                </div>
              </div>
              <div className="rounded-xl border border-line bg-subtle/40 p-3.5">
                <div className="text-ink-muted">مصرف‌شده</div>
                <div className="ltr-island metric-num mt-1 font-mono text-sm font-bold text-warn">
                  {formatGb(health.disk.used_bytes)}
                </div>
              </div>
              <div className="rounded-xl border border-line bg-subtle/40 p-3.5">
                <div className="text-ink-muted">آزاد</div>
                <div className="ltr-island metric-num mt-1 font-mono text-sm font-bold text-ok">
                  {formatGb(health.disk.free_bytes)}
                </div>
              </div>
            </div>
          </div>

          {health.projects.length > 0 && (
            <div className="overflow-x-auto rounded-xl border border-line">
              <table className="w-full text-start text-xs">
                <thead className="border-b border-line bg-subtle font-semibold text-ink-secondary">
                  <tr>
                    <th className="px-3.5 py-2.5 text-start">کد پروژه</th>
                    <th className="px-3.5 py-2.5 text-start">وضعیت</th>
                    <th className="px-3.5 py-2.5 text-start">نسخه فعال</th>
                    <th className="px-3.5 py-2.5 text-start">اسناد نمایه‌شده</th>
                    <th className="px-3.5 py-2.5 text-start">مصرف فعلی</th>
                    <th className="px-3.5 py-2.5 text-start">سهمیه (GB)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line-subtle">
                  {health.projects.map((p) => (
                    <tr key={p.project_code} className="transition-colors hover:bg-subtle/60">
                      <td className="px-3.5 py-2.5">
                        <span className="ltr-island inline-block font-mono font-medium text-ink">
                          {p.project_code}
                        </span>
                      </td>
                      <td className="px-3.5 py-2.5">
                        <Badge tone={p.is_active ? "ok" : "neutral"} dot>
                          {p.is_active ? "فعال" : "غیرفعال"}
                        </Badge>
                      </td>
                      <td className="px-3.5 py-2.5">
                        {p.active_version_id ? (
                          <span className="ltr-island font-mono text-[11px] text-ink-secondary">
                            {p.active_version_id}
                          </span>
                        ) : (
                          <span className="text-ink-muted">—</span>
                        )}
                      </td>
                      <td className="metric-num px-3.5 py-2.5 text-ink">
                        {p.docs_indexed !== undefined && p.docs_indexed !== null
                          ? formatPersianNumber(p.docs_indexed)
                          : "—"}
                      </td>
                      <td className="px-3.5 py-2.5">
                        <span className="ltr-island metric-num font-mono text-ink">
                          {formatGb(p.used_bytes)}
                        </span>
                      </td>
                      <td className="px-3.5 py-2.5">
                        <span className="ltr-island metric-num font-mono text-ink-secondary">
                          {p.quota_gb !== undefined && p.quota_gb !== null
                            ? formatPersianNumber(p.quota_gb)
                            : formatPersianNumber(5)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {/* عملیات بکاپ و عیب‌یابی */}
      <Card className="flex flex-wrap items-center justify-between gap-3 p-4">
        <div className="text-xs text-ink-secondary">
          ایجاد نسخه پشتیبان آنی یا دریافت بسته لاگ‌های پاک‌سازی‌شده (Redacted)
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="primary"
            size="md"
            loading={backingUp}
            onClick={() => void handleBackup()}
            icon={<DatabaseIcon className="h-4 w-4" />}
          >
            تهیه بکاپ
          </Button>

          <a
            href="/api/v1/admin/ops/diagnostics-bundle"
            className="inline-flex h-9 items-center gap-2 rounded-xl border border-line bg-surface px-4 text-sm font-medium text-ink shadow-sm transition-colors hover:border-line-strong hover:bg-subtle"
          >
            <DownloadIcon className="h-4 w-4 text-ink-secondary" />
            <span>بسته عیب‌یابی</span>
          </a>
        </div>
      </Card>
    </div>
  );
}
