"use client";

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
      <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
        هیچ خطای اعتبارسنجی در فایل‌های این نسخه یافت نشد.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-red-200 bg-white">
      <table className="w-full text-right text-sm">
        <thead className="bg-red-50 text-xs font-bold text-red-900">
          <tr>
            <th className="px-4 py-2.5">نام فایل</th>
            <th className="px-4 py-2.5">شیت</th>
            <th className="px-4 py-2.5">ردیف</th>
            <th className="px-4 py-2.5">ستون</th>
            <th className="px-4 py-2.5">شرح خطا</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {errors.map((err, idx) => (
            <tr key={idx} className="hover:bg-slate-50">
              <td className="px-4 py-2 font-mono text-xs">{err.file_name}</td>
              <td className="px-4 py-2 text-xs">{err.sheet_name}</td>
              <td className="px-4 py-2 text-xs">{err.row_number}</td>
              <td className="px-4 py-2 font-mono text-xs">{err.column_name}</td>
              <td className="px-4 py-2 text-xs text-red-700">{err.message_fa}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
