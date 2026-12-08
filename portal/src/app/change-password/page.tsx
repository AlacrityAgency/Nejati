"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { LockIcon } from "@/components/Icons";
import { ThemeToggle } from "@/components/ThemeToggle";
import { apiFetch } from "@/lib/api-client";

export default function ChangePasswordPage() {
  const router = useRouter();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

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
    try {
      await apiFetch("/api/v1/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      router.push("/workspace/proj_01");
    } catch {
      setError("خطا در تغییر رمز عبور. رمز فعلی را بررسی کنید.");
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center bg-canvas p-4">
      <div className="absolute end-4 top-4 sm:end-6 sm:top-6">
        <ThemeToggle />
      </div>

      <div className="w-full max-w-md rounded-2xl border border-line bg-surface p-6 shadow-sm sm:p-8">
        <div className="mb-5 flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-warn-bg text-warn">
            <LockIcon className="h-5 w-5" />
          </span>
          <div>
            <h1 className="text-lg font-bold text-ink">تغییر رمز عبور</h1>
            <p className="text-xs text-ink-secondary">برای ورود به سامانه، رمز جدید تعیین کنید</p>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="mb-4 rounded-xl border border-err/30 bg-err-bg p-3 text-xs font-medium text-err"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="cp-current" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              رمز عبور فعلی
            </label>
            <input
              id="cp-current"
              type="password"
              required
              autoComplete="current-password"
              dir="ltr"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink outline-none transition-colors focus:border-brand"
            />
          </div>
          <div>
            <label htmlFor="cp-new" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              رمز عبور جدید
            </label>
            <input
              id="cp-new"
              type="password"
              required
              autoComplete="new-password"
              dir="ltr"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink outline-none transition-colors focus:border-brand"
            />
          </div>
          <div>
            <label htmlFor="cp-confirm" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              تکرار رمز عبور جدید
            </label>
            <input
              id="cp-confirm"
              type="password"
              required
              autoComplete="new-password"
              dir="ltr"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink outline-none transition-colors focus:border-brand"
            />
          </div>
          <button
            type="submit"
            className="w-full rounded-xl bg-brand py-2.5 text-sm font-semibold text-brand-on transition-colors hover:bg-brand-hover"
          >
            ثبت رمز جدید
          </button>
        </form>
      </div>
    </main>
  );
}
