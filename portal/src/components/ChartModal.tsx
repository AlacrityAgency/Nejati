"use client";

import { useEffect, useId, useRef } from "react";
import { DownloadIcon, XIcon } from "./Icons";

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
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const pressedOutsideRef = useRef(false);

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

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      onClose={onClose}
      onPointerDown={handlePointerDown}
      onPointerUp={handlePointerUp}
      {...closedByProp}
      className="m-auto w-full max-w-4xl rounded-2xl border border-line bg-surface p-0 text-ink shadow-2xl"
    >
      <div className="flex items-center justify-between border-b border-line px-6 py-4">
        <h3 id={titleId} className="text-base font-bold text-ink">
          {title}
        </h3>
        <button
          type="button"
          onClick={() => dialogRef.current?.close()}
          aria-label="بستن"
          className="inline-flex items-center gap-1 rounded-lg border border-line bg-subtle px-2.5 py-1.5 text-xs font-medium text-ink-secondary transition-colors hover:text-ink"
        >
          <XIcon className="h-3.5 w-3.5" />
          <span>بستن</span>
        </button>
      </div>

      <div className="flex flex-col items-center justify-center gap-4 p-6">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={`/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=png`}
          alt={title}
          className="max-h-[60vh] w-auto rounded-xl border border-line bg-subtle"
        />

        <div className="flex w-full flex-wrap items-center justify-between gap-2 rounded-xl border border-line bg-subtle px-4 py-2 text-xs text-ink-secondary">
          <span>شناسنامه مرجع خروجی ذخیره شده</span>
          <span dir="ltr" className="font-mono">
            {projectCode} · {artifactId}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <a
            href={`/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=png`}
            className="inline-flex items-center gap-1.5 rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
          >
            <DownloadIcon className="h-4 w-4" />
            <span>دانلود PNG</span>
          </a>
          <a
            href={`/api/v1/projects/${projectCode}/artifacts/${artifactId}/download?type=xlsx`}
            className="inline-flex items-center gap-1.5 rounded-xl border border-line-strong bg-subtle px-4 py-2 text-xs font-semibold text-ink transition-colors hover:bg-elevated"
          >
            <DownloadIcon className="h-4 w-4 text-ok" />
            <span>دانلود Excel</span>
          </a>
        </div>
      </div>
    </dialog>
  );
}
