"use client";

import { useEffect, useRef, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";
import { AlertTriangleIcon, CheckCircleIcon, SpinnerIcon, XIcon } from "../Icons";

/* ============================================================================
   Shared UI Primitives — Codex Hairlines + Claude Tactile Polish
   ============================================================================ */

export type ButtonVariant = "primary" | "ai" | "secondary" | "ghost" | "danger" | "success";
export type ButtonSize = "xs" | "sm" | "md" | "lg";

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "bg-brand text-brand-on border border-transparent hover:bg-brand-hover shadow-sm",
  ai: "bg-ai text-ai-on border border-transparent hover:bg-ai-hover shadow-sm",
  secondary:
    "bg-surface text-ink border border-line hover:border-line-strong hover:bg-subtle shadow-sm",
  ghost:
    "bg-transparent text-ink-secondary border border-transparent hover:bg-subtle hover:text-ink",
  danger:
    "bg-err text-err-on border border-transparent hover:opacity-90 shadow-sm",
  success:
    "bg-ok text-ok-on border border-transparent hover:opacity-90 shadow-sm",
};

const BUTTON_SIZES: Record<ButtonSize, string> = {
  xs: "h-7 px-2.5 text-xs gap-1.5 rounded-lg",
  sm: "h-8 px-3 text-xs gap-1.5 rounded-lg",
  md: "h-9 px-4 text-sm gap-2 rounded-xl",
  lg: "h-11 px-5 text-sm gap-2 rounded-xl",
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  icon?: ReactNode;
}

export function Button({
  variant = "secondary",
  size = "md",
  loading = false,
  icon,
  children,
  className = "",
  disabled,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex cursor-pointer items-center justify-center font-medium transition-all duration-150 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45 focus-visible:ring-offset-2 focus-visible:ring-offset-canvas ${BUTTON_VARIANTS[variant]} ${BUTTON_SIZES[size]} ${className}`}
      {...props}
    >
      {loading ? <SpinnerIcon className="h-3.5 w-3.5 shrink-0" /> : icon ? <span className="shrink-0">{icon}</span> : null}
      {children}
    </button>
  );
}

export type BadgeTone = "neutral" | "brand" | "ai" | "ok" | "warn" | "err" | "info" | "teal";

const BADGE_TONES: Record<BadgeTone, string> = {
  neutral: "bg-subtle text-ink-secondary border-line",
  brand: "bg-brand-subtle text-ink border-line",
  ai: "bg-ai-subtle text-ai border-ai/20",
  ok: "bg-ok-bg text-ok border-ok/20",
  warn: "bg-warn-bg text-warn border-warn/20",
  err: "bg-err-bg text-err border-err/20",
  info: "bg-info-bg text-info border-info/20",
  teal: "bg-teal-bg text-teal border-teal/20",
};

export function Badge({
  tone = "neutral",
  dot = false,
  pulse = false,
  children,
  className = "",
}: {
  tone?: BadgeTone;
  dot?: boolean;
  pulse?: boolean;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium leading-5 ${BADGE_TONES[tone]} ${className}`}
    >
      {dot && (
        <span
          className={`h-1.5 w-1.5 rounded-full bg-current ${pulse ? "status-dot-live" : ""}`}
        />
      )}
      {children}
    </span>
  );
}

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`rounded-2xl border border-line bg-surface shadow-card ${className}`}
    >
      {children}
    </div>
  );
}

const INPUT_BASE =
  "w-full rounded-xl border border-line bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-muted transition-all duration-150 hover:border-line-strong focus:border-ai focus:outline-none focus:ring-2 focus:ring-ai/20 disabled:cursor-not-allowed disabled:opacity-55";

export function Input({ className = "", ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`${INPUT_BASE} ${className}`} {...props} />;
}

export function Select({ className = "", children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={`${INPUT_BASE} cursor-pointer ${className}`} {...props}>
      {children}
    </select>
  );
}

export function Textarea({ className = "", ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={`${INPUT_BASE} ${className}`} {...props} />;
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div aria-hidden="true" className={`skeleton-shimmer rounded-lg ${className}`} />;
}

export function StatusBanner({
  tone = "info",
  message,
  onDismiss,
  className = "",
}: {
  tone?: "ok" | "warn" | "err" | "info";
  message: string;
  onDismiss?: () => void;
  className?: string;
}) {
  const toneStyles: Record<string, string> = {
    ok: "border-ok/25 bg-ok-bg text-ok",
    warn: "border-warn/25 bg-warn-bg text-warn",
    err: "border-err/25 bg-err-bg text-err",
    info: "border-info/25 bg-info-bg text-info",
  };
  const Icon = tone === "ok" ? CheckCircleIcon : AlertTriangleIcon;

  return (
    <div
      role={tone === "err" ? "alert" : "status"}
      className={`animate-fade-up flex items-center justify-between gap-3 rounded-xl border px-3.5 py-2.5 text-xs font-medium ${toneStyles[tone]} ${className}`}
    >
      <div className="flex items-center gap-2">
        <Icon className="h-4 w-4 shrink-0" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="بستن پیام"
          className="cursor-pointer rounded-md p-1 opacity-75 transition-opacity hover:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-current"
        >
          <XIcon className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  className = "",
}: {
  icon?: ReactNode;
  title: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`flex flex-col items-center justify-center rounded-2xl border border-dashed border-line-strong bg-subtle/40 px-6 py-10 text-center ${className}`}
    >
      {icon && (
        <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl border border-line bg-surface text-ink-muted shadow-sm">
          {icon}
        </div>
      )}
      <p className="text-sm font-semibold text-ink">{title}</p>
      {description && <p className="mt-1 max-w-sm text-xs leading-6 text-ink-muted">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export interface SegmentedOption<T extends string> {
  value: T;
  label: string;
  icon?: ReactNode;
}

export function SegmentedControl<T extends string>({
  options,
  value,
  onChange,
  ariaLabel,
  isTablist = false,
  className = "",
}: {
  options: Array<SegmentedOption<T>>;
  value: T;
  onChange: (value: T) => void;
  ariaLabel?: string;
  isTablist?: boolean;
  className?: string;
}) {
  const activeIdx = Math.max(0, options.findIndex((o) => o.value === value));

  return (
    <div
      role={isTablist ? "tablist" : "group"}
      aria-label={ariaLabel}
      className={`relative inline-grid rounded-xl border border-line bg-subtle p-1 ${className}`}
      style={{ gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` }}
    >
      <span
        aria-hidden="true"
        className="pointer-events-none absolute bottom-1 top-1 rounded-lg border border-line bg-surface shadow-sm transition-transform duration-200"
        style={{
          insetInlineStart: "4px",
          width: `calc((100% - 8px) / ${options.length})`,
          transform: `translateX(calc(${activeIdx} * 100% * var(--dir-sign, -1)))`,
          transitionTimingFunction: "var(--ease-out)",
        }}
      />
      {options.map((opt) => {
        const active = opt.value === value;
        return (
          <button
            key={opt.value}
            type="button"
            role={isTablist ? "tab" : undefined}
            aria-selected={isTablist ? active : undefined}
            aria-pressed={!isTablist ? active : undefined}
            onClick={() => onChange(opt.value)}
            className={`relative z-10 inline-flex cursor-pointer items-center justify-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-medium transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45 ${
              active ? "text-ink" : "text-ink-muted hover:text-ink"
            }`}
          >
            {opt.icon && <span className="shrink-0">{opt.icon}</span>}
            <span>{opt.label}</span>
          </button>
        );
      })}
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "تایید",
  cancelLabel = "انصراف",
  tone = "danger",
  loading = false,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: "danger" | "success" | "primary";
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      onClose={onCancel}
      onClick={(e) => {
        if (e.target === dialogRef.current) onCancel();
      }}
      className="m-auto w-[min(92vw,420px)] rounded-2xl border border-line-strong bg-surface p-0 text-ink shadow-modal"
    >
      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <span
              className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
                tone === "danger"
                  ? "bg-err-bg text-err"
                  : tone === "success"
                  ? "bg-ok-bg text-ok"
                  : "bg-brand-subtle text-ink"
              }`}
            >
              {tone === "success" ? (
                <CheckCircleIcon className="h-4.5 w-4.5" />
              ) : (
                <AlertTriangleIcon className="h-4.5 w-4.5" />
              )}
            </span>
            <h3 className="text-sm font-bold text-ink">{title}</h3>
          </div>
          <button
            type="button"
            onClick={onCancel}
            aria-label="بستن"
            className="cursor-pointer rounded-lg p-1.5 text-ink-muted transition-colors hover:bg-subtle hover:text-ink"
          >
            <XIcon className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-3 text-xs leading-6 text-ink-secondary">{description}</p>

        <div className="mt-5 flex items-center justify-end gap-2">
          <Button variant="secondary" size="sm" onClick={onCancel} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button
            variant={tone === "danger" ? "danger" : tone === "success" ? "success" : "primary"}
            size="sm"
            loading={loading}
            onClick={onConfirm}
          >
            {confirmLabel}
          </Button>
        </div>
      </div>
    </dialog>
  );
}
