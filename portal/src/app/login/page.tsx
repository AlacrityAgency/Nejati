"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { CubeIcon, ShieldIcon, SparklesIcon, LockIcon } from "@/components/Icons";
import { ThemeToggle } from "@/components/ThemeToggle";
import { apiFetch } from "@/lib/api-client";

interface LoginResponse {
  user_id: string;
  username: string;
  must_change_password: boolean;
  is_system_admin: boolean;
  active_project_id: string | null;
}

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<LoginResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      if (res.must_change_password) {
        router.push("/change-password");
      } else if (res.is_system_admin) {
        router.push("/admin");
      } else {
        const me = await apiFetch<{ projects: Array<{ project_code: string }> }>("/api/v1/auth/me").catch(
          () => ({ projects: [] })
        );
        const firstCode = me.projects?.[0]?.project_code || "proj_01";
        router.push(`/workspace/${firstCode}`);
      }
    } catch {
      setError("نام کاربری یا رمز عبور نامعتبر است.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center bg-canvas p-4 sm:p-8">
      <div className="absolute end-4 top-4 sm:end-6 sm:top-6">
        <ThemeToggle />
      </div>

      <div className="grid w-full max-w-4xl grid-cols-1 gap-8 lg:grid-cols-12 lg:items-center">
        {/* معرفی کوتاه تجاری */}
        <section className="space-y-5 lg:col-span-6">
          <div className="inline-flex items-center gap-2 rounded-lg bg-brand-subtle px-3 py-1.5 text-xs font-semibold text-brand">
            <CubeIcon className="h-4 w-4" />
            <span>پورتال مهندسی ۴D و ۵D</span>
          </div>
          <h1 className="text-2xl font-bold text-ink sm:text-3xl">
            پورتال هوشمند BIM و اسناد پروژه
          </h1>
          <p className="text-sm leading-relaxed text-ink-secondary">
            تحلیل زمان‌بندی، هزینه، تدارکات و اسناد پروژه‌ها در محیط ایزوله و امن
          </p>

          <div className="space-y-3 pt-2">
            <div className="flex items-start gap-3 rounded-xl border border-line bg-surface p-3.5">
              <CubeIcon className="mt-0.5 h-5 w-5 shrink-0 text-brand" />
              <div>
                <div className="text-sm font-semibold text-ink">گزارش‌های تعاملی پروژه</div>
                <div className="text-xs text-ink-secondary">مشاهده مستقیم مدل‌ها و شاخص‌های مالی</div>
              </div>
            </div>
            <div className="flex items-start gap-3 rounded-xl border border-line bg-surface p-3.5">
              <SparklesIcon className="mt-0.5 h-5 w-5 shrink-0 text-teal" />
              <div>
                <div className="text-sm font-semibold text-ink">دستیار هوشمند اسناد</div>
                <div className="text-xs text-ink-secondary">پاسخ مستند همراه با نمودار و جدول</div>
              </div>
            </div>
            <div className="flex items-start gap-3 rounded-xl border border-line bg-surface p-3.5">
              <ShieldIcon className="mt-0.5 h-5 w-5 shrink-0 text-ok" />
              <div>
                <div className="text-sm font-semibold text-ink">قرنطینه داده‌های پروژه</div>
                <div className="text-xs text-ink-secondary">تفکیک کامل دسترسی‌ها و نسخه‌ها</div>
              </div>
            </div>
          </div>
        </section>

        {/* فرم ورود */}
        <section className="rounded-2xl border border-line bg-surface p-6 shadow-sm sm:p-8 lg:col-span-6">
          <div className="mb-6 flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold text-ink">ورود به سامانه</h2>
              <p className="mt-1 text-xs text-ink-secondary">اطلاعات حساب کاربری خود را وارد کنید</p>
            </div>
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-subtle text-brand">
              <LockIcon className="h-5 w-5" />
            </span>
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
              <label htmlFor="login-username" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                نام کاربری
              </label>
              <input
                id="login-username"
                type="text"
                required
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                dir="ltr"
                className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink outline-none transition-colors focus:border-brand"
              />
            </div>
            <div>
              <label htmlFor="login-password" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                رمز عبور
              </label>
              <input
                id="login-password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                dir="ltr"
                className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink outline-none transition-colors focus:border-brand"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-brand py-2.5 text-sm font-semibold text-brand-on transition-colors hover:bg-brand-hover disabled:opacity-50"
            >
              {loading ? "در حال بررسی..." : "ورود"}
            </button>
          </form>

          <div className="mt-5 flex items-center justify-center gap-1.5 rounded-xl bg-teal-bg px-3 py-2 text-xs font-medium text-teal">
            <ShieldIcon className="h-3.5 w-3.5" />
            <span>اتصال امن داخلی</span>
          </div>
        </section>
      </div>
    </main>
  );
}
