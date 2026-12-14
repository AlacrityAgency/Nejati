"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { DownloadIcon, RefreshIcon, SearchIcon, WalletIcon } from "./Icons";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  Select,
  StatusBanner,
} from "./ui/Primitives";

interface AdminProjectItem {
  project_id: string;
  project_code: string;
  project_title_fa: string;
}

interface FinOpsItem {
  project_id: string;
  project_code?: string;
  period_key: string;
  cap_micros: number;
  spent_micros_settled: number;
  spent_micros?: number;
  remaining_cap_micros?: number;
  held_unknown_micros: number;
  held_unknown_count: number;
  settled_provider_input_tokens: number;
  settled_provider_output_tokens?: number;
  estimated_baseline_in_local: number;
  estimated_baseline_micros?: number;
  baseline_equiv_micros?: number;
  cost_basis_label?: string | null;
  rate_in_micros_per_1k?: number | null;
  rate_out_micros_per_1k?: number | null;
  input_reduction_pct: number;
  cost_reduction_pct: number;
  calls_chat?: number;
  calls_paid_indexing?: number;
  calls_retry_escalation?: number;
  calls_zero_token_artifact_open: number;
  hard_stop_reached: boolean;
}

type BannerState = {
  tone: "ok" | "warn" | "err" | "info";
  text: string;
};

export function AdminFinOpsTab() {
  const [items, setItems] = useState<FinOpsItem[]>([]);
  const [projects, setProjects] = useState<AdminProjectItem[]>([]);
  const [loading, setLoading] = useState(false);

  // فیلترهای گزارش و خروجی
  const [filterProjectId, setFilterProjectId] = useState("");
  const [filterPeriodKey, setFilterPeriodKey] = useState("");
  const [filterFromDate, setFilterFromDate] = useState("");
  const [filterToDate, setFilterToDate] = useState("");

  // فرم تنظیم سقف بودجه
  const [projectId, setProjectId] = useState("");
  const [periodKey, setPeriodKey] = useState("1405-09");
  const [capMicros, setCapMicros] = useState("1000000");
  const [savingBudget, setSavingBudget] = useState(false);
  const [banner, setBanner] = useState<BannerState | null>(null);

  const filterQueryString = useMemo(() => {
    const params = new URLSearchParams();
    if (filterProjectId) params.set("project_id", filterProjectId);
    if (filterPeriodKey.trim()) params.set("period_key", filterPeriodKey.trim());
    if (filterFromDate) params.set("from_date", filterFromDate);
    if (filterToDate) params.set("to_date", filterToDate);
    return params.toString();
  }, [filterProjectId, filterPeriodKey, filterFromDate, filterToDate]);

  const loadProjects = useCallback(async () => {
    try {
      const res = await apiFetch<{ items?: AdminProjectItem[] } | AdminProjectItem[]>(
        "/api/v1/admin/projects"
      );
      const list = Array.isArray(res) ? res : res.items || [];
      setProjects(list);
      if (list.length > 0) {
        setProjectId((prev) => prev || list[0].project_id);
      }
    } catch {
      setProjects([]);
    }
  }, []);

  const loadSummary = useCallback(async () => {
    setLoading(true);
    try {
      const suffix = filterQueryString ? `?${filterQueryString}` : "";
      const res = await apiFetch<{ items: FinOpsItem[] }>(
        `/api/v1/admin/finops/summary${suffix}`
      );
      setItems(res.items || []);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, [filterQueryString]);

  useEffect(() => {
    void loadProjects();
  }, [loadProjects]);

  useEffect(() => {
    void loadSummary();
  }, [loadSummary]);

  async function handleUpdateBudget(e: React.FormEvent) {
    e.preventDefault();
    if (!projectId) return;
    setSavingBudget(true);
    setBanner(null);
    try {
      await apiFetch("/api/v1/admin/finops/budget", {
        method: "PUT",
        body: JSON.stringify({
          project_id: projectId,
          period_key: periodKey.trim(),
          cap_micros: Number(capMicros) || 0,
        }),
      });
      setBanner({ tone: "ok", text: "سقف بودجه پروژه با موفقیت ذخیره شد." });
      await loadSummary();
    } catch {
      setBanner({ tone: "err", text: "خطا در ذخیره سقف بودجه پروژه." });
    } finally {
      setSavingBudget(false);
    }
  }

  function handleResetFilters() {
    setFilterProjectId("");
    setFilterPeriodKey("");
    setFilterFromDate("");
    setFilterToDate("");
  }

  const totalSpent = items.reduce(
    (sum, it) => sum + (it.spent_micros_settled ?? it.spent_micros ?? 0),
    0
  );
  const totalCap = items.reduce((sum, it) => sum + (it.cap_micros ?? 0), 0);
  const totalRemaining = items.reduce(
    (sum, it) =>
      sum +
      (it.remaining_cap_micros ??
        Math.max(0, (it.cap_micros ?? 0) - (it.spent_micros_settled ?? it.spent_micros ?? 0))),
    0
  );
  const totalInTokens = items.reduce(
    (sum, it) => sum + (it.settled_provider_input_tokens ?? 0),
    0
  );
  const totalOutTokens = items.reduce(
    (sum, it) => sum + (it.settled_provider_output_tokens ?? 0),
    0
  );
  const avgReduction =
    items.length > 0
      ? Math.round(
          (items.reduce((sum, it) => sum + (it.input_reduction_pct ?? 0), 0) / items.length) * 100
        ) / 100
      : 0;

  const xlsxHref = `/api/v1/admin/finops/export?format=xlsx${
    filterQueryString ? `&${filterQueryString}` : ""
  }`;
  const csvHref = `/api/v1/admin/finops/export?format=csv${
    filterQueryString ? `&${filterQueryString}` : ""
  }`;

  function resolveProjectName(it: FinOpsItem): string {
    if (it.project_code) return it.project_code;
    const found = projects.find((p) => p.project_id === it.project_id);
    return found ? `${found.project_title_fa} (${found.project_code})` : it.project_id;
  }

  return (
    <div className="space-y-5">
      {/* کارت‌های شاخص کلیدی */}
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="p-4">
          <div className="text-xs font-medium text-ink-muted">کل مصرف قطعی</div>
          <div className="metric-num mt-1.5 text-xl font-bold text-ink">
            {formatPersianNumber(totalSpent)}
          </div>
          <div className="mt-0.5 text-[11px] text-ink-secondary">واحد میکرو (تسویه‌شده)</div>
        </Card>

        <Card className="p-4">
          <div className="text-xs font-medium text-ink-muted">سقف بودجه / مانده کل</div>
          <div className="metric-num mt-1.5 text-xl font-bold text-ink">
            {formatPersianNumber(totalCap)}
          </div>
          <div className="metric-num mt-0.5 text-[11px] text-teal">
            مانده: {formatPersianNumber(totalRemaining)} میکرو
          </div>
        </Card>

        <Card className="p-4">
          <div className="text-xs font-medium text-ink-muted">توکن‌های قطعی (ورودی / خروجی)</div>
          <div className="metric-num mt-1.5 text-lg font-bold text-ink">
            {formatPersianNumber(totalInTokens)} / {formatPersianNumber(totalOutTokens)}
          </div>
          <div className="mt-0.5 text-[11px] text-ink-secondary">ثبت‌شده از رسید سرویس‌دهنده</div>
        </Card>

        <Card className="p-4">
          <div className="text-xs font-medium text-ink-muted">میانگین صرفه‌جویی توکن</div>
          <div className="metric-num mt-1.5 text-xl font-bold text-ok">
            {formatPersianNumber(avgReduction)}٪
          </div>
          <div className="mt-0.5 text-[11px] text-ink-secondary">کاهش توکن ورودی نسبت به مبنا</div>
        </Card>
      </div>

      {/* هدر، فیلترها و لینک‌های خروجی */}
      <Card className="space-y-4 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <WalletIcon className="h-4 w-4 text-ink-secondary" />
            <h2 className="text-sm font-bold text-ink">گزارش بودجه، تعرفه و مصرف توکن</h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              disabled={loading}
              onClick={() => void loadSummary()}
              icon={<RefreshIcon className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />}
            >
              به‌روزرسانی
            </Button>
            <a
              href={xlsxHref}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-brand px-3 text-xs font-medium text-brand-on shadow-sm transition-colors hover:bg-brand-hover"
            >
              <DownloadIcon className="h-3.5 w-3.5" />
              <span>خروجی XLSX</span>
            </a>
            <a
              href={csvHref}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-3 text-xs font-medium text-ink shadow-sm transition-colors hover:border-line-strong hover:bg-subtle"
            >
              <DownloadIcon className="h-3.5 w-3.5" />
              <span>خروجی CSV</span>
            </a>
          </div>
        </div>

        {/* فیلتر پروژه، دوره و بازه تاریخ */}
        <div className="grid grid-cols-1 gap-3 border-t border-line-subtle pt-3 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label htmlFor="finops-filter-project" className="mb-1 block text-[11px] font-medium text-ink-secondary">
              فیلتر پروژه
            </label>
            <Select
              id="finops-filter-project"
              value={filterProjectId}
              onChange={(e) => setFilterProjectId(e.target.value)}
              className="h-9 text-xs"
            >
              <option value="">همه پروژه‌ها</option>
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {p.project_title_fa} ({p.project_code})
                </option>
              ))}
            </Select>
          </div>

          <div>
            <label htmlFor="finops-filter-period" className="mb-1 block text-[11px] font-medium text-ink-secondary">
              دوره (period_key)
            </label>
            <Input
              id="finops-filter-period"
              type="text"
              value={filterPeriodKey}
              onChange={(e) => setFilterPeriodKey(e.target.value)}
              placeholder="مثلاً 1405-09"
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="finops-filter-from" className="mb-1 block text-[11px] font-medium text-ink-secondary">
              از تاریخ (from_date)
            </label>
            <Input
              id="finops-filter-from"
              type="date"
              value={filterFromDate}
              onChange={(e) => setFilterFromDate(e.target.value)}
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="finops-filter-to" className="mb-1 block text-[11px] font-medium text-ink-secondary">
              تا تاریخ (to_date)
            </label>
            <Input
              id="finops-filter-to"
              type="date"
              value={filterToDate}
              onChange={(e) => setFilterToDate(e.target.value)}
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div className="flex items-end gap-2">
            <Button
              type="button"
              variant="secondary"
              size="md"
              onClick={() => void loadSummary()}
              icon={<SearchIcon className="h-3.5 w-3.5" />}
              className="h-9 flex-1 text-xs"
            >
              اعمال فیلتر
            </Button>
            {(filterProjectId || filterPeriodKey || filterFromDate || filterToDate) && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={handleResetFilters}
                className="h-9 text-xs"
              >
                حذف
              </Button>
            )}
          </div>
        </div>
      </Card>

      {banner && (
        <StatusBanner
          tone={banner.tone}
          message={banner.text}
          onDismiss={() => setBanner(null)}
        />
      )}

      {/* فرم تنظیم سقف بودجه */}
      <Card className="p-4">
        <form onSubmit={handleUpdateBudget} className="flex flex-wrap items-end gap-3">
          <div className="w-full sm:w-72">
            <label htmlFor="finops-pid" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              پروژه
            </label>
            <Select
              id="finops-pid"
              required
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="h-9 w-full text-xs sm:w-72"
            >
              <option value="">انتخاب پروژه...</option>
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {p.project_title_fa} ({p.project_code})
                </option>
              ))}
            </Select>
          </div>

          <div className="w-32">
            <label htmlFor="finops-period" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              دوره
            </label>
            <Input
              id="finops-period"
              type="text"
              required
              value={periodKey}
              onChange={(e) => setPeriodKey(e.target.value)}
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div className="w-40">
            <label htmlFor="finops-cap" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              سقف بودجه (میکرو)
            </label>
            <Input
              id="finops-cap"
              type="number"
              min={0}
              required
              value={capMicros}
              onChange={(e) => setCapMicros(e.target.value)}
              className="ltr-island metric-num h-9 font-mono text-xs"
            />
          </div>

          <Button
            type="submit"
            variant="primary"
            size="md"
            loading={savingBudget}
            disabled={!projectId}
          >
            تنظیم سقف بودجه
          </Button>
        </form>
      </Card>

      {/* جدول کامل FinOps */}
      <Card className="overflow-hidden">
        {items.length === 0 ? (
          <div className="p-5">
            <EmptyState
              icon={<WalletIcon className="h-5 w-5 text-ink-muted" />}
              title="اطلاعات بودجه و مصرفی ثبت نشده است"
              description="با ثبت سقف بودجه یا انجام فراخوانی‌های هوش مصنوعی، گزارش مصرف در اینجا نمایش داده می‌شود."
              className="py-8"
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-start text-xs">
              <thead className="border-b border-line bg-subtle font-semibold text-ink-secondary">
                <tr>
                  <th className="px-3.5 py-2.5 text-start">پروژه / دوره</th>
                  <th className="px-3.5 py-2.5 text-start">هزینه واقعی در برابر مبنا</th>
                  <th className="px-3.5 py-2.5 text-start">سقف و مانده بودجه</th>
                  <th className="px-3.5 py-2.5 text-start">توکن ورودی / خروجی</th>
                  <th className="px-3.5 py-2.5 text-start">تعرفه (ورودی / خروجی)</th>
                  <th className="px-3.5 py-2.5 text-start">تفکیک فراخوانی‌ها</th>
                  <th className="px-3.5 py-2.5 text-start">رزرو نامعلوم</th>
                  <th className="px-3.5 py-2.5 text-start">صرفه‌جویی</th>
                  <th className="px-3.5 py-2.5 text-start">توقف سخت</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {items.map((it) => {
                  const spent = it.spent_micros_settled ?? it.spent_micros ?? 0;
                  const remaining =
                    it.remaining_cap_micros ?? Math.max(0, (it.cap_micros ?? 0) - spent);
                  const baselineCost =
                    it.estimated_baseline_micros ?? it.baseline_equiv_micros ?? null;
                  return (
                    <tr
                      key={`${it.project_id}-${it.period_key}`}
                      className="transition-colors hover:bg-subtle/60"
                    >
                      <td className="px-3.5 py-3">
                        <div className="flex flex-col gap-0.5">
                          <span className="font-medium text-ink">
                            {resolveProjectName(it)}
                          </span>
                          <span className="metric-num text-[11px] text-ink-muted">
                            دوره: {it.period_key}
                          </span>
                        </div>
                      </td>

                      <td className="px-3.5 py-3">
                        <div className="space-y-0.5">
                          <div className="metric-num font-semibold text-ink">
                            واقعی: {formatPersianNumber(spent)}
                          </div>
                          <div className="metric-num text-[11px] text-ink-secondary">
                            برآورد:{" "}
                            {baselineCost !== null
                              ? formatPersianNumber(baselineCost)
                              : `${formatPersianNumber(it.estimated_baseline_in_local)} توکن`}
                          </div>
                          <div className="text-[10.5px] text-ink-muted">
                            {it.cost_basis_label || "مبنای تعرفه فعال"}
                          </div>
                        </div>
                      </td>

                      <td className="px-3.5 py-3">
                        <div className="space-y-0.5">
                          <div className="metric-num text-ink-secondary">
                            سقف: {formatPersianNumber(it.cap_micros)}
                          </div>
                          <div className="metric-num font-semibold text-teal">
                            مانده: {formatPersianNumber(remaining)}
                          </div>
                        </div>
                      </td>

                      <td className="px-3.5 py-3">
                        <div className="metric-num space-y-0.5">
                          <div className="text-ink">
                            ورودی: {formatPersianNumber(it.settled_provider_input_tokens)}
                          </div>
                          <div className="text-ink-secondary">
                            خروجی: {formatPersianNumber(it.settled_provider_output_tokens ?? 0)}
                          </div>
                        </div>
                      </td>

                      <td className="px-3.5 py-3">
                        <div className="metric-num space-y-0.5 text-[11px] text-ink-secondary">
                          <div>
                            ورودی:{" "}
                            {it.rate_in_micros_per_1k !== undefined && it.rate_in_micros_per_1k !== null
                              ? formatPersianNumber(it.rate_in_micros_per_1k)
                              : "—"}
                          </div>
                          <div>
                            خروجی:{" "}
                            {it.rate_out_micros_per_1k !== undefined && it.rate_out_micros_per_1k !== null
                              ? formatPersianNumber(it.rate_out_micros_per_1k)
                              : "—"}
                          </div>
                        </div>
                      </td>

                      <td className="px-3.5 py-3">
                        <div className="flex flex-wrap gap-1 text-[10.5px]">
                          <Badge tone="neutral" className="metric-num">
                            چت: {formatPersianNumber(it.calls_chat ?? 0)}
                          </Badge>
                          <Badge tone="info" className="metric-num">
                            نمایه‌سازی پولی: {formatPersianNumber(it.calls_paid_indexing ?? 0)}
                          </Badge>
                          <Badge tone="warn" className="metric-num">
                            تلاش مجدد: {formatPersianNumber(it.calls_retry_escalation ?? 0)}
                          </Badge>
                          <Badge tone="teal" className="metric-num">
                            صفر-توکن: {formatPersianNumber(it.calls_zero_token_artifact_open)}
                          </Badge>
                        </div>
                      </td>

                      <td className="metric-num px-3.5 py-3 text-warn">
                        {formatPersianNumber(it.held_unknown_micros)} (
                        {formatPersianNumber(it.held_unknown_count)})
                      </td>

                      <td className="px-3.5 py-3">
                        <div className="metric-num space-y-0.5">
                          <div className="font-semibold text-ok">
                            توکن: {formatPersianNumber(it.input_reduction_pct)}٪
                          </div>
                          <div className="font-semibold text-teal">
                            هزینه: {formatPersianNumber(it.cost_reduction_pct)}٪
                          </div>
                        </div>
                      </td>

                      <td className="px-3.5 py-3">
                        <Badge tone={it.hard_stop_reached ? "err" : "ok"} dot>
                          {it.hard_stop_reached ? "متوقف" : "آزاد"}
                        </Badge>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
