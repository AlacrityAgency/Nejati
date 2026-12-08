import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "پورتال هوشمند BIM 4D/5D و اسناد پروژه",
  description: "سامانه جامع تحلیل زمان‌بندی، هزینه، تدارکات و اسناد پروژه‌های عمرانی",
};

const themeInitScript = `try{var v=localStorage.getItem("color-scheme");var m=document.querySelector('meta[name="color-scheme"]');if(m)m.content=v||"light dark";if(v==="light"||v==="dark")document.documentElement.dataset.theme=v;}catch(e){}`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fa" dir="rtl" suppressHydrationWarning>
      <head>
        <meta name="color-scheme" content="light dark" />
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="min-h-screen bg-canvas text-ink antialiased selection:bg-brand/20 selection:text-ink">
        {children}
      </body>
    </html>
  );
}
