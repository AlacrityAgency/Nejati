import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "پورتال هوشمند BIM و اسناد پروژه",
  description: "سامانه جامع تحلیل زمان‌بندی، هزینه، تدارکات و اسناد پروژه‌های عمرانی",
};

const themeInitScript = `try{var v=localStorage.getItem("color-scheme");var m=document.querySelector('meta[name="color-scheme"]');if(m)m.content=v||"light dark";var d=document.documentElement;var dark=v==="dark"||(v!=="light"&&window.matchMedia("(prefers-color-scheme: dark)").matches);if(v==="light"||v==="dark")d.dataset.theme=v;d.classList.toggle("dark",dark);}catch(e){}`;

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
      <body className="min-h-screen bg-canvas text-ink antialiased selection:bg-ai/20 selection:text-ink">
        {children}
      </body>
    </html>
  );
}
