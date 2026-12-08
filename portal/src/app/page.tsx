import Link from "next/link";
import { CubeIcon, ShieldIcon, SparklesIcon, UserIcon } from "@/components/Icons";
import { ThemeToggle } from "@/components/ThemeToggle";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-subtle text-brand">
              <CubeIcon className="h-5 w-5" />
            </span>
            <span className="text-base font-bold text-ink">پورتال BIM</span>
          </div>
          <ThemeToggle />
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col items-center justify-center px-4 py-12 text-center">
        <div className="mb-4 inline-flex items-center gap-1.5 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-teal">
          <SparklesIcon className="h-3.5 w-3.5" />
          <span>تحلیل یکپارچه ۴D و ۵D</span>
        </div>

        <h1 className="mb-3 text-3xl font-bold tracking-tight text-ink sm:text-4xl">
          پورتال مهندسی و کنترل پروژه BIM
        </h1>
        <p className="mb-10 max-w-xl text-sm leading-relaxed text-ink-secondary sm:text-base">
          داشبورد گزارش‌های تعاملی، دستیار هوشمند اسناد و مدیریت ایزوله پروژه‌ها
        </p>

        <div className="grid w-full grid-cols-1 gap-4 sm:grid-cols-3">
          <Link
            href="/login"
            className="group flex flex-col items-center gap-3 rounded-2xl border border-brand/20 bg-brand p-6 text-brand-on shadow-sm transition-colors hover:bg-brand-hover"
          >
            <UserIcon className="h-6 w-6" />
            <span className="text-base font-semibold">ورود به سامانه</span>
            <span className="text-xs opacity-85">احراز هویت کاربران</span>
          </Link>

          <Link
            href="/workspace/proj_01"
            className="flex flex-col items-center gap-3 rounded-2xl border border-line bg-surface p-6 text-ink shadow-sm transition-colors hover:border-line-strong hover:bg-subtle"
          >
            <CubeIcon className="h-6 w-6 text-brand" />
            <span className="text-base font-semibold">فضای کاری پروژه</span>
            <span className="text-xs text-ink-secondary" dir="ltr">
              proj_01
            </span>
          </Link>

          <Link
            href="/admin"
            className="flex flex-col items-center gap-3 rounded-2xl border border-line bg-surface p-6 text-ink shadow-sm transition-colors hover:border-line-strong hover:bg-subtle"
          >
            <ShieldIcon className="h-6 w-6 text-teal" />
            <span className="text-base font-semibold">مدیریت سامانه</span>
            <span className="text-xs text-ink-secondary">حساب‌ها، بودجه و عملیات</span>
          </Link>
        </div>
      </main>
    </div>
  );
}
