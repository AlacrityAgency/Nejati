"use client";

import { useEffect, useId, useRef, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { BarChartIcon, DownloadIcon, EyeIcon, MaximizeIcon, MinimizeIcon, RefreshIcon, XIcon } from "./Icons";
import { InlineChatChart } from "./InlineChatChart";
import { Badge, Button, SegmentedControl, Skeleton } from "./ui/Primitives";

interface ArtifactMetadataResponse {
  artifact_id: string;
  artifact_type: string;
  title_fa: string;
  version_id?: string | null;
  applied_filters_json?: Record<string, unknown> | null;
  source_citations_json?: Array<string | Record<string, unknown>> | null;
  echarts_spec_json?: Record<string, unknown> | null;
  zero_token_cached?: boolean;
}

interface ChartModalProps {
  open: boolean;
  title: string;
  artifactId: string;
  projectCode: string;
  onClose: () => void;
}

function formatCitation(cit: string | Record<string, unknown>): string {
  if (typeof cit === "string") return cit;
  const parts: string[] = [];
  if (cit.file_name) parts.push(String(cit.file_name));
  if (cit.doc_version_label) parts.push(String(cit.doc_version_label));
  if (cit.page_number !== undefined) parts.push(`ص ${formatPersianNumber(Number(cit.page_number))}`);
  if (cit.clause_or_section_ref) parts.push(String(cit.clause_or_section_ref));
  return parts.join(" · ") || JSON.stringify(cit);
}

export function ChartModal({
  open,
  title,
  artifactId,
  projectCode,
  onClose,
}: ChartModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const pressedOutsideRef = useRef(false);

  const [imgLoading, setImgLoading] = useState(true);
  const [imgError, setImgError] = useState(false);
  const [zoomFull, setZoomFull] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const [meta, setMeta] = useState<ArtifactMetadataResponse | null>(null);
  const [viewMode, setViewMode] = useState<"interactive" | "png">("interactive");

  useEffect(() => {
    setImgLoading(true);
    setImgError(false);
    setZoomFull(false);
    setMeta(null);

    if (!open || !artifactId) return;
    let active = true;
    apiFetch<ArtifactMetadataResponse>(`/api/v1/projects/${projectCode}/artifacts/${artifactId}`)
      .then((res) => {
        if (!active) return;
        setMeta(res);
        setViewMode(res.echarts_spec_json ? "interactive" : "png");
      })
      .catch(() => {
        if (!active) return;
        setMeta(null);
        setViewMode("png");
      });
    return () => {
      active = false;
    };
  }, [open, artifactId, projectCode]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  if (!open) return null;

  function isOutsideDialog(e: React.PointerEvent<HTMLDialogElement>, dialog: HTMLDialogElement) {
    const r = dialog.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  }

  function handlePointerDown(e: React.PointerEvent<HTMLDialogElement>) {
    const dialog = dialogRef.current;
    if (!dialog || "closedBy" in HTMLDialogElement.prototype) return;
    pressedOutsideRef.current = isOutsideDialog(e, dialog);
  }

  function handlePointerUp(e: React.PointerEvent<HTMLDialogElement>) {
    const dialog = dialogRef.current;
    if (!dialog || "closedBy" in HTMLDialogElement.prototype) return;
    if (pressedOutsideRef.current && isOutsideDialog(e, dialog)) {
      dialog.close();
    }
    pressedOutsideRef.current = false;
  }

  const closedByProp = { closedby: "any" } as Record<string, string>;
  const pngUrl = `/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=png`;
  const xlsxUrl = `/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=xlsx`;

  const filterEntries = Object.entries(meta?.applied_filters_json || {});
  const citations = meta?.source_citations_json || [];

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      onClose={onClose}
      onPointerDown={handlePointerDown}
      onPointerUp={handlePointerUp}
      {...closedByProp}
      className="animate-modal-in m-auto w-[min(94vw,56rem)] rounded-2xl border border-line-strong bg-surface p-0 text-ink shadow-modal"
    >
      <div className="flex items-center justify-between gap-3 border-b border-line bg-chrome/60 px-5 py-3.5">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <h3 id={titleId} className="truncate text-sm font-bold text-ink sm:text-base">
            {meta?.title_fa || title || "نمودار تحلیلی پروژه"}
          </h3>
          <Badge tone="teal">بدون مصرف توکن</Badge>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {meta?.echarts_spec_json && (
            <SegmentedControl<"interactive" | "png">
              ariaLabel="نحوه نمایش نمودار"
              value={viewMode}
              onChange={setViewMode}
              options={[
                { value: "interactive", label: "نمودار تعاملی", icon: <BarChartIcon className="h-3.5 w-3.5" /> },
                { value: "png", label: "تصویر PNG", icon: <EyeIcon className="h-3.5 w-3.5" /> },
              ]}
            />
          )}
          {viewMode === "png" && (
            <Button
              size="xs"
              variant="secondary"
              disabled={imgError}
              onClick={() => setZoomFull((z) => !z)}
              icon={zoomFull ? <MinimizeIcon className="h-3.5 w-3.5" /> : <MaximizeIcon className="h-3.5 w-3.5" />}
            >
              {zoomFull ? "نمایش متناسب" : "بزرگ‌نمایی ۱۰۰٪"}
            </Button>
          )}
          <button
            type="button"
            onClick={() => dialogRef.current?.close()}
            aria-label="بستن"
            className="inline-flex h-7 cursor-pointer items-center gap-1 rounded-lg border border-line bg-surface px-2.5 text-xs font-medium text-ink-secondary transition-colors hover:bg-subtle hover:text-ink"
          >
            <XIcon className="h-3.5 w-3.5" />
            <span>بستن</span>
          </button>
        </div>
      </div>

      <div className="flex flex-col gap-4 p-5">
        {viewMode === "interactive" && meta?.echarts_spec_json ? (
          <InlineChatChart
            title={meta.title_fa || title || "نمودار تحلیلی پروژه"}
            subtitle={meta.version_id ? `نسخه: ${meta.version_id}` : undefined}
            option={meta.echarts_spec_json}
            height={380}
          />
        ) : (
          <div
            className={`relative flex min-h-[260px] w-full items-center justify-center rounded-xl border border-line bg-subtle/40 p-3 ${
              zoomFull ? "max-h-[65vh] overflow-auto items-start justify-start" : "overflow-hidden"
            }`}
          >
            {imgLoading && !imgError && (
              <div className="absolute inset-3 z-10 flex flex-col items-center justify-center gap-3 rounded-lg bg-surface/85 p-6">
                <Skeleton className="h-44 w-full rounded-xl" />
                <span className="text-xs text-ink-muted">در حال بارگذاری تصویر نمودار...</span>
              </div>
            )}

            {imgError ? (
              <div className="flex flex-col items-center justify-center gap-2.5 py-10 text-center">
                <p className="text-xs font-medium text-err">بارگذاری تصویر نمودار با خطا مواجه شد.</p>
                <Button
                  size="xs"
                  variant="secondary"
                  icon={<RefreshIcon className="h-3.5 w-3.5" />}
                  onClick={() => {
                    setImgError(false);
                    setImgLoading(true);
                    setRetryCount((c) => c + 1);
                  }}
                >
                  تلاش مجدد
                </Button>
              </div>
            ) : (
              /* eslint-disable-next-line @next/next/no-img-element */
              <img
                key={`${artifactId}-${retryCount}`}
                src={pngUrl}
                alt={title}
                onLoad={() => setImgLoading(false)}
                onError={() => {
                  setImgLoading(false);
                  setImgError(true);
                }}
                className={
                  zoomFull
                    ? "max-w-none rounded-lg border border-line bg-surface"
                    : "max-h-[60vh] w-auto max-w-full rounded-lg border border-line bg-surface object-contain"
                }
              />
            )}
          </div>
        )}

        {/* شناسنامه، نسخه، فیلترهای اعمال‌شده و منابع استناد */}
        <div className="space-y-2 rounded-xl border border-line bg-subtle/50 px-3.5 py-2.5 text-xs text-ink-secondary">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-ink">شناسنامه خروجی ذخیره‌شده</span>
              {meta?.version_id && (
                <Badge tone="teal">
                  نسخه: <span className="ltr-island font-mono">{meta.version_id}</span>
                </Badge>
              )}
            </div>
            <span dir="ltr" className="ltr-island font-mono text-[11px]">
              {projectCode} · {artifactId}
            </span>
          </div>

          {filterEntries.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 border-t border-line-subtle pt-2 text-[11px]">
              <span className="font-medium text-ink-muted">فیلترهای اعمال‌شده:</span>
              {filterEntries.map(([k, v]) => (
                <span
                  key={k}
                  className="rounded-md border border-line bg-surface px-2 py-0.5 text-ink-secondary"
                >
                  <span className="ltr-island font-mono">{k}</span>:{" "}
                  {typeof v === "object" ? JSON.stringify(v) : String(v ?? "—")}
                </span>
              ))}
            </div>
          )}

          {citations.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 border-t border-line-subtle pt-2 text-[11px]">
              <span className="font-medium text-ink-muted">منابع استناد:</span>
              {citations.map((cit, idx) => (
                <span
                  key={idx}
                  className="rounded-md border border-line bg-surface px-2 py-0.5 text-ink-secondary"
                >
                  {formatCitation(cit)}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2.5">
          <a
            href={xlsxUrl}
            className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-line-strong bg-surface px-4 text-xs font-semibold text-ink shadow-sm transition-colors hover:bg-subtle"
          >
            <DownloadIcon className="h-4 w-4 text-ok" />
            <span>دانلود اکسل (XLSX)</span>
          </a>
          <a
            href={pngUrl}
            className="inline-flex h-9 items-center gap-1.5 rounded-xl bg-brand px-4 text-xs font-semibold text-brand-on shadow-sm transition-colors hover:bg-brand-hover"
          >
            <DownloadIcon className="h-4 w-4" />
            <span>دانلود تصویر (PNG)</span>
          </a>
        </div>
      </div>
    </dialog>
  );
}
