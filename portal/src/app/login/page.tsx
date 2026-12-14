"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRightIcon,
  CubeIcon,
  EyeIcon,
  EyeOffIcon,
  LockIcon,
  SearchIcon,
  ShieldCheckIcon,
  SparklesIcon,
} from "@/components/Icons";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Badge, Button, Card, Input, StatusBanner } from "@/components/ui/Primitives";
import { type ApiError, apiFetch } from "@/lib/api-client";

interface LoginResponse {
  user_id: string;
  username: string;
  must_change_password: boolean;
  is_system_admin: boolean;
  active_project_id: string | null;
}

interface MeResponse {
  projects?: Array<{ project_code: string }>;
}

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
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
        return;
      }

      if (res.is_system_admin) {
        router.push("/admin");
        return;
      }

      const me = await apiFetch<MeResponse>("/api/v1/auth/me");
      const firstCode = me.projects?.[0]?.project_code;
      if (firstCode) {
        router.push(`/workspace/${firstCode}`);
      } else {
        setError("هیچ پروژه‌ای به حساب شما اختصاص نیافته است؛ با مدیر سیستم تماس بگیرید.");
      }
    } catch (err) {
      const apiErr = err as Partial<ApiError> | null;
      if (apiErr?.status === 401) {
        setError("نام کاربری یا رمز عبور نادرست است");
      } else if (apiErr?.status === 429) {
        setError("تعداد تلاش‌های ورود بیش از حد مجاز است؛ کمی صبر کنید");
      } else {
        setError("خطا در ارتباط با سرور احراز هویت");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-4 sm:px-6 sm:py-5">
        <Link
          href="/"
          className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-3 text-xs font-medium text-ink-secondary shadow-sm transition-colors hover:border-line-strong hover:bg-subtle hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45"
        >
          <ArrowRightIcon className="h-3.5 w-3.5 ltr:rotate-180" />
          <span>بازگشت به صفحه اصلی</span>
        </Link>

        <ThemeToggle />
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 items-center px-4 pb-10 pt-2 sm:px-6">
        <div className="grid w-full grid-cols-1 gap-6 lg:grid-cols-12 lg:items-stretch">
          {/* Start column: Login Card */}
          <section className="lg:col-span-5">
            <Card className="flex h-full flex-col justify-between p-6 sm:p-8">
              <div>
                <div className="mb-6 flex items-start justify-between gap-3">
                  <div>
                    <Badge tone="neutral" className="mb-3">
                      <LockIcon className="h-3 w-3" />
                      <span>نشست امن داخلی</span>
                    </Badge>
                    <h1 className="text-xl font-bold tracking-tight text-ink sm:text-2xl">
                      ورود به سامانه
                    </h1>
                    <p className="mt-1.5 text-xs leading-5 text-ink-secondary">
                      برای دسترسی به فضای کاری پروژه، مشخصات حساب کاربری خود را وارد کنید.
                    </p>
                  </div>
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-line bg-subtle text-ink">
                    <CubeIcon className="h-5 w-5" />
                  </span>
                </div>

                {error && (
                  <StatusBanner
                    tone="err"
                    message={error}
                    onDismiss={() => setError(null)}
                    className="mb-5"
                  />
                )}

                <form onSubmit={handleSubmit} className="space-y-4">
                  <div>
                    <label
                      htmlFor="login-username"
                      className="mb-1.5 block text-xs font-medium text-ink-secondary"
                    >
                      نام کاربری
                    </label>
                    <Input
                      id="login-username"
                      type="text"
                      required
                      autoComplete="username"
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      dir="ltr"
                      placeholder="username"
                      className="text-left"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="login-password"
                      className="mb-1.5 block text-xs font-medium text-ink-secondary"
                    >
                      رمز عبور
                    </label>
                    <div className="relative" dir="ltr">
                      <Input
                        id="login-password"
                        type={showPassword ? "text" : "password"}
                        required
                        autoComplete="current-password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="••••••••"
                        className="pe-10 text-left"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword((prev) => !prev)}
                        aria-label={showPassword ? "مخفی کردن رمز عبور" : "نمایش رمز عبور"}
                        aria-pressed={showPassword}
                        className="absolute inset-y-0 end-1.5 my-auto flex h-7 w-7 cursor-pointer items-center justify-center rounded-lg text-ink-muted transition-colors hover:bg-subtle hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45"
                      >
                        {showPassword ? (
                          <EyeOffIcon className="h-4 w-4" />
                        ) : (
                          <EyeIcon className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>

                  <div className="pt-1">
                    <Button
                      type="submit"
                      variant="primary"
                      size="lg"
                      loading={loading}
                      className="w-full"
                    >
                      {loading ? "در حال بررسی اعتبار..." : "ورود به حساب کاربری"}
                    </Button>
                  </div>
                </form>
              </div>

              <div className="mt-6 flex items-center justify-center gap-2 rounded-xl border border-line-subtle bg-subtle/60 px-3 py-2 text-xs font-medium text-ink-secondary">
                <ShieldCheckIcon className="h-4 w-4 shrink-0 text-teal" />
                <span>اتصال رمزنگاری‌شده در بستر ایزوله سازمانی</span>
              </div>
            </Card>
          </section>

          {/* End column: Architectural Showcase Panel */}
          <section className="relative flex flex-col justify-between overflow-hidden rounded-2xl border border-line bg-chrome p-6 shadow-card sm:p-8 lg:col-span-7">
            <div
              aria-hidden="true"
              className="bg-arch-grid pointer-events-none absolute inset-0 opacity-60 [mask-image:radial-gradient(ellipse_at_top_right,black_35%,transparent_80%)]"
            />

            <div className="relative">
              <div className="mb-4 flex items-center gap-2">
                <Badge tone="ai" dot>
                  <SparklesIcon className="h-3 w-3" />
                  <span>پلتفرم هوشمند BIM</span>
                </Badge>
                <Badge tone="teal">استقرار آفلاین</Badge>
              </div>

              <h2 className="text-xl font-bold tracking-tight text-ink sm:text-2xl">
                تصمیم‌گیری مهندسی با داده‌های یکپارچه و اسناد مستند
              </h2>
              <p className="fa-prose mt-2.5 max-w-xl text-xs text-ink-secondary sm:text-sm">
                تمامی گزارش‌های اجرایی، داده‌های زمان‌بندی و اسناد فنی هر پروژه در محیطی تفکیک‌شده
                با کنترل دسترسی دقیق نگهداری و تحلیل می‌شوند.
              </p>
            </div>

            <div className="relative mt-8 space-y-3">
              <div className="flex items-start gap-3.5 rounded-xl border border-line bg-surface/90 p-4 shadow-sm backdrop-blur-sm">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-ai/20 bg-ai-subtle text-ai">
                  <CubeIcon className="h-5 w-5" />
                </span>
                <div>
                  <h3 className="text-sm font-semibold text-ink">تحلیل زمان‌بندی و هزینه پروژه</h3>
                  <p className="mt-0.5 text-xs leading-5 text-ink-secondary">
                    پایش انحراف برنامه، شاخص‌های پیشرفت فیزیکی و برآورد مالی مبتنی بر مدل‌های BIM
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-3.5 rounded-xl border border-line bg-surface/90 p-4 shadow-sm backdrop-blur-sm">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-teal/20 bg-teal-bg text-teal">
                  <SearchIcon className="h-5 w-5" />
                </span>
                <div>
                  <h3 className="text-sm font-semibold text-ink">جستجوی هیبرید اسناد</h3>
                  <p className="mt-0.5 text-xs leading-5 text-ink-secondary">
                    بازیابی دقیق معنایی و واژگانی در مکاتبات، مشخصات فنی و صورت‌جلسات با ارجاع مستند
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-3.5 rounded-xl border border-line bg-surface/90 p-4 shadow-sm backdrop-blur-sm">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-ok/20 bg-ok-bg text-ok">
                  <ShieldCheckIcon className="h-5 w-5" />
                </span>
                <div>
                  <h3 className="text-sm font-semibold text-ink">امنیت ایزوله آفلاین</h3>
                  <p className="mt-0.5 text-xs leading-5 text-ink-secondary">
                    پردازش کامل در سرورهای داخلی بدون وابستگی به اینترنت و با قرنطینه داده‌های هر پروژه
                  </p>
                </div>
              </div>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
