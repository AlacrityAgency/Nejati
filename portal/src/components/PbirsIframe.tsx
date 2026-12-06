"use client";

interface PbirsIframeProps {
  projectCode: string;
  mockMode?: boolean;
}

export function PbirsIframe({ projectCode, mockMode = false }: PbirsIframeProps) {
  if (mockMode) {
    return (
      <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-6 text-center">
        <span className="mb-2 rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
          MOCK_PBI_MODE
        </span>
        <h2 className="text-lg font-bold text-slate-800">
          شبیه‌ساز گزارش Power BI Report Server — {projectCode}
        </h2>
        <p className="mt-2 max-w-md text-sm text-slate-500">
          در محیط تولید ویندوز، این قاب به آدرس{" "}
          <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
            /reports/{projectCode}/MainReport?rs:embed=true
          </code>{" "}
          با احراز هویت یکپارچه Edge Auth متصل می‌شود.
        </p>
      </div>
    );
  }

  return (
    <iframe
      title={`گزارش Power BI پروژه ${projectCode}`}
      src={`/reports/${projectCode}/MainReport?rs:embed=true`}
      className="h-full w-full rounded-xl border border-slate-200 bg-white"
    />
  );
}
