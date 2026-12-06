import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-4xl flex-col items-center justify-center p-8 text-center">
      <h1 className="mb-4 text-3xl font-bold text-slate-900">
        پورتال مهندسی ۴ بعدی و ۵ بعدی BIM
      </h1>
      <p className="mb-8 text-slate-600">
        محیط امن آفلاین برای گزارش‌های Power BI Report Server، دستیار هوشمند مهندسی و مدیریت ۱۰+ پروژه
      </p>
      <div className="flex flex-wrap justify-center gap-4">
        <Link
          href="/login"
          className="rounded-lg bg-blue-600 px-6 py-3 font-medium text-white hover:bg-blue-700"
        >
          ورود به سامانه
        </Link>
        <Link
          href="/workspace/proj_01"
          className="rounded-lg border border-slate-300 bg-white px-6 py-3 font-medium text-slate-800 hover:bg-slate-100"
        >
          فضای کاری پروژه ۰۱
        </Link>
        <Link
          href="/admin"
          className="rounded-lg border border-slate-300 bg-white px-6 py-3 font-medium text-slate-800 hover:bg-slate-100"
        >
          پنل مدیریت مرکزی
        </Link>
      </div>
    </main>
  );
}
