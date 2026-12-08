"use client";

import { formatPersianNumber } from "@/lib/rtl-helpers";
import { CheckCircleIcon } from "./Icons";

export interface IngestionErrorRow {
  file_name: string;
  sheet_name: string;
  row_number: number;
  column_name: string;
  message_fa: string;
}

export function IngestionErrorsTable({ errors }: { errors: IngestionErrorRow[] }) {
  if (errors.length === 0) {
    return (
      <div className="flex items-center gap-2 rounded-xl border border-ok/30 bg-ok-bg p-3.5 text-xs font-medium text-ok">
        <CheckCircleIcon className="h-4 w-4 shrink-0" />
        <span>هیچ خطای اعتبارسنجی در این نسخه یافت نشد.</span>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-err/30 bg-surface">
      <table className="w-full text-start text-xs">
        <thead className="bg-err-bg font-bold text-err">
          <tr>
            <th className="px-4 py-2.5 text-start">فایل</th>
            <th className="px-4 py-2.5 text-start">شیت</th>
            <th className="px-4 py-2.5 text-start">ردیف</th>
            <th className="px-4 py-2.5 text-start">ستون</th>
            <th className="px-4 py-2.5 text-start">شرح خطا</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {errors.map((err, idx) => (
            <tr key={idx} className="transition-colors hover:bg-subtle">
              <td className="px-4 py-2.5 font-mono text-brand" dir="ltr">
                {err.file_name}
              </td>
              <td className="px-4 py-2.5 font-mono text-ink-secondary" dir="ltr">
                {err.sheet_name}
              </td>
              <td className="px-4 py-2.5 text-ink tabular-nums">
                {formatPersianNumber(err.row_number)}
              </td>
              <td className="px-4 py-2.5 font-mono text-ink-secondary" dir="ltr">
                {err.column_name}
              </td>
              <td className="px-4 py-2.5 text-err">{err.message_fa}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
