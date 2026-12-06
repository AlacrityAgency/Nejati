import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "پورتال هوشمند BIM 4D/5D و اسناد پروژه",
  description: "سامانه جامع تحلیل زمان‌بندی، هزینه، تدارکات و اسناد پروژه‌های عمرانی",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fa" dir="rtl">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}
