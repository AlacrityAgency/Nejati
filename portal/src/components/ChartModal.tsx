"use client";

interface ChartModalProps {
  open: boolean;
  title: string;
  artifactId: string;
  projectCode: string;
  onClose: () => void;
}

export function ChartModal({
  open,
  title,
  artifactId,
  projectCode,
  onClose,
}: ChartModalProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
      <div className="w-full max-w-4xl rounded-2xl bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between border-b pb-3">
          <h3 className="text-lg font-bold text-slate-900">{title}</h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-slate-100 px-3 py-1 text-sm text-slate-700 hover:bg-slate-200"
          >
            بستن
          </button>
        </div>
        <div className="flex flex-col items-center justify-center gap-4">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={`/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=png`}
            alt={title}
            className="max-h-[65vh] w-auto rounded-lg border"
          />
          <div className="flex gap-3">
            <a
              href={`/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=png`}
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700"
            >
              دانلود PNG (۰ توکن)
            </a>
            <a
              href={`/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=xlsx`}
              className="rounded-lg bg-emerald-600 px-4 py-2 text-sm text-white hover:bg-emerald-700"
            >
              دانلود Excel سه‌شیتی (۰ توکن)
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
