"use client";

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

export function StructuredAnswerCard({ answer }: { answer: StructuredAnswer }) {
  return (
    <div className="space-y-3 text-sm">
      {/* ۱. عدد محاسبه‌شده */}
      <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-3">
        <div className="mb-1 font-bold text-blue-900">۱. عدد محاسبه‌شده (منبع: PostgreSQL)</div>
        <pre className="overflow-x-auto text-xs text-slate-800" dir="ltr">
          {JSON.stringify(answer.calculated_numbers, null, 2)}
        </pre>
      </div>

      {/* ۲. شاهد و نقل‌قول سندی */}
      <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-3">
        <div className="mb-1 font-bold text-emerald-900">۲. شاهد و نقل‌قول سندی</div>
        {answer.document_evidence.length === 0 ? (
          <p className="text-xs text-slate-600">شاهد سندی مستقیمی یافت نشد.</p>
        ) : (
          <ul className="space-y-2">
            {answer.document_evidence.map((ev, idx) => (
              <li key={idx} className="rounded-lg bg-white p-2 text-xs shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 font-semibold text-slate-800">
                  <span>
                    {ev.file_name} ({ev.doc_version_label}) — صفحه {ev.page_number}
                    {ev.clause_or_section_ref ? ` | ${ev.clause_or_section_ref}` : ""}
                  </span>
                  {ev.has_version_conflict && (
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-800">
                      هشدار تعارض نسخه
                    </span>
                  )}
                </div>
                <p className="mt-1 text-slate-600">{ev.snippet}</p>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* ۳. برداشت تحلیلی / موارد تأیید نشده */}
      <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-3">
        <div className="mb-1 font-bold text-amber-900">۳. برداشت تحلیلی و موارد تأیید نشده</div>
        <p className="whitespace-pre-wrap text-slate-800">
          {answer.analytical_summary_or_draft.summary_fa}
        </p>
        {answer.analytical_summary_or_draft.unverified_items.length > 0 && (
          <div className="mt-2 rounded bg-red-50 p-2 text-xs text-red-800">
            <strong>تأیید نشده:</strong>{" "}
            {answer.analytical_summary_or_draft.unverified_items.join(" | ")}
          </div>
        )}
      </div>
    </div>
  );
}
