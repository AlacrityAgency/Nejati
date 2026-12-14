"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRightIcon,
  CheckCircleIcon,
  EyeIcon,
  EyeOffIcon,
  LockIcon,
} from "@/components/Icons";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Badge, Button, Card, Input, StatusBanner } from "@/components/ui/Primitives";
import { apiFetch } from "@/lib/api-client";

interface MeResponse {
  is_system_admin: boolean;
  projects?: Array<{ project_code: string }>;
}

function PasswordField({
  id,
  label,
  autoComplete,
  value,
  onChange,
  visible,
  onToggleVisibility,
}: {
  id: string;
  label: string;
  autoComplete: string;
  value: string;
  onChange: (value: string) => void;
  visible: boolean;
  onToggleVisibility: () => void;
}) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-xs font-medium text-ink-secondary">
        {label}
      </label>
      <div className="relative" dir="ltr">
        <Input
          id={id}
          type={visible ? "text" : "password"}
          required
          autoComplete={autoComplete}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="••••••••"
          className="pe-10 text-left"
        />
        <button
          type="button"
          onClick={onToggleVisibility}
          aria-label={visible ? `مخفی کردن ${label}` : `نمایش ${label}`}
          aria-pressed={visible}
          className="absolute inset-y-0 end-1.5 my-auto flex h-7 w-7 cursor-pointer items-center justify-center rounded-lg text-ink-muted transition-colors hover:bg-subtle hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45"
        >
          {visible ? <EyeOffIcon className="h-4 w-4" /> : <EyeIcon className="h-4 w-4" />}
        </button>
      </div>
    </div>
  );
}

export default function ChangePasswordPage() {
  const router = useRouter();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const hasMinLength = newPassword.length >= 8;
  const passwordsMatch = newPassword.length > 0 && newPassword === confirmPassword;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (newPassword.length < 8) {
      setError("رمز عبور جدید باید حداقل ۸ کاراکتر باشد.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("تکرار رمز عبور جدید مطابقت ندارد.");
      return;
    }

    setLoading(true);
    try {
      await apiFetch("/api/v1/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });

      const me = await apiFetch<MeResponse>("/api/v1/auth/me").catch(() => null);
      if (me?.is_system_admin) {
        router.push("/admin");
      } else {
        const firstCode = me?.projects?.[0]?.project_code || "proj_01";
        router.push(`/workspace/${firstCode}`);
      }
    } catch {
      setError("خطا در تغییر رمز عبور. رمز فعلی را بررسی کنید.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink">
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between px-4 py-4 sm:px-6 sm:py-5">
        <Link
          href="/login"
          className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-3 text-xs font-medium text-ink-secondary shadow-sm transition-colors hover:border-line-strong hover:bg-subtle hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45"
        >
          <ArrowRightIcon className="h-3.5 w-3.5 ltr:rotate-180" />
          <span>بازگشت به ورود</span>
        </Link>
        <ThemeToggle />
      </header>

      <main className="relative flex flex-1 items-center justify-center px-4 pb-12 pt-2">
        <div
          aria-hidden="true"
          className="bg-arch-grid pointer-events-none absolute inset-0 opacity-45 [mask-image:radial-gradient(ellipse_at_center,black_25%,transparent_75%)]"
        />

        <Card className="relative w-full max-w-md p-6 sm:p-8">
          <div className="mb-6 flex items-start gap-3.5">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-warn/25 bg-warn-bg text-warn">
              <LockIcon className="h-5 w-5" />
            </span>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-ink">تغییر رمز عبور</h1>
              <p className="mt-1 text-xs leading-5 text-ink-secondary">
                برای تکمیل ورود به سامانه، یک رمز عبور جدید و ایمن تعیین کنید.
              </p>
            </div>
          </div>

          {error && (
            <StatusBanner
              tone="err"
              message={error}
              onDismiss={() => setError(null)}
              className="mb-4"
            />
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <PasswordField
              id="cp-current"
              label="رمز عبور فعلی"
              autoComplete="current-password"
              value={currentPassword}
              onChange={setCurrentPassword}
              visible={showCurrent}
              onToggleVisibility={() => setShowCurrent((prev) => !prev)}
            />

            <PasswordField
              id="cp-new"
              label="رمز عبور جدید"
              autoComplete="new-password"
              value={newPassword}
              onChange={setNewPassword}
              visible={showNew}
              onToggleVisibility={() => setShowNew((prev) => !prev)}
            />

            <PasswordField
              id="cp-confirm"
              label="تکرار رمز عبور جدید"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={setConfirmPassword}
              visible={showConfirm}
              onToggleVisibility={() => setShowConfirm((prev) => !prev)}
            />

            <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line-subtle bg-subtle/60 p-2.5">
              <Badge tone={hasMinLength ? "ok" : "neutral"} dot={!hasMinLength}>
                {hasMinLength && <CheckCircleIcon className="h-3 w-3" />}
                <span>۱. حداقل ۸ کاراکتر</span>
              </Badge>
              <Badge tone={passwordsMatch ? "ok" : "neutral"} dot={!passwordsMatch}>
                {passwordsMatch && <CheckCircleIcon className="h-3 w-3" />}
                <span>۲. مطابقت رمز جدید و تکرار آن</span>
              </Badge>
            </div>

            <Button
              type="submit"
              variant="primary"
              size="lg"
              loading={loading}
              className="w-full"
            >
              {loading ? "در حال ثبت رمز جدید..." : "ثبت رمز جدید"}
            </Button>
          </form>
        </Card>
      </main>
    </div>
  );
}
