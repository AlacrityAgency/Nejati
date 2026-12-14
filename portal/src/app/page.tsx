import Link from "next/link";
import {
  ArrowRightIcon,
  CubeIcon,
  DatabaseIcon,
  LockIcon,
  ShieldCheckIcon,
  SparklesIcon,
  UserIcon,
} from "@/components/Icons";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Badge } from "@/components/ui/Primitives";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink">
      <header className="sticky top-0 z-20 border-b border-line bg-chrome/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand text-brand-on shadow-sm">
              <CubeIcon className="h-5 w-5" />
            </span>
            <div className="flex items-center gap-2.5">
              <span className="text-sm font-bold tracking-tight text-ink sm:text-base">
                پورتال هوشمند BIM
              </span>
              <Badge tone="teal" dot className="hidden sm:inline-flex">
                نسخه آفلاین امن
              </Badge>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <Link
              href="/login"
              className="hidden h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-3 text-xs font-medium text-ink shadow-sm transition-colors hover:border-line-strong hover:bg-subtle sm:inline-flex"
            >
              <span>ورود به سامانه</span>
            </Link>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="relative flex flex-1 flex-col justify-center overflow-hidden">
        <div
          aria-hidden="true"
          className="bg-arch-grid pointer-events-none absolute inset-0 opacity-55 [mask-image:radial-gradient(ellipse_at_center,black_30%,transparent_78%)]"
        />

        <div className="relative mx-auto flex w-full max-w-5xl flex-col items-center px-4 py-14 text-center sm:px-6 sm:py-20">
          <div className="animate-fade-up mb-5">
            <Badge tone="ai" dot>
              <SparklesIcon className="h-3 w-3" />
              <span>هوش مصنوعی اسناد + کنترل پروژه</span>
            </Badge>
          </div>

          <h1 className="animate-fade-up max-w-3xl text-3xl font-bold tracking-tight text-ink sm:text-4xl lg:text-[2.65rem] lg:leading-[1.3]">
            تحلیل یکپارچه مدل‌های BIM، برنامه زمان‌بندی و اسناد فنی پروژه
          </h1>

          <p className="fa-prose animate-fade-up mt-4 max-w-2xl text-sm text-ink-secondary sm:text-base">
            پلتفرم ایزوله مهندسی برای رصد شاخص‌های زمان‌بندی و هزینه، جستجوی هیبرید در اسناد
            فارسی پروژه و دسترسی کنترل‌شده مبتنی بر نقش در بستر شبکه داخلی.
          </p>

          <div className="mt-12 grid w-full grid-cols-1 gap-4 text-start md:grid-cols-3">
            <Link
              href="/login"
              className="group flex flex-col justify-between rounded-2xl border border-line bg-surface p-6 shadow-card transition-all duration-200 hover:-translate-y-0.5 hover:border-line-strong hover:shadow-popover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/50"
            >
              <div>
                <div className="mb-5 flex items-center justify-between">
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand text-brand-on shadow-sm">
                    <UserIcon className="h-5 w-5" />
                  </span>
                  <Badge tone="brand">شروع نشست</Badge>
                </div>
                <h2 className="text-base font-bold text-ink">ورود به سامانه</h2>
                <p className="fa-prose mt-1.5 text-xs text-ink-secondary">
                  احراز هویت امن کاربران، تغییر رمز الزامی و هدایت خودکار به کارتابل مجاز
                </p>
              </div>
              <div className="mt-6 flex items-center justify-between border-t border-line-subtle pt-4 text-xs font-semibold text-ink">
                <span>ورود با حساب کاربری</span>
                <ArrowRightIcon className="h-4 w-4 text-ink-muted transition-transform duration-150 group-hover:ltr:translate-x-0.5 group-hover:rtl:-translate-x-0.5 rtl:rotate-180 group-hover:text-ink" />
              </div>
            </Link>

            <Link
              href="/workspace/proj_01"
              className="group flex flex-col justify-between rounded-2xl border border-line bg-surface p-6 shadow-card transition-all duration-200 hover:-translate-y-0.5 hover:border-line-strong hover:shadow-popover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/50"
            >
              <div>
                <div className="mb-5 flex items-center justify-between">
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-ai/20 bg-ai-subtle text-ai">
                    <CubeIcon className="h-5 w-5" />
                  </span>
                  <span className="ltr-island rounded-full border border-line bg-subtle px-2.5 py-0.5 font-mono text-[11px] font-medium text-ink-secondary">
                    proj_01
                  </span>
                </div>
                <h2 className="text-base font-bold text-ink">فضای کاری پروژه</h2>
                <p className="fa-prose mt-1.5 text-xs text-ink-secondary">
                  داشبورد گزارش‌های تعاملی و دستیار هوشمند پرسش و پاسخ مستند
                </p>
              </div>
              <div className="mt-6 flex items-center justify-between border-t border-line-subtle pt-4 text-xs font-semibold text-ai">
                <span>مشاهده فضای کاری</span>
                <ArrowRightIcon className="h-4 w-4 transition-transform duration-150 group-hover:ltr:translate-x-0.5 group-hover:rtl:-translate-x-0.5 rtl:rotate-180" />
              </div>
            </Link>

            <Link
              href="/admin"
              className="group flex flex-col justify-between rounded-2xl border border-line bg-surface p-6 shadow-card transition-all duration-200 hover:-translate-y-0.5 hover:border-line-strong hover:shadow-popover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/50"
            >
              <div>
                <div className="mb-5 flex items-center justify-between">
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-teal/20 bg-teal-bg text-teal">
                    <ShieldCheckIcon className="h-5 w-5" />
                  </span>
                  <Badge tone="teal">راهبری سیستم</Badge>
                </div>
                <h2 className="text-base font-bold text-ink">مدیریت سامانه</h2>
                <p className="fa-prose mt-1.5 text-xs text-ink-secondary">
                  مدیریت حساب‌ها، سطح دسترسی RBAC پروژه‌ها، بودجه توکن و گزارش عملیات
                </p>
              </div>
              <div className="mt-6 flex items-center justify-between border-t border-line-subtle pt-4 text-xs font-semibold text-ink">
                <span>ورود به پنل مدیریت</span>
                <ArrowRightIcon className="h-4 w-4 text-ink-muted transition-transform duration-150 group-hover:ltr:translate-x-0.5 group-hover:rtl:-translate-x-0.5 rtl:rotate-180 group-hover:text-ink" />
              </div>
            </Link>
          </div>
        </div>
      </main>

      <footer className="border-t border-line bg-chrome/70">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4 text-xs text-ink-secondary sm:px-6">
          <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
            <span className="inline-flex items-center gap-1.5">
              <LockIcon className="h-3.5 w-3.5 text-teal" />
              <span>امنیت ایزوله آفلاین (Air-Gapped)</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheckIcon className="h-3.5 w-3.5 text-ink-muted" />
              <span>تفکیک دسترسی RBAC پروژه‌ها</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <DatabaseIcon className="h-3.5 w-3.5 text-ai" />
              <span>بازیابی هیبرید اسناد فارسی (Hybrid RAG)</span>
            </span>
          </div>
          <span className="text-[11px] text-ink-muted">پورتال مهندسی و کنترل پروژه BIM</span>
        </div>
      </footer>
    </div>
  );
}
