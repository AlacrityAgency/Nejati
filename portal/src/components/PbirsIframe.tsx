"use client";

import { useState } from "react";
import { CubeIcon, MaximizeIcon, RefreshIcon } from "./Icons";

const DEFAULT_PBI_EMBED_URL =
  "https://app.powerbi.com/view?r=eyJrIjoiNWFjOTcxNjktODIzNy00OTlkLThjODktMWM1MGYwNzk0NzJlIiwidCI6IjlkMzA2MDc4LThlYTgtNGExZi05NDUyLWU0MzkxZDlkMWI0OSIsImMiOjF9";

interface PbirsIframeProps {
  projectCode: string;
  mockMode?: boolean;
  embedUrl?: string;
}

export function PbirsIframe({ projectCode, mockMode = false, embedUrl }: PbirsIframeProps) {
  const [refreshKey, setRefreshKey] = useState(0);
  const [expanded, setExpanded] = useState(false);
  const [showOfflinePreview, setShowOfflinePreview] = useState(false);

  const resolvedSrc =
    embedUrl ||
    process.env.NEXT_PUBLIC_PBI_EMBED_URL ||
    (mockMode ? DEFAULT_PBI_EMBED_URL : `/reports/${projectCode}/MainReport?rs:embed=true`);

  const containerClass = expanded
    ? "fixed inset-3 z-40 flex flex-col overflow-hidden rounded-2xl border border-line bg-surface shadow-2xl"
    : "flex h-full flex-col overflow-hidden rounded-2xl border border-line bg-surface shadow-sm";

  return (
    <div className={containerClass}>
      {/* نوار ابزار قاب گزارش */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-subtle px-4 py-2.5">
        <div className="flex items-center gap-2.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
              showOfflinePreview ? "bg-warn-bg text-warn" : "bg-ok-bg text-ok"
            }`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${showOfflinePreview ? "bg-warn" : "bg-ok"}`} />
            {showOfflinePreview ? "پیش‌نمایش آفلاین" : "گزارش زنده"}
          </span>
          <span className="text-xs font-semibold text-ink">داشبورد پروژه</span>
          <span
            dir="ltr"
            className="rounded-md border border-line bg-surface px-2 py-0.5 font-mono text-[11px] text-ink-secondary"
          >
            {projectCode}
          </span>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowOfflinePreview((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-surface px-2.5 py-1 text-xs font-medium text-ink transition-colors hover:bg-elevated"
          >
            <span>{showOfflinePreview ? "نمایش گزارش زنده" : "پیش‌نمایش آفلاین"}</span>
          </button>
          <button
            type="button"
            onClick={() => setRefreshKey((k) => k + 1)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-surface px-2.5 py-1 text-xs font-medium text-ink transition-colors hover:bg-elevated"
          >
            <RefreshIcon className="h-3.5 w-3.5 text-ink-secondary" />
            <span>بازخوانی</span>
          </button>
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-surface px-2.5 py-1 text-xs font-medium text-ink transition-colors hover:bg-elevated"
          >
            <MaximizeIcon className="h-3.5 w-3.5 text-ink-secondary" />
            <span>{expanded ? "خروج تمام‌صفحه" : "تمام‌صفحه"}</span>
          </button>
        </div>
      </div>

      {/* بدنه گزارش */}
      {showOfflinePreview ? (
        <div className="flex flex-1 flex-col gap-4 overflow-y-auto bg-canvas p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-bold text-ink">جریان نقدینگی و کنترل پروژه ۴D / ۵D</span>
            <span className="rounded-lg border border-line bg-surface px-3 py-1 text-xs text-ink-secondary tabular-nums">
              نرخ یورو: <strong className="text-ink">۷۵٬۰۰۰</strong> تومان
            </span>
          </div>

          {/* ۴ کارت شاخص کلیدی */}
          <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
            <div className="rounded-xl border border-line bg-surface p-3.5">
              <div className="text-xs text-ink-secondary">پیشرفت فیزیکی ۴D</div>
              <div className="mt-1 text-xl font-bold text-ink tabular-nums">۶۸٫۴٪</div>
              <div className="mt-1 text-[11px] font-medium text-teal">مطابق نسخه فعال</div>
            </div>
            <div className="rounded-xl border border-line bg-surface p-3.5">
              <div className="text-xs text-ink-secondary">شاخص زمان‌بندی</div>
              <div className="mt-1 text-xl font-bold text-ink tabular-nums" dir="ltr">
                0.96
              </div>
              <div className="mt-1 text-[11px] font-medium text-warn">۴٪ تاخیر مجاز</div>
            </div>
            <div className="rounded-xl border border-line bg-surface p-3.5">
              <div className="text-xs text-ink-secondary">شاخص هزینه</div>
              <div className="mt-1 text-xl font-bold text-ink tabular-nums" dir="ltr">
                1.04
              </div>
              <div className="mt-1 text-[11px] font-medium text-ok">۴٪ صرفه‌جویی</div>
            </div>
            <div className="rounded-xl border border-line bg-surface p-3.5">
              <div className="text-xs text-ink-secondary">بودجه مصرف‌شده ۵D</div>
              <div className="mt-1 text-xl font-bold text-ink tabular-nums">۴۲۸٫۵ م.ت</div>
              <div className="mt-1 text-[11px] font-medium text-info">۸۶٪ سقف مصوب</div>
            </div>
          </div>

          {/* نمای دوگانه مدل سه‌بعدی و نمودار پیشرفت */}
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <div className="flex flex-col justify-between rounded-xl border border-line bg-surface p-4 lg:col-span-5">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-bold text-ink">مدل سه‌بعدی BIM</span>
                <span className="inline-flex items-center gap-1 rounded bg-teal-bg px-2 py-0.5 text-[11px] font-medium text-teal">
                  <CubeIcon className="h-3 w-3" />
                  نمای سه‌بعدی
                </span>
              </div>
              <div className="flex h-40 flex-col items-center justify-center gap-2 rounded-xl border border-line bg-canvas p-4">
                <div className="h-6 w-24 rounded bg-brand" />
                <div className="h-7 w-32 rounded bg-teal" />
                <div className="h-9 w-40 rounded bg-line-strong" />
              </div>
            </div>

            <div className="flex flex-col justify-between rounded-xl border border-line bg-surface p-4 lg:col-span-7">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-bold text-ink">روند پیشرفت تجمعی</span>
                <span className="text-[11px] text-ink-secondary">برنامه در برابر واقعی</span>
              </div>
              <div className="flex h-40 items-end justify-around gap-2 rounded-xl border border-line bg-canvas px-4 pb-3 pt-6">
                {[
                  { m: "فروردین", p: 28, a: 25 },
                  { m: "اردیبهشت", p: 42, a: 40 },
                  { m: "خرداد", p: 58, a: 54 },
                  { m: "تیر", p: 72, a: 68 },
                  { m: "مرداد", p: 86, a: 80 },
                  { m: "شهریور", p: 98, a: 94 },
                ].map((bar) => (
                  <div key={bar.m} className="flex flex-col items-center gap-1.5">
                    <div className="flex items-end gap-1">
                      <span
                        className="w-3 rounded-t bg-line-strong"
                        style={{ height: `${bar.p}px` }}
                      />
                      <span
                        className="w-3 rounded-t bg-brand"
                        style={{ height: `${bar.a}px` }}
                      />
                    </div>
                    <span className="text-[10px] text-ink-secondary">{bar.m}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* خلاصه ساختار شکست کار */}
          <div className="rounded-xl border border-line bg-surface p-4">
            <div className="mb-3 text-xs font-bold text-ink">ساختار شکست کار</div>
            <div className="space-y-2 text-xs">
              {[
                { title: "فونداسیون و گودبرداری", pct: "۱۰۰٪", status: "تکمیل", cls: "bg-ok-bg text-ok" },
                { title: "اسکلت بتنی فاز ۲", pct: "۷۸٪", status: "تاخیر ۴٪", cls: "bg-warn-bg text-warn" },
                { title: "تاسیسات مکانیکی و برقی", pct: "۴۲٪", status: "مطابق برنامه", cls: "bg-ok-bg text-ok" },
              ].map((row) => (
                <div
                  key={row.title}
                  className="flex items-center justify-between rounded-lg border border-line bg-subtle px-3 py-2"
                >
                  <span className="font-medium text-ink">{row.title}</span>
                  <div className="flex items-center gap-3">
                    <span className="text-ink-secondary tabular-nums">{row.pct}</span>
                    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${row.cls}`}>
                      {row.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <iframe
          key={`${projectCode}-${refreshKey}`}
          title={`گزارش Power BI پروژه ${projectCode}`}
          src={resolvedSrc}
          allowFullScreen
          className="h-full min-h-[520px] w-full flex-1 border-0 bg-surface"
        />
      )}
    </div>
  );
}
