"use client";

import { useEffect, useRef, useState } from "react";
import * as echarts from "echarts";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { BarChartIcon, DownloadIcon, MaximizeIcon } from "./Icons";
import { Badge } from "./ui/Primitives";

export interface DerivedChartSpec {
  id: string;
  title: string;
  subtitle?: string;
  option: Record<string, unknown>;
}

interface ThemePalette {
  textPrimary: string;
  textSecondary: string;
  textMuted: string;
  borderDefault: string;
  bgSurface: string;
  bgElevated: string;
  aiAccent: string;
  accentTeal: string;
  statusInfo: string;
  statusWarn: string;
}

function readThemePalette(): ThemePalette {
  if (typeof window === "undefined") {
    return {
      textPrimary: "#141413",
      textSecondary: "#43413B",
      textMuted: "#636058",
      borderDefault: "rgba(20, 20, 19, 0.12)",
      bgSurface: "#FFFFFF",
      bgElevated: "#FFFFFF",
      aiAccent: "#C86443",
      accentTeal: "#0F766E",
      statusInfo: "#1D64D8",
      statusWarn: "#B4690E",
    };
  }
  const styles = getComputedStyle(document.documentElement);
  const pick = (name: string, fallback: string) => styles.getPropertyValue(name).trim() || fallback;
  return {
    textPrimary: pick("--text-primary", "#141413"),
    textSecondary: pick("--text-secondary", "#43413B"),
    textMuted: pick("--text-muted", "#636058"),
    borderDefault: pick("--border-default", "rgba(20, 20, 19, 0.12)"),
    bgSurface: pick("--bg-surface", "#FFFFFF"),
    bgElevated: pick("--bg-elevated", "#FFFFFF"),
    aiAccent: pick("--ai-accent", "#C86443"),
    accentTeal: pick("--accent-teal", "#0F766E"),
    statusInfo: pick("--status-info", "#1D64D8"),
    statusWarn: pick("--status-warning", "#B4690E"),
  };
}

function applyThemeToOption(raw: Record<string, unknown>, p: ThemePalette): Record<string, unknown> {
  const palette = [p.accentTeal, p.aiAccent, p.statusInfo, p.statusWarn];
  const clone: Record<string, unknown> = { ...raw };

  clone.backgroundColor = "transparent";
  clone.color = palette;
  clone.textStyle = {
    fontFamily: "Vazirmatn, Tahoma, sans-serif",
    color: p.textSecondary,
  };

  // Avoid duplicate title inside ECharts canvas when card header renders title
  if (clone.title && typeof clone.title === "object") {
    clone.title = undefined;
  }

  clone.tooltip = {
    trigger: "axis",
    backgroundColor: p.bgElevated,
    borderColor: p.borderDefault,
    borderWidth: 1,
    textStyle: {
      color: p.textPrimary,
      fontFamily: "Vazirmatn, Tahoma, sans-serif",
      fontSize: 11,
    },
    ...(typeof raw.tooltip === "object" && raw.tooltip ? (raw.tooltip as Record<string, unknown>) : {}),
  };

  if (raw.legend && typeof raw.legend === "object") {
    clone.legend = {
      ...(raw.legend as Record<string, unknown>),
      top: 0,
      textStyle: {
        color: p.textSecondary,
        fontFamily: "Vazirmatn, Tahoma, sans-serif",
        fontSize: 11,
      },
    };
  }

  clone.grid = {
    top: raw.legend ? 34 : 18,
    right: 16,
    bottom: 26,
    left: 44,
    containLabel: true,
    ...(typeof raw.grid === "object" && raw.grid ? (raw.grid as Record<string, unknown>) : {}),
  };

  const styleAxis = (ax: unknown) => {
    if (!ax || typeof ax !== "object") return ax;
    const obj = ax as Record<string, unknown>;
    return {
      ...obj,
      axisLine: { lineStyle: { color: p.borderDefault } },
      axisTick: { show: false },
      axisLabel: {
        color: p.textMuted,
        fontSize: 10.5,
        fontFamily: "Vazirmatn, Tahoma, sans-serif",
        ...(typeof obj.axisLabel === "object" && obj.axisLabel ? (obj.axisLabel as Record<string, unknown>) : {}),
      },
      splitLine:
        obj.type === "category"
          ? { show: false }
          : { lineStyle: { color: p.borderDefault, type: "dashed" } },
    };
  };

  if (Array.isArray(raw.xAxis)) {
    clone.xAxis = raw.xAxis.map(styleAxis);
  } else if (raw.xAxis) {
    clone.xAxis = styleAxis(raw.xAxis);
  }

  if (Array.isArray(raw.yAxis)) {
    clone.yAxis = raw.yAxis.map(styleAxis);
  } else if (raw.yAxis) {
    clone.yAxis = styleAxis(raw.yAxis);
  }

  if (Array.isArray(raw.series)) {
    clone.series = raw.series.map((s, idx) => {
      if (!s || typeof s !== "object") return s;
      const seriesObj = { ...(s as Record<string, unknown>) };
      const seriesColor = palette[idx % palette.length];
      if (!seriesObj.itemStyle) {
        seriesObj.itemStyle =
          seriesObj.type === "bar"
            ? { color: seriesColor, borderRadius: [5, 5, 0, 0] }
            : { color: seriesColor };
      }
      if (seriesObj.type === "line" && !seriesObj.lineStyle) {
        seriesObj.lineStyle = { width: 2.5, color: seriesColor };
      }
      return seriesObj;
    });
  }

  return clone;
}

export function buildInlineChartsFromNumbers(
  calc: Record<string, unknown>,
  cutoffLabel: string | null
): DerivedChartSpec[] {
  const specs: DerivedChartSpec[] = [];
  const cutoffSuffix = cutoffLabel ? `برش ${cutoffLabel}` : "نسخه فعال";

  const delayed = Array.isArray(calc.delayed_4d_activities)
    ? (calc.delayed_4d_activities as Array<Record<string, unknown>>)
    : [];
  if (delayed.length > 0) {
    const labels = delayed.map((r, i) => String(r.activity_uid || r.task_name || `A-${i + 1}`));
    const planned = delayed.map((r) => Number(r.planned_pct_at_cutoff ?? 0));
    const actual = delayed.map((r) => Number(r.actual_pct_at_cutoff ?? 0));
    specs.push({
      id: "delayed-activities-chart",
      title: "مقایسه پیشرفت برنامه‌ای و واقعی فعالیت‌های دارای تاخیر",
      subtitle: `${cutoffSuffix} · واحد: درصد (٪)`,
      option: {
        legend: { data: ["برنامه مصوب (٪)", "پیشرفت واقعی (٪)"] },
        xAxis: { type: "category", data: labels },
        yAxis: { type: "value", min: 0, max: 100 },
        series: [
          { name: "برنامه مصوب (٪)", type: "bar", barMaxWidth: 26, data: planned },
          { name: "پیشرفت واقعی (٪)", type: "bar", barMaxWidth: 26, data: actual },
        ],
      },
    });
  }

  const costRows = Array.isArray(calc.cost_5d_summary)
    ? (calc.cost_5d_summary as Array<Record<string, unknown>>)
    : [];
  if (costRows.length > 0) {
    const labels = costRows.map((r, i) => String(r.boq_row_code || r.item_description_fa || `BOQ-${i + 1}`));
    const approved = costRows.map((r) => Number(r.approved_amount_mrls ?? 0));
    const paid = costRows.map((r) => Number(r.paid_amount_mrls ?? 0));
    specs.push({
      id: "cost-summary-chart",
      title: "تراز مبلغ مصوب در برابر پرداخت‌شده (ساختار هزینه)",
      subtitle: `${cutoffSuffix} · میلیون ریال`,
      option: {
        legend: { data: ["مبلغ مصوب", "پرداخت‌شده"] },
        xAxis: { type: "category", data: labels },
        yAxis: { type: "value" },
        series: [
          { name: "مبلغ مصوب", type: "bar", barMaxWidth: 26, data: approved },
          { name: "پرداخت‌شده", type: "bar", barMaxWidth: 26, data: paid },
        ],
      },
    });
  }

  const cashRows = Array.isArray(calc.cashflow_str_summary)
    ? (calc.cashflow_str_summary as Array<Record<string, unknown>>)
    : [];
  if (cashRows.length > 0) {
    const labels = cashRows.map((r, i) => String(r.week_saturday_jalali || r.week_saturday_miladi || `W${i + 1}`));
    const periodic = cashRows.map((r) => Number(r.periodic_cashflow_adj_mrls ?? 0));
    const cumulative = cashRows.map((r) => Number(r.cumulative_cashflow_adj_mrls ?? 0));
    specs.push({
      id: "cashflow-chart",
      title: "روند جریان نقدینگی هفتگی و تجمعی",
      subtitle: `${cutoffSuffix} · میلیون ریال`,
      option: {
        legend: { data: ["جریان دوره‌ای", "نقدینگی تجمعی"] },
        xAxis: { type: "category", data: labels },
        yAxis: { type: "value" },
        series: [
          { name: "جریان دوره‌ای", type: "bar", barMaxWidth: 22, data: periodic },
          { name: "نقدینگی تجمعی", type: "line", smooth: true, symbol: "circle", symbolSize: 6, data: cumulative },
        ],
      },
    });
  }

  return specs;
}

export function InlineChatChart({
  title,
  subtitle,
  option,
  height = 220,
  onExpand,
  xlsxUrl,
  pngUrl,
  zeroTokenBadge = false,
  className = "",
}: {
  title: string;
  subtitle?: string;
  option: Record<string, unknown>;
  height?: number;
  onExpand?: () => void;
  xlsxUrl?: string;
  pngUrl?: string;
  zeroTokenBadge?: boolean;
  className?: string;
}) {
  const hostRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const [themeTick, setThemeTick] = useState(0);

  useEffect(() => {
    const observer = new MutationObserver(() => setThemeTick((t) => t + 1));
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme", "class"],
    });
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    const chart = echarts.init(host);
    chartRef.current = chart;

    const ro = new ResizeObserver(() => {
      chart.resize();
    });
    ro.observe(host);

    return () => {
      ro.disconnect();
      chart.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const palette = readThemePalette();
    const themed = applyThemeToOption(option, palette);
    chart.setOption(themed as echarts.EChartsCoreOption, true);
  }, [option, themeTick]);

  return (
    <div className={`overflow-hidden rounded-xl border border-line bg-surface shadow-sm ${className}`}>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-subtle/40 px-3 py-2">
        <div className="flex min-w-0 items-center gap-2">
          <BarChartIcon className="h-3.5 w-3.5 shrink-0 text-ai" />
          <div className="min-w-0">
            <h4 className="truncate text-[11.5px] font-bold text-ink">{title}</h4>
            {subtitle && (
              <p className="metric-num truncate text-[10.5px] text-ink-muted">{subtitle}</p>
            )}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {zeroTokenBadge && <Badge tone="teal">بدون مصرف توکن</Badge>}
          {xlsxUrl && (
            <a
              href={xlsxUrl}
              className="inline-flex h-6 items-center gap-1 rounded-md border border-ok/25 bg-ok-bg px-2 text-[10.5px] font-medium text-ok transition-opacity hover:opacity-85"
            >
              <DownloadIcon className="h-3 w-3" />
              <span>اکسل</span>
            </a>
          )}
          {pngUrl && (
            <a
              href={pngUrl}
              className="inline-flex h-6 items-center gap-1 rounded-md border border-line bg-surface px-2 text-[10.5px] font-medium text-ink-secondary transition-colors hover:bg-subtle hover:text-ink"
            >
              <DownloadIcon className="h-3 w-3" />
              <span>PNG</span>
            </a>
          )}
          {onExpand && (
            <button
              type="button"
              onClick={onExpand}
              className="inline-flex h-6 cursor-pointer items-center gap-1 rounded-md border border-line bg-surface px-2 text-[10.5px] font-medium text-ink-secondary transition-colors hover:border-line-strong hover:bg-subtle hover:text-ink"
            >
              <MaximizeIcon className="h-3 w-3" />
              <span>بزرگ‌نمایی</span>
            </button>
          )}
        </div>
      </div>
      <div className="p-2.5">
        <div ref={hostRef} style={{ height }} className="w-full" />
      </div>
    </div>
  );
}

export function formatChartMetaCount(n: number): string {
  return formatPersianNumber(n);
}
