"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import * as echarts from "echarts";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import {
  ActivityIcon,
  AlertTriangleIcon,
  BarChartIcon,
  CubeIcon,
  MaximizeIcon,
  MinimizeIcon,
  RefreshIcon,
} from "./Icons";
import { Badge, type BadgeTone, Button, EmptyState, SegmentedControl, Skeleton } from "./ui/Primitives";

export interface SummaryWbsRow {
  code?: string;
  wbs_code?: string;
  title?: string;
  title_fa?: string;
  task_name?: string;
  weight_pct?: number;
  weightPct?: number;
  progress_pct?: number;
  progressPct?: number;
  actual_pct?: number;
  status_label?: string;
  statusLabel?: string;
  tone?: BadgeTone;
}

export interface SummarySCurvePoint {
  label?: string;
  month?: string;
  period?: string;
  planned?: number;
  planned_pct?: number;
  actual?: number;
  actual_pct?: number;
  cost_variance?: number;
  variance?: number;
}

export interface ProjectSummary {
  project_id: string;
  project_code: string;
  project_title_fa: string;
  active_version_id: string | null;
  cutoff_date_jalali?: string | null;
  pbirs_sync_state?: string | null;
  pbirs_report_path?: string | null;
  embed_url?: string | null;
  role_code?: string | null;
  allowed_domains?: string[];
  euro_rate_ktmn?: number | null;
  euro_rate?: number | null;
  kpis?: {
    physical_progress_pct?: number | null;
    spi?: number | null;
    cpi?: number | null;
    budget_used_b?: number | null;
    budget_cap_pct?: number | null;
    approved_amount_mrls?: number | null;
    paid_amount_mrls?: number | null;
    delayed_activities_count?: number | null;
    euro_rate_ktmn?: number | null;
  } | null;
  physical_progress_pct?: number | null;
  spi?: number | null;
  cpi?: number | null;
  budget_used_b?: number | null;
  budget_cap_pct?: number | null;
  scurve?:
    | {
        months?: string[];
        labels?: string[];
        planned?: number[];
        actual?: number[];
        cost_variance?: number[];
        variance?: number[];
      }
    | SummarySCurvePoint[]
    | null;
  s_curve?: SummarySCurvePoint[] | null;
  wbs_rows?: SummaryWbsRow[] | null;
}

interface PbirsIframeProps {
  projectCode: string;
  embedUrl?: string;
  reportPath?: string | null;
  summary?: ProjectSummary | null;
}

type ReportViewMode = "live" | "offline";

function readThemePalette() {
  const styles = getComputedStyle(document.documentElement);
  const pick = (name: string, fallback: string) => styles.getPropertyValue(name).trim() || fallback;
  return {
    textPrimary: pick("--text-primary", "#141413"),
    textSecondary: pick("--text-secondary", "#43413B"),
    textMuted: pick("--text-muted", "#636058"),
    borderDefault: pick("--border-default", "rgba(20, 20, 19, 0.09)"),
    bgSurface: pick("--bg-surface", "#FFFFFF"),
    aiAccent: pick("--ai-accent", "#C86443"),
    accentTeal: pick("--accent-teal", "#0F766E"),
    statusWarn: pick("--status-warning", "#B4690E"),
  };
}

function normalizeReportSrc(
  projectCode: string,
  embedUrl?: string,
  reportPath?: string | null
): string | null {
  const candidate = (embedUrl || reportPath || "").trim();
  if (!candidate) {
    return `/reports/${projectCode}/MainReport?rs:embed=true`;
  }
  if (candidate.startsWith("/reports/") && !candidate.includes("rs:embed=")) {
    return `${candidate}${candidate.includes("?") ? "&" : "?"}rs:embed=true`;
  }
  return candidate;
}

export function PbirsIframe({
  projectCode,
  embedUrl,
  reportPath,
  summary,
}: PbirsIframeProps) {
  const [refreshKey, setRefreshKey] = useState(0);
  const [expanded, setExpanded] = useState(false);
  const [viewMode, setViewMode] = useState<ReportViewMode>("live");
  const [iframeLoading, setIframeLoading] = useState(true);
  const [iframeError, setIframeError] = useState(false);

  const chartHostRef = useRef<HTMLDivElement>(null);
  const chartInstanceRef = useRef<echarts.ECharts | null>(null);

  const resolvedSrc = useMemo(
    () => normalizeReportSrc(projectCode, embedUrl, reportPath),
    [projectCode, embedUrl, reportPath]
  );

  const scurveSeries = useMemo(() => {
    if (!summary) return null;
    const raw = summary.scurve ?? summary.s_curve;
    if (!raw) return null;
    if (Array.isArray(raw)) {
      if (raw.length === 0) return null;
      return {
        labels: raw.map((pt) => pt.label || pt.month || pt.period || "—"),
        planned: raw.map((pt) => Number(pt.planned_pct ?? pt.planned ?? 0)),
        actual: raw.map((pt) => Number(pt.actual_pct ?? pt.actual ?? 0)),
        costVariance: raw.map((pt) => Number(pt.cost_variance ?? pt.variance ?? 0)),
      };
    }
    const labels = raw.labels || raw.months || [];
    const planned = raw.planned || [];
    const actual = raw.actual || [];
    const costVariance = raw.cost_variance || raw.variance || [];
    if (labels.length === 0 && planned.length === 0 && actual.length === 0) {
      return null;
    }
    return { labels, planned, actual, costVariance };
  }, [summary]);

  const wbsRows = useMemo(() => {
    if (!summary?.wbs_rows || summary.wbs_rows.length === 0) return [];
    return summary.wbs_rows.map((row, idx) => {
      const code = row.code || row.wbs_code || `WBS-${idx + 1}`;
      const title = row.title || row.title_fa || row.task_name || "—";
      const weightPct = row.weight_pct ?? row.weightPct ?? null;
      const progressPct = row.progress_pct ?? row.progressPct ?? row.actual_pct ?? null;
      const statusLabel =
        row.status_label ||
        row.statusLabel ||
        (progressPct !== null && progressPct >= 100 ? "تکمیل‌شده" : "در جریان");
      const tone: BadgeTone =
        row.tone ||
        (progressPct !== null && progressPct >= 100 ? "ok" : "info");
      return { code, title, weightPct, progressPct, statusLabel, tone };
    });
  }, [summary]);

  useEffect(() => {
    setIframeLoading(true);
    setIframeError(false);
  }, [projectCode, refreshKey, resolvedSrc, viewMode]);

  useEffect(() => {
    if (!expanded) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setExpanded(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [expanded]);

  const applyChartOptions = useCallback(() => {
    const chart = chartInstanceRef.current;
    if (!chart || !scurveSeries) return;
    const p = readThemePalette();

    chart.setOption(
      {
        backgroundColor: "transparent",
        textStyle: {
          fontFamily: "Vazirmatn, Tahoma, system-ui, sans-serif",
          color: p.textSecondary,
        },
        tooltip: {
          trigger: "axis",
          backgroundColor: p.bgSurface,
          borderColor: p.borderDefault,
          borderWidth: 1,
          textStyle: {
            color: p.textPrimary,
            fontFamily: "Vazirmatn, Tahoma, system-ui, sans-serif",
            fontSize: 12,
          },
          axisPointer: {
            type: "cross",
            lineStyle: { color: p.borderDefault },
          },
        },
        legend: {
          top: 4,
          left: "center",
          itemWidth: 12,
          itemHeight: 8,
          textStyle: {
            color: p.textSecondary,
            fontSize: 11,
          },
          data: ["برنامه تجمعی", "پیشرفت واقعی", "انحراف هزینه"],
        },
        grid: {
          top: 42,
          right: 48,
          bottom: 28,
          left: 48,
        },
        xAxis: {
          type: "category",
          data: scurveSeries.labels,
          axisLine: { lineStyle: { color: p.borderDefault } },
          axisTick: { show: false },
          axisLabel: { color: p.textMuted, fontSize: 11 },
        },
        yAxis: [
          {
            type: "value",
            name: "پیشرفت ٪",
            min: 0,
            max: 100,
            nameTextStyle: { color: p.textMuted, fontSize: 10 },
            axisLabel: { color: p.textMuted, fontSize: 11, formatter: "{value}%" },
            splitLine: { lineStyle: { color: p.borderDefault, type: "dashed" } },
          },
          {
            type: "value",
            name: "انحراف",
            nameTextStyle: { color: p.textMuted, fontSize: 10 },
            axisLabel: { color: p.textMuted, fontSize: 11 },
            splitLine: { show: false },
          },
        ],
        series: [
          {
            name: "برنامه تجمعی",
            type: "line",
            smooth: true,
            symbol: "none",
            data: scurveSeries.planned,
            lineStyle: { color: p.textMuted, width: 2, type: "dashed" },
            itemStyle: { color: p.textMuted },
          },
          {
            name: "پیشرفت واقعی",
            type: "line",
            smooth: true,
            symbol: "circle",
            symbolSize: 6,
            data: scurveSeries.actual,
            lineStyle: { color: p.accentTeal, width: 2.5 },
            itemStyle: { color: p.accentTeal },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: `${p.accentTeal}33` },
                { offset: 1, color: `${p.accentTeal}00` },
              ]),
            },
          },
          {
            name: "انحراف هزینه",
            type: "bar",
            yAxisIndex: 1,
            barMaxWidth: 18,
            data: scurveSeries.costVariance.map((val) => ({
              value: val,
              itemStyle: {
                color: val >= 0 ? p.accentTeal : p.aiAccent,
                borderRadius: val >= 0 ? [4, 4, 0, 0] : [0, 0, 4, 4],
              },
            })),
          },
        ],
      },
      true
    );
  }, [scurveSeries]);

  useEffect(() => {
    if (viewMode !== "offline" || !scurveSeries) return;
    const host = chartHostRef.current;
    if (!host) return;

    const chart = echarts.init(host);
    chartInstanceRef.current = chart;
    applyChartOptions();

    const resizeObserver = new ResizeObserver(() => {
      chart.resize();
    });
    resizeObserver.observe(host);

    const themeObserver = new MutationObserver(() => {
      applyChartOptions();
    });
    themeObserver.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme", "class"],
    });

    return () => {
      themeObserver.disconnect();
      resizeObserver.disconnect();
      chart.dispose();
      chartInstanceRef.current = null;
    };
  }, [viewMode, scurveSeries, applyChartOptions]);

  const showOfflineSummary = viewMode === "offline";

  const physicalProgress =
    summary?.kpis?.physical_progress_pct ?? summary?.physical_progress_pct ?? null;
  const spi = summary?.kpis?.spi ?? summary?.spi ?? null;
  const cpi = summary?.kpis?.cpi ?? summary?.cpi ?? null;
  const budgetUsedB = summary?.kpis?.budget_used_b ?? summary?.budget_used_b ?? null;
  const budgetCapPct = summary?.kpis?.budget_cap_pct ?? summary?.budget_cap_pct ?? null;
  const paidMrls = summary?.kpis?.paid_amount_mrls ?? null;
  const approvedMrls = summary?.kpis?.approved_amount_mrls ?? null;
  const euroRateKtmn =
    summary?.kpis?.euro_rate_ktmn ?? summary?.euro_rate_ktmn ?? summary?.euro_rate ?? null;

  const frameContent = (
    <div
      className={
        expanded
          ? "animate-modal-in fixed inset-3 z-50 flex flex-col overflow-hidden rounded-2xl border border-line-strong bg-surface shadow-modal"
          : "flex h-full flex-col overflow-hidden rounded-2xl border border-line bg-surface shadow-card"
      }
    >
      {/* نوار ابزار ۴۴ پیکسلی قاب گزارش */}
      <div className="flex min-h-[44px] flex-wrap items-center justify-between gap-2 border-b border-line bg-chrome/70 px-3 py-1.5">
        <div className="flex flex-wrap items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-md border border-line bg-surface text-teal">
            <BarChartIcon className="h-3.5 w-3.5" />
          </span>
          <span className="text-xs font-bold text-ink">داشبورد تحلیلی پروژه</span>
          <span
            dir="ltr"
            className="ltr-island rounded-md border border-line bg-surface px-2 py-0.5 font-mono text-[11px] font-medium text-ink-secondary"
          >
            {projectCode}
          </span>
          <Badge
            tone={showOfflineSummary ? "teal" : "ok"}
            dot
            pulse={!showOfflineSummary}
            className="hidden sm:inline-flex"
          >
            {showOfflineSummary ? "خلاصه داده‌های نسخه‌دار" : "گزارش زنده"}
          </Badge>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <SegmentedControl<ReportViewMode>
            ariaLabel="حالت نمایش گزارش"
            value={viewMode}
            onChange={setViewMode}
            options={[
              { value: "live", label: "گزارش زنده" },
              { value: "offline", label: "خلاصه نسخه" },
            ]}
          />

          {!showOfflineSummary && (
            <Button
              size="xs"
              variant="secondary"
              onClick={() => setRefreshKey((k) => k + 1)}
              aria-label="بازخوانی گزارش"
              icon={<RefreshIcon className="h-3.5 w-3.5" />}
            >
              <span className="hidden md:inline">بازخوانی</span>
            </Button>
          )}

          <Button
            size="xs"
            variant="secondary"
            onClick={() => setExpanded((v) => !v)}
            aria-label={expanded ? "خروج از تمام‌صفحه" : "نمایش تمام‌صفحه"}
            icon={
              expanded ? (
                <MinimizeIcon className="h-3.5 w-3.5" />
              ) : (
                <MaximizeIcon className="h-3.5 w-3.5" />
              )
            }
          >
            <span className="hidden md:inline">{expanded ? "خروج تمام‌صفحه" : "تمام‌صفحه"}</span>
          </Button>
        </div>
      </div>

      {/* بدنه گزارش */}
      {showOfflineSummary ? (
        <div className="flex flex-1 flex-col gap-3.5 overflow-y-auto bg-canvas p-3.5 sm:p-4">
          {!summary ? (
            <EmptyState
              icon={<BarChartIcon className="h-5 w-5 text-ink-muted" />}
              title="خلاصه پروژه هنوز بارگذاری نشده است"
              description="پس از دریافت اطلاعات نسخه فعال از سرور، شاخص‌های واقعی، منحنی پیشرفت و جدول ساختار شکست کار در این بخش نمایش داده می‌شوند."
              className="my-auto py-12"
            />
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <ActivityIcon className="h-4 w-4 text-ai" />
                  <span className="text-sm font-bold text-ink">
                    {summary.project_title_fa || "خلاصه وضعیت و کنترل پروژه"}
                  </span>
                  <Badge tone={summary.active_version_id ? "teal" : "warn"} dot>
                    نسخه فعال:{" "}
                    <span className="ltr-island font-mono">
                      {summary.active_version_id || "منتشر نشده"}
                    </span>
                  </Badge>
                  {summary.cutoff_date_jalali && (
                    <Badge tone="neutral" className="metric-num">
                      تاریخ برش: {summary.cutoff_date_jalali}
                    </Badge>
                  )}
                </div>

                {euroRateKtmn !== null && (
                  <span className="metric-num rounded-lg border border-line bg-surface px-2.5 py-1 text-[11px] text-ink-secondary">
                    نرخ مبنای یورو:{" "}
                    <strong className="font-semibold text-ink">
                      {formatPersianNumber(euroRateKtmn)}
                    </strong>{" "}
                    هزار تومان
                  </span>
                )}
              </div>

              {/* کارت‌های شاخص کلیدی واقعی از API */}
              <div className="grid grid-cols-2 gap-2.5 xl:grid-cols-4">
                <div className="rounded-xl border border-line bg-surface p-3 shadow-card">
                  <div className="text-[11px] text-ink-muted">پیشرفت فیزیکی</div>
                  <div className="metric-num mt-1 text-lg font-bold text-ink">
                    {physicalProgress !== null ? `${formatPersianNumber(physicalProgress)}٪` : "—"}
                  </div>
                  <div className="mt-1 text-[11px] font-medium text-teal">
                    {summary.active_version_id ? "مطابق نسخه فعال" : "در انتظار انتشار"}
                  </div>
                </div>

                <div className="rounded-xl border border-line bg-surface p-3 shadow-card">
                  <div className="text-[11px] text-ink-muted">شاخص زمان‌بندی (SPI)</div>
                  <div className="metric-num mt-1 font-mono text-lg font-bold text-ink" dir="ltr">
                    {spi !== null ? spi.toFixed(2) : "—"}
                  </div>
                  <div
                    className={`mt-1 text-[11px] font-medium ${
                      spi === null ? "text-ink-muted" : spi < 1 ? "text-warn" : "text-ok"
                    }`}
                  >
                    {spi === null
                      ? "ثبت‌نشده"
                      : spi < 1
                      ? "عقب‌تر از برنامه"
                      : "مطابق یا جلوتر از برنامه"}
                  </div>
                </div>

                <div className="rounded-xl border border-line bg-surface p-3 shadow-card">
                  <div className="text-[11px] text-ink-muted">شاخص هزینه (CPI)</div>
                  <div className="metric-num mt-1 font-mono text-lg font-bold text-ink" dir="ltr">
                    {cpi !== null ? cpi.toFixed(2) : "—"}
                  </div>
                  <div
                    className={`mt-1 text-[11px] font-medium ${
                      cpi === null ? "text-ink-muted" : cpi < 1 ? "text-warn" : "text-ok"
                    }`}
                  >
                    {cpi === null
                      ? "ثبت‌نشده"
                      : cpi < 1
                      ? "فزونی هزینه نسبت به برنامه"
                      : "کارایی هزینه مطلوب"}
                  </div>
                </div>

                <div className="rounded-xl border border-line bg-surface p-3 shadow-card">
                  <div className="text-[11px] text-ink-muted">
                    {budgetUsedB !== null ? "بودجه مصرف‌شده" : "پرداخت تاییدشده"}
                  </div>
                  <div className="metric-num mt-1 text-lg font-bold text-ink">
                    {budgetUsedB !== null
                      ? `${formatPersianNumber(budgetUsedB)} م.ت`
                      : paidMrls !== null
                      ? `${formatPersianNumber(paidMrls)} م.ریال`
                      : "—"}
                  </div>
                  <div className="metric-num mt-1 text-[11px] font-medium text-info">
                    {budgetCapPct !== null
                      ? `${formatPersianNumber(budgetCapPct)}٪ سقف مصوب`
                      : approvedMrls !== null
                      ? `از ${formatPersianNumber(approvedMrls)} م.ریال مصوب`
                      : "داده نسخه‌دار"}
                  </div>
                </div>
              </div>

              {/* نمودار تعاملی ECharts: منحنی S */}
              <div className="rounded-2xl border border-line bg-surface p-3.5 shadow-card">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-xs font-bold text-ink">
                      منحنی S پیشرفت تجمعی و انحراف هزینه
                    </h3>
                    <p className="text-[11px] text-ink-muted">
                      داده‌های استخراج‌شده از نسخه فعال پروژه در پایگاه داده
                    </p>
                  </div>
                  <Badge tone="ai" dot>
                    نمودار تحلیلی نسخه
                  </Badge>
                </div>
                {scurveSeries ? (
                  <div ref={chartHostRef} className="h-[270px] w-full" />
                ) : (
                  <EmptyState
                    icon={<BarChartIcon className="h-5 w-5 text-ink-muted" />}
                    title="داده‌ای برای منحنی پیشرفت ثبت نشده است"
                    description="با انتشار داده برنامه زمان‌بندی و برآورد پروژه، منحنی S در این بخش رسم می‌شود."
                    className="py-8"
                  />
                )}
              </div>

              {/* جدول ساختار شکست کار (WBS) */}
              <div className="overflow-hidden rounded-2xl border border-line bg-surface shadow-card">
                <div className="flex items-center justify-between border-b border-line bg-subtle/40 px-4 py-2.5">
                  <div className="flex items-center gap-2">
                    <CubeIcon className="h-3.5 w-3.5 text-teal" />
                    <span className="text-xs font-bold text-ink">خلاصه ساختار شکست کار (WBS)</span>
                  </div>
                  <span className="metric-num text-[11px] text-ink-muted">
                    {formatPersianNumber(wbsRows.length)} بسته کاری
                  </span>
                </div>

                {wbsRows.length === 0 ? (
                  <div className="p-4">
                    <EmptyState
                      title="ردیفی در ساختار شکست کار ثبت نشده است"
                      description="پس از پردازش و انتشار فایل‌های پروژه، ردیف‌های WBS از نسخه فعال بارگذاری می‌شوند."
                      className="py-6"
                    />
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-start text-xs">
                      <thead className="border-b border-line bg-subtle/20 text-[11px] text-ink-muted">
                        <tr>
                          <th className="px-3.5 py-2 text-start font-medium">کد</th>
                          <th className="px-3.5 py-2 text-start font-medium">شرح بسته کاری</th>
                          <th className="px-3.5 py-2 text-start font-medium">وزن</th>
                          <th className="px-3.5 py-2 text-start font-medium">پیشرفت</th>
                          <th className="px-3.5 py-2 text-end font-medium">وضعیت</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-line">
                        {wbsRows.map((row) => (
                          <tr key={row.code} className="transition-colors hover:bg-subtle/35">
                            <td className="px-3.5 py-2.5 font-mono text-[11px] text-ink-secondary" dir="ltr">
                              {row.code}
                            </td>
                            <td className="px-3.5 py-2.5 font-medium text-ink">{row.title}</td>
                            <td className="metric-num px-3.5 py-2.5 text-ink-secondary">
                              {row.weightPct !== null ? `${formatPersianNumber(row.weightPct)}٪` : "—"}
                            </td>
                            <td className="px-3.5 py-2.5">
                              {row.progressPct !== null ? (
                                <div className="flex items-center gap-2">
                                  <div className="h-1.5 w-20 overflow-hidden rounded-full bg-subtle">
                                    <div
                                      className="h-full rounded-full bg-teal transition-all"
                                      style={{ width: `${Math.max(0, Math.min(100, row.progressPct))}%` }}
                                    />
                                  </div>
                                  <span className="metric-num text-[11px] font-semibold text-ink">
                                    {formatPersianNumber(row.progressPct)}٪
                                  </span>
                                </div>
                              ) : (
                                <span className="text-ink-muted">—</span>
                              )}
                            </td>
                            <td className="px-3.5 py-2.5 text-end">
                              <Badge tone={row.tone} dot>
                                {row.statusLabel}
                              </Badge>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      ) : (
        <div className="relative flex-1 bg-canvas">
          {iframeLoading && !iframeError && (
            <div className="absolute inset-0 z-10 flex flex-col gap-3 bg-surface p-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Skeleton className="h-20 rounded-xl" />
                <Skeleton className="h-20 rounded-xl" />
                <Skeleton className="h-20 rounded-xl" />
                <Skeleton className="h-20 rounded-xl" />
              </div>
              <Skeleton className="flex-1 rounded-2xl" />
            </div>
          )}

          {iframeError || !resolvedSrc ? (
            <div className="flex h-full min-h-[380px] flex-col items-center justify-center gap-3 p-6 text-center">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-err/25 bg-err-bg text-err">
                <AlertTriangleIcon className="h-5 w-5" />
              </span>
              <p className="text-sm font-semibold text-ink">بارگذاری گزارش زنده Power BI انجام نشد</p>
              <p className="max-w-sm text-xs leading-6 text-ink-muted">
                ارتباط با سرور گزارش‌ساز برقرار نشد یا مسیر گزارش پیکربندی نشده است. می‌توانید خلاصه
                داده‌های نسخه‌دار پروژه را مشاهده کنید.
              </p>
              <div className="flex items-center gap-2 pt-1">
                <Button
                  size="sm"
                  variant="secondary"
                  icon={<RefreshIcon className="h-3.5 w-3.5" />}
                  onClick={() => setRefreshKey((k) => k + 1)}
                >
                  تلاش مجدد
                </Button>
                <Button
                  size="sm"
                  variant="primary"
                  icon={<BarChartIcon className="h-3.5 w-3.5" />}
                  onClick={() => setViewMode("offline")}
                >
                  خلاصه نسخه
                </Button>
              </div>
            </div>
          ) : (
            <iframe
              key={`${projectCode}-${refreshKey}-${resolvedSrc}`}
              title={`گزارش Power BI پروژه ${projectCode}`}
              src={resolvedSrc}
              allowFullScreen
              onLoad={() => setIframeLoading(false)}
              onError={() => {
                setIframeLoading(false);
                setIframeError(true);
              }}
              className="h-full min-h-[420px] w-full border-0 bg-surface"
            />
          )}
        </div>
      )}
    </div>
  );

  return (
    <>
      {expanded && (
        <div
          aria-hidden="true"
          onClick={() => setExpanded(false)}
          style={{ background: "var(--backdrop-scrim)" }}
          className="fixed inset-0 z-40 backdrop-blur-sm"
        />
      )}
      {frameContent}
    </>
  );
}
