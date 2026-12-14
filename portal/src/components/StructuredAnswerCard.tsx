"use client";

import { useState } from "react";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import {
  AlertTriangleIcon,
  BarChartIcon,
  CheckCircleIcon,
  ChevronDownIcon,
  FileTextIcon,
  SparklesIcon,
} from "./Icons";
import { buildInlineChartsFromNumbers, InlineChatChart } from "./InlineChatChart";
import { RichMarkdown } from "./RichMarkdown";
import { Badge } from "./ui/Primitives";

export interface DocumentEvidenceItem {
  file_name: string;
  doc_version_label: string;
  page_number: number;
  clause_or_section_ref: string | null;
  has_version_conflict: boolean;
  snippet: string;
}

export interface StructuredAnswer {
  calculated_numbers: Record<string, unknown>;
  document_evidence: DocumentEvidenceItem[];
  analytical_summary_or_draft: {
    summary_fa: string;
    unverified_items: string[];
  };
}

const SCALAR_LABELS_FA: Record<string, string> = {
  project_code: "کد پروژه",
  query: "پرسش",
  spi: "شاخص زمان‌بندی (SPI)",
  cpi: "شاخص هزینه (CPI)",
  progress_pct: "درصد پیشرفت",
  variance: "انحراف",
  euro_rate_ktmn: "نرخ مبنای یورو (هزار تومان)",
};

const ARRAY_TITLES_FA: Record<string, string> = {
  delayed_4d_activities: "فعالیت‌های دارای تاخیر زمان‌بندی",
  procurement_chain: "زنجیره تامین و انطباق مدارک",
  cost_5d_summary: "خلاصه برآورد، صورت‌وضعیت و پرداخت",
  cashflow_str_summary: "جریان نقدینگی هفتگی سازه (CASH FLOW-STR)",
};

function formatPrimitiveValue(val: unknown): string {
  if (typeof val === "number") return formatPersianNumber(val);
  if (typeof val === "boolean") return val ? "بله" : "خیر";
  if (val === null || val === undefined || val === "") return "—";
  return String(val);
}

function isLtrMetricKey(key: string, val: unknown): boolean {
  if (key === "project_code" || key === "version_id" || key === "spi" || key === "cpi") {
    return true;
  }
  return typeof val === "string" && /^[A-Za-z0-9._:/-]+$/.test(val);
}

function asRecordList(val: unknown): Array<Record<string, unknown>> {
  if (!Array.isArray(val)) return [];
  return val.filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === "object" && !Array.isArray(item));
}

function renderKnownArrayTable(
  key: string,
  rows: Array<Record<string, unknown>>,
  cutoffLabel: string | null
) {
  if (key === "delayed_4d_activities") {
    return (
      <div className="overflow-x-auto rounded-xl border border-line bg-surface">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-subtle/40 px-3 py-2 text-[11px]">
          <span className="font-semibold text-ink">{ARRAY_TITLES_FA[key]}</span>
          <span className="metric-num text-ink-muted">
            واحد: درصد (٪) / روز {cutoffLabel ? `· برش: ${cutoffLabel}` : ""}
          </span>
        </div>
        <table className="w-full text-start text-[11px]">
          <thead className="border-b border-line bg-subtle/25 text-ink-muted">
            <tr>
              <th className="px-2.5 py-2 text-start font-medium">مرجع ردیف (UID / WBS)</th>
              <th className="px-2.5 py-2 text-start font-medium">شرح فعالیت</th>
              <th className="px-2.5 py-2 text-start font-medium">برنامه</th>
              <th className="px-2.5 py-2 text-start font-medium">واقعی</th>
              <th className="px-2.5 py-2 text-start font-medium">انحراف</th>
              <th className="px-2.5 py-2 text-start font-medium">شناوری</th>
              <th className="px-2.5 py-2 text-end font-medium">بحرانی</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line-subtle">
            {rows.map((r, idx) => (
              <tr key={`${String(r.activity_uid ?? idx)}`} className="hover:bg-subtle/35">
                <td className="px-2.5 py-2">
                  <div className="ltr-island font-mono text-[10.5px] font-medium text-ink">
                    {formatPrimitiveValue(r.activity_uid)}
                  </div>
                  {r.wbs_code ? (
                    <div className="ltr-island font-mono text-[10px] text-ink-muted">
                      WBS: {String(r.wbs_code)}
                    </div>
                  ) : null}
                </td>
                <td className="px-2.5 py-2 font-medium text-ink">
                  {formatPrimitiveValue(r.task_name)}
                </td>
                <td className="metric-num px-2.5 py-2 text-ink-secondary">
                  {r.planned_pct_at_cutoff !== undefined
                    ? `${formatPrimitiveValue(r.planned_pct_at_cutoff)}٪`
                    : "—"}
                </td>
                <td className="metric-num px-2.5 py-2 text-ink">
                  {r.actual_pct_at_cutoff !== undefined
                    ? `${formatPrimitiveValue(r.actual_pct_at_cutoff)}٪`
                    : "—"}
                </td>
                <td className="metric-num px-2.5 py-2 font-semibold text-warn">
                  {r.variance_pct !== undefined
                    ? `${formatPrimitiveValue(r.variance_pct)}٪`
                    : "—"}
                </td>
                <td className="metric-num px-2.5 py-2 text-ink-secondary">
                  {r.total_float_days !== null && r.total_float_days !== undefined
                    ? `${formatPrimitiveValue(r.total_float_days)} روز`
                    : "—"}
                </td>
                <td className="px-2.5 py-2 text-end">
                  <Badge tone={r.is_critical_verified ? "err" : "neutral"}>
                    {r.is_critical_verified ? "بحرانی" : "عادی"}
                  </Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  if (key === "procurement_chain") {
    return (
      <div className="overflow-x-auto rounded-xl border border-line bg-surface">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-subtle/40 px-3 py-2 text-[11px]">
          <span className="font-semibold text-ink">{ARRAY_TITLES_FA[key]}</span>
          <span className="text-ink-muted">
            انطباق فعالیت، برآورد و مدارک {cutoffLabel ? `· برش: ${cutoffLabel}` : ""}
          </span>
        </div>
        <table className="w-full text-start text-[11px]">
          <thead className="border-b border-line bg-subtle/25 text-ink-muted">
            <tr>
              <th className="px-2.5 py-2 text-start font-medium">شناسه قلم</th>
              <th className="px-2.5 py-2 text-start font-medium">شرح قلم</th>
              <th className="px-2.5 py-2 text-start font-medium">فعالیت مرتبط</th>
              <th className="px-2.5 py-2 text-start font-medium">مرجع مالی / مدرک</th>
              <th className="px-2.5 py-2 text-end font-medium">وضعیت تایید</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line-subtle">
            {rows.map((r, idx) => {
              const boqList = asRecordList(r.boq_items);
              const evList = asRecordList(r.evidence);
              const verified = Boolean(r.is_chain_verified);
              return (
                <tr key={`${String(r.procurement_item_id ?? idx)}`} className="hover:bg-subtle/35">
                  <td className="px-2.5 py-2 font-mono text-[10.5px] text-ink" dir="ltr">
                    {formatPrimitiveValue(r.procurement_item_id)}
                  </td>
                  <td className="px-2.5 py-2 font-medium text-ink">
                    {formatPrimitiveValue(r.item_title_fa)}
                  </td>
                  <td className="px-2.5 py-2 text-ink-secondary">
                    {r.activity_uid ? (
                      <span className="ltr-island font-mono text-[10.5px] text-ink">
                        {String(r.activity_uid)}
                      </span>
                    ) : null}
                    {r.task_name ? (
                      <div className="text-[11px] text-ink-secondary">{String(r.task_name)}</div>
                    ) : !r.activity_uid ? (
                      "—"
                    ) : null}
                  </td>
                  <td className="px-2.5 py-2 text-ink-secondary">
                    {boqList.length > 0 && (
                      <div className="ltr-island font-mono text-[10px]">
                        BOQ: {boqList.map((b) => String(b.boq_row_code ?? "—")).join(", ")}
                      </div>
                    )}
                    {evList.length > 0 && (
                      <div className="ltr-island font-mono text-[10px] text-ink-muted">
                        {evList
                          .map((ev) =>
                            ev.file_name
                              ? `${String(ev.file_name)}${ev.page_number ? ` (p.${ev.page_number})` : ""}`
                              : "مدرک"
                          )
                          .join(" · ")}
                      </div>
                    )}
                    {boqList.length === 0 && evList.length === 0 && "—"}
                  </td>
                  <td className="px-2.5 py-2 text-end">
                    <Badge tone={verified ? "ok" : "warn"} dot>
                      {verified ? "تایید شده" : String(r.unverified_reason || "تأیید نشده")}
                    </Badge>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    );
  }

  if (key === "cost_5d_summary") {
    return (
      <div className="overflow-x-auto rounded-xl border border-line bg-surface">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-subtle/40 px-3 py-2 text-[11px]">
          <span className="font-semibold text-ink">{ARRAY_TITLES_FA[key]}</span>
          <span className="text-ink-muted">
            مبالغ بر حسب میلیون ریال {cutoffLabel ? `· برش: ${cutoffLabel}` : ""}
          </span>
        </div>
        <table className="w-full text-start text-[11px]">
          <thead className="border-b border-line bg-subtle/25 text-ink-muted">
            <tr>
              <th className="px-2.5 py-2 text-start font-medium">مرجع ردیف (BOQ)</th>
              <th className="px-2.5 py-2 text-start font-medium">شرح آیتم</th>
              <th className="px-2.5 py-2 text-start font-medium">واحد</th>
              <th className="px-2.5 py-2 text-start font-medium">مبلغ مصوب</th>
              <th className="px-2.5 py-2 text-start font-medium">پرداخت‌شده</th>
              <th className="px-2.5 py-2 text-end font-medium">وضعیت</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line-subtle">
            {rows.map((r, idx) => (
              <tr key={`${String(r.boq_row_code ?? idx)}`} className="hover:bg-subtle/35">
                <td className="px-2.5 py-2 font-mono text-[10.5px] font-medium text-ink" dir="ltr">
                  {formatPrimitiveValue(r.boq_row_code)}
                </td>
                <td className="px-2.5 py-2 font-medium text-ink">
                  {formatPrimitiveValue(r.item_description_fa)}
                </td>
                <td className="px-2.5 py-2 text-ink-secondary">
                  {formatPrimitiveValue(r.unit_name)}
                </td>
                <td className="metric-num px-2.5 py-2 font-medium text-ink">
                  {formatPrimitiveValue(r.approved_amount_mrls)}
                </td>
                <td className="metric-num px-2.5 py-2 text-teal font-semibold">
                  {formatPrimitiveValue(r.paid_amount_mrls)}
                </td>
                <td className="px-2.5 py-2 text-end text-ink-secondary">
                  {r.payment_status_fa
                    ? String(r.payment_status_fa)
                    : r.unpaid_approved_mrls !== undefined
                    ? `مانده: ${formatPrimitiveValue(r.unpaid_approved_mrls)}`
                    : "ثبت‌شده"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  if (key === "cashflow_str_summary") {
    return (
      <div className="overflow-x-auto rounded-xl border border-line bg-surface">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-subtle/40 px-3 py-2 text-[11px]">
          <span className="font-semibold text-ink">{ARRAY_TITLES_FA[key]}</span>
          <span className="text-ink-muted">
            واحد: میلیون ریال / یورو {cutoffLabel ? `· برش: ${cutoffLabel}` : ""}
          </span>
        </div>
        <table className="w-full text-start text-[11px]">
          <thead className="border-b border-line bg-subtle/25 text-ink-muted">
            <tr>
              <th className="px-2.5 py-2 text-start font-medium">شنبه هفته (شمسی)</th>
              <th className="px-2.5 py-2 text-start font-medium">جریان دوره‌ای (م.ریال)</th>
              <th className="px-2.5 py-2 text-start font-medium">تجمعی (م.ریال)</th>
              <th className="px-2.5 py-2 text-end font-medium">معادل یورو (EUR)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line-subtle">
            {rows.map((r, idx) => (
              <tr key={`${String(r.week_saturday_miladi ?? idx)}`} className="hover:bg-subtle/35">
                <td className="metric-num px-2.5 py-2 font-medium text-ink">
                  {formatPrimitiveValue(r.week_saturday_jalali || r.week_saturday_miladi)}
                </td>
                <td className="metric-num px-2.5 py-2 text-ink">
                  {formatPrimitiveValue(r.periodic_cashflow_adj_mrls)}
                </td>
                <td className="metric-num px-2.5 py-2 font-semibold text-teal">
                  {formatPrimitiveValue(r.cumulative_cashflow_adj_mrls)}
                </td>
                <td className="metric-num px-2.5 py-2 text-end font-mono text-ink-secondary" dir="ltr">
                  {formatPrimitiveValue(r.periodic_cost_dynamic_eur)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  return null;
}

export function StructuredAnswerCard({ answer }: { answer: StructuredAnswer }) {
  const evidence = answer.document_evidence || [];
  const [evidenceOpen, setEvidenceOpen] = useState(() => evidence.length > 0);
  const [showInlineCharts, setShowInlineCharts] = useState(true);

  const calc = answer.calculated_numbers || {};
  const versionId = calc.version_id ? String(calc.version_id) : null;
  const cutoffDate = calc.cutoff_date_jalali ? String(calc.cutoff_date_jalali) : null;
  const derivedCharts = buildInlineChartsFromNumbers(calc, cutoffDate);

  const knownArrayKeys = [
    "delayed_4d_activities",
    "procurement_chain",
    "cost_5d_summary",
    "cashflow_str_summary",
  ];

  const extraEntries = Object.entries(calc).filter(
    ([key]) => key !== "version_id" && key !== "cutoff_date_jalali" && !knownArrayKeys.includes(key)
  );
  const scalarExtras = extraEntries.filter(
    ([, val]) => !Array.isArray(val) && (val === null || typeof val !== "object")
  );
  const arrayExtras = extraEntries.filter(([, val]) => Array.isArray(val));
  const objectExtras = extraEntries.filter(
    ([, val]) => val !== null && typeof val === "object" && !Array.isArray(val)
  );

  const hasKnownArrays = knownArrayKeys.some((k) => Array.isArray(calc[k]));
  const hasCalculatedData =
    Boolean(versionId) ||
    Boolean(cutoffDate) ||
    hasKnownArrays ||
    scalarExtras.length > 0 ||
    arrayExtras.length > 0 ||
    objectExtras.length > 0;

  const conflictCount = evidence.filter((ev) => ev.has_version_conflict).length;
  const unverifiedItems = answer.analytical_summary_or_draft?.unverified_items || [];
  const summaryFa = answer.analytical_summary_or_draft?.summary_fa || "";

  return (
    <div className="space-y-3 text-xs">
      {/* بخش ۱: اعداد محاسبه‌شده (داده نسخه‌دار) */}
      {hasCalculatedData && (
        <section className="space-y-2.5 rounded-xl border border-line bg-subtle/45 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-[11.5px] font-bold text-ink">
              <CheckCircleIcon className="h-3.5 w-3.5 text-teal" />
              <span>۱. اعداد محاسبه‌شده (داده نسخه‌دار)</span>
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              {versionId && (
                <Badge tone="teal">
                  نسخه: <span className="ltr-island font-mono">{versionId}</span>
                </Badge>
              )}
              {cutoffDate && (
                <Badge tone="neutral" className="metric-num">
                  تاریخ برش: {cutoffDate}
                </Badge>
              )}
              {derivedCharts.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowInlineCharts((v) => !v)}
                  className={`inline-flex cursor-pointer items-center gap-1 rounded-full border px-2.5 py-0.5 text-[10.5px] font-medium transition-colors ${
                    showInlineCharts
                      ? "border-ai/30 bg-ai-subtle text-ai"
                      : "border-line bg-surface text-ink-secondary hover:bg-subtle"
                  }`}
                >
                  <BarChartIcon className="h-3 w-3" />
                  <span>{showInlineCharts ? "پنهان کردن نمودار" : "نمایش نمودار"}</span>
                </button>
              )}
            </div>
          </div>

          {showInlineCharts && derivedCharts.length > 0 && (
            <div className="space-y-2.5">
              {derivedCharts.map((spec) => (
                <InlineChatChart
                  key={spec.id}
                  title={spec.title}
                  subtitle={spec.subtitle}
                  option={spec.option}
                  height={210}
                />
              ))}
            </div>
          )}

          {scalarExtras.length > 0 && (
            <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
              {scalarExtras.map(([key, val]) => {
                const formatted = formatPrimitiveValue(val);
                const ltr = isLtrMetricKey(key, val);
                return (
                  <div
                    key={key}
                    className="flex flex-col justify-between rounded-lg border border-line bg-surface px-2.5 py-2"
                  >
                    <span className="truncate text-[11px] text-ink-muted">
                      {SCALAR_LABELS_FA[key] || key}
                    </span>
                    <span
                      dir={ltr ? "ltr" : undefined}
                      title={formatted}
                      className={`metric-num mt-0.5 truncate text-xs font-semibold text-ink ${
                        ltr ? "text-left font-mono" : ""
                      }`}
                    >
                      {formatted}
                    </span>
                  </div>
                );
              })}
            </div>
          )}

          {objectExtras.map(([key, val]) => {
            const entries = Object.entries(val as Record<string, unknown>);
            return (
              <div key={key} className="rounded-xl border border-line bg-surface p-2.5">
                <div className="mb-1.5 text-[11px] font-semibold text-ink">
                  {SCALAR_LABELS_FA[key] || key}
                </div>
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                  {entries.map(([subKey, subVal]) => (
                    <div
                      key={subKey}
                      className="flex items-center justify-between gap-2 rounded-lg bg-subtle/40 px-2.5 py-1.5 text-[11px]"
                    >
                      <span className="text-ink-muted">{SCALAR_LABELS_FA[subKey] || subKey}</span>
                      <span className="metric-num font-semibold text-ink">
                        {formatPrimitiveValue(subVal)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}

          {knownArrayKeys.map((key) => {
            const raw = calc[key];
            if (!Array.isArray(raw)) return null;
            const rows = asRecordList(raw);
            if (rows.length === 0) {
              return (
                <div
                  key={key}
                  className="flex items-center justify-between rounded-xl border border-line bg-surface px-3 py-2 text-[11px]"
                >
                  <span className="font-semibold text-ink">{ARRAY_TITLES_FA[key]}</span>
                  <span className="text-ink-muted">موردی در این نسخه ثبت نشده است</span>
                </div>
              );
            }
            return <div key={key}>{renderKnownArrayTable(key, rows, cutoffDate)}</div>;
          })}

          {arrayExtras.map(([key, raw]) => {
            const arr = Array.isArray(raw) ? raw : [];
            if (arr.length === 0) {
              return (
                <div
                  key={key}
                  className="flex items-center justify-between rounded-xl border border-line bg-surface px-3 py-2 text-[11px]"
                >
                  <span className="font-semibold text-ink">{SCALAR_LABELS_FA[key] || key}</span>
                  <span className="text-ink-muted">موردی ثبت نشده است</span>
                </div>
              );
            }
            const objRows = asRecordList(arr);
            if (objRows.length > 0) {
              const cols = Array.from(
                new Set(objRows.flatMap((row) => Object.keys(row)))
              ).slice(0, 6);
              return (
                <div key={key} className="overflow-x-auto rounded-xl border border-line bg-surface">
                  <div className="border-b border-line bg-subtle/40 px-3 py-2 text-[11px] font-semibold text-ink">
                    {SCALAR_LABELS_FA[key] || key}
                  </div>
                  <table className="w-full text-start text-[11px]">
                    <thead className="border-b border-line bg-subtle/25 text-ink-muted">
                      <tr>
                        {cols.map((col) => (
                          <th key={col} className="px-2.5 py-2 text-start font-medium">
                            {SCALAR_LABELS_FA[col] || col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line-subtle">
                      {objRows.map((row, rIdx) => (
                        <tr key={rIdx} className="hover:bg-subtle/35">
                          {cols.map((col) => (
                            <td key={col} className="metric-num px-2.5 py-2 text-ink">
                              {formatPrimitiveValue(row[col])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              );
            }
            return (
              <div key={key} className="rounded-xl border border-line bg-surface p-2.5">
                <div className="mb-1.5 text-[11px] font-semibold text-ink">
                  {SCALAR_LABELS_FA[key] || key}
                </div>
                <ul className="list-disc space-y-1 ps-4 text-[11px] text-ink-secondary">
                  {arr.map((item, idx) => (
                    <li key={idx}>{formatPrimitiveValue(item)}</li>
                  ))}
                </ul>
              </div>
            );
          })}
        </section>
      )}

      {/* بخش ۲: شواهد و متن اسناد (باز به‌طور پیش‌فرض در صورت وجود سند) */}
      <section className="overflow-hidden rounded-xl border border-line bg-surface">
        <button
          type="button"
          onClick={() => setEvidenceOpen((v) => !v)}
          aria-expanded={evidenceOpen}
          className="flex w-full cursor-pointer items-center justify-between gap-2 px-3 py-2 text-start transition-colors hover:bg-subtle/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45"
        >
          <div className="flex flex-wrap items-center gap-2">
            <FileTextIcon className="h-3.5 w-3.5 text-ink-secondary" />
            <span className="text-[11.5px] font-bold text-ink">۲. شواهد و متن اسناد</span>
            <span className="metric-num inline-flex items-center rounded-full border border-line bg-subtle px-2 py-0.5 text-[10px] font-semibold text-ink-secondary">
              {formatPersianNumber(evidence.length)} سند
            </span>
            {conflictCount > 0 && (
              <span className="inline-flex items-center rounded-full border border-warn/25 bg-warn-bg px-2 py-0.5 text-[10px] font-semibold text-warn">
                {formatPersianNumber(conflictCount)} تعارض نسخه
              </span>
            )}
          </div>
          <ChevronDownIcon
            className={`h-4 w-4 text-ink-muted transition-transform duration-200 ${
              evidenceOpen ? "rotate-180" : ""
            }`}
          />
        </button>

        <div className="accordion-grid" data-open={evidenceOpen ? "true" : "false"}>
          <div className="accordion-inner">
            <div className="border-t border-line bg-subtle/30 p-2.5">
              {evidence.length === 0 ? (
                <p className="px-1 py-1 text-xs text-ink-muted">
                  شاهد سندی مستقیمی در پایگاه دانش برای این پرسش ثبت نشد.
                </p>
              ) : (
                <ul className="space-y-2">
                  {evidence.map((ev, idx) => (
                    <li
                      key={`${ev.file_name}-${ev.page_number}-${idx}`}
                      className="rounded-lg border border-line bg-surface p-2.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            dir="ltr"
                            className="ltr-island rounded-md border border-line bg-subtle px-1.5 py-0.5 font-mono text-[11px] font-medium text-ink"
                          >
                            {ev.file_name}
                          </span>
                          {ev.doc_version_label && (
                            <span className="rounded-md bg-brand-subtle px-1.5 py-0.5 text-[10px] font-medium text-ink-secondary">
                              {ev.doc_version_label}
                            </span>
                          )}
                          <span className="metric-num rounded-md border border-line px-1.5 py-0.5 text-[10px] font-medium text-ink-secondary">
                            صفحه {formatPersianNumber(ev.page_number)}
                          </span>
                          {ev.clause_or_section_ref && (
                            <span className="rounded-md border border-line-subtle bg-subtle/60 px-1.5 py-0.5 text-[10.5px] text-ink-secondary">
                              شماره بند / نامه: {ev.clause_or_section_ref}
                            </span>
                          )}
                        </div>
                        {ev.has_version_conflict && (
                          <span className="rounded-full border border-warn/25 bg-warn-bg px-2 py-0.5 text-[10px] font-semibold text-warn">
                            تعارض نسخه
                          </span>
                        )}
                      </div>
                      {ev.snippet && (
                        <blockquote className="mt-2 border-s-2 border-ai/45 ps-2.5 text-xs leading-6 text-ink-secondary">
                          {ev.snippet}
                        </blockquote>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* بخش ۳: تحلیل و پیش‌نویس */}
      <section className="space-y-2.5 rounded-xl border border-line bg-surface p-3">
        <div className="flex items-center gap-1.5 text-[11.5px] font-bold text-ink">
          <SparklesIcon className="h-3.5 w-3.5 text-ai" />
          <span>۳. تحلیل و پیش‌نویس</span>
        </div>

        <div className="fa-prose text-[13.5px] leading-[1.85] text-ink">
          <RichMarkdown content={summaryFa} />
        </div>

        {unverifiedItems.length > 0 && (
          <div
            role="status"
            className="flex items-start gap-2.5 rounded-xl border border-warn/25 bg-warn-bg px-3.5 py-2.5 text-xs text-warn"
          >
            <AlertTriangleIcon className="mt-0.5 h-4 w-4 shrink-0" />
            <div className="leading-6">
              <strong className="me-1.5 font-semibold">موارد تأییدنشده:</strong>
              <span>{unverifiedItems.join(" | ")}</span>
            </div>
          </div>
        )}

        <p className="rounded-lg border border-line-subtle bg-subtle/55 px-3 py-1.5 text-[11px] leading-5 text-ink-muted">
          «برداشت تحلیلی / پیش‌نویس جهت تأیید انسانی؛ بدون ارسال خودکار و فاقد اثر حقوقی قطعی.»
        </p>
      </section>
    </div>
  );
}
