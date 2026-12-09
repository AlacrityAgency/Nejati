"use client";

import { formatPersianNumber } from "@/lib/rtl-helpers";
import { AlertTriangleIcon, CheckCircleIcon, FileTextIcon } from "./Icons";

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

const METRIC_LABELS_FA: Record<string, string> = {
  version_id: "نسخه فعال",
  cutoff_date_jalali: "تاریخ برش",
  delayed_4d_activities: "فعالیت‌های دارای تاخیر ۴D",
  procurement_chain: "زنجیره تامین",
  cost_5d_summary: "خلاصه هزینه ۵D",
  cashflow_str_summary: "جریان نقدینگی هفتگی (CASH FLOW-STR)",
  project_code: "کد پروژه",
  query: "پرسش",
};

function formatMetricValue(val: unknown): string {
  if (typeof val === "number") return formatPersianNumber(val);
  if (typeof val === "boolean") return val ? "بله" : "خیر";
  if (Array.isArray(val)) return val.length === 0 ? "موردی ثبت نشده" : `${formatPersianNumber(val.length)} مورد`;
  if (val === null || val === undefined || val === "") return "—";
  return String(val);
}

export function StructuredAnswerCard({ answer }: { answer: StructuredAnswer }) {
  const metricEntries = Object.entries(answer.calculated_numbers || {});

  return (
    <div className="space-y-2.5 text-xs">
      {/* ۱. اعداد محاسبه‌شده */}
      <div className="rounded-xl border border-brand/25 bg-brand-subtle p-3">
        <div className="mb-2 flex items-center gap-1.5 font-bold text-brand">
          <CheckCircleIcon className="h-3.5 w-3.5" />
          <span>اعداد محاسبه‌شده</span>
        </div>
        {metricEntries.length === 0 ? (
          <p className="text-ink-secondary">شاخص عددی ثبت نشده است.</p>
        ) : (
          <div className="grid grid-cols-2 gap-2">
            {metricEntries.map(([key, val]) => (
              <div
                key={key}
                className="flex flex-col rounded-lg border border-line bg-surface px-2.5 py-1.5"
              >
                <span className="truncate text-[11px] text-ink-secondary">
                  {METRIC_LABELS_FA[key] || key}
                </span>
                <span className="mt-0.5 font-semibold text-ink tabular-nums">
                  {formatMetricValue(val)}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* ۲. شواهد سندی */}
      <div className="rounded-xl border border-ok/25 bg-ok-bg p-3">
        <div className="mb-2 flex items-center gap-1.5 font-bold text-ok">
          <FileTextIcon className="h-3.5 w-3.5" />
          <span>شواهد سندی</span>
        </div>
        {answer.document_evidence.length === 0 ? (
          <p className="text-ink-secondary">شاهد سندی مستقیمی یافت نشد.</p>
        ) : (
          <ul className="space-y-2">
            {answer.document_evidence.map((ev, idx) => (
              <li key={idx} className="rounded-lg border border-line bg-surface p-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 font-semibold text-ink">
                  <span>
                    {ev.file_name} ({ev.doc_version_label}) — صفحه {formatPersianNumber(ev.page_number)}
                    {ev.clause_or_section_ref ? ` | ${ev.clause_or_section_ref}` : ""}
                  </span>
                  {ev.has_version_conflict && (
                    <span className="rounded-full bg-warn-bg px-2 py-0.5 text-[11px] font-bold text-warn">
                      تعارض نسخه
                    </span>
                  )}
                </div>
                <p className="mt-1 leading-relaxed text-ink-secondary">{ev.snippet}</p>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* ۳. جمع‌بندی تحلیلی و موارد تأیید نشده */}
      <div className="rounded-xl border border-warn/25 bg-warn-bg p-3">
        <div className="mb-1.5 flex items-center gap-1.5 font-bold text-warn">
          <AlertTriangleIcon className="h-3.5 w-3.5" />
          <span>جمع‌بندی</span>
        </div>
        <p className="whitespace-pre-wrap leading-relaxed text-ink">
          {answer.analytical_summary_or_draft.summary_fa}
        </p>
        {answer.analytical_summary_or_draft.unverified_items.length > 0 && (
          <div className="mt-2 rounded-lg border border-err/30 bg-err-bg p-2 text-err">
            <strong className="me-1">تأیید نشده:</strong>
            {answer.analytical_summary_or_draft.unverified_items.join(" | ")}
          </div>
        )}
      </div>
    </div>
  );
}
