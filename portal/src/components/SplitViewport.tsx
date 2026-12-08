"use client";

import { ReactNode, useState } from "react";
import { PanelRightCloseIcon, PanelRightOpenIcon, SparklesIcon } from "./Icons";

interface SplitViewportProps {
  primaryReport: ReactNode;
  assistantPanel: ReactNode;
}

export function SplitViewport({ primaryReport, assistantPanel }: SplitViewportProps) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="relative flex min-h-[calc(100dvh-4rem)] flex-col gap-3 p-3 lg:h-[calc(100dvh-4rem)] lg:flex-row">
      {/* ۱/۳ راست در RTL: دستیار هوشمند (جمع‌شونده) */}
      {!collapsed && (
        <aside className="h-[520px] w-full shrink-0 lg:h-full lg:w-[400px] xl:w-[440px]">
          {assistantPanel}
        </aside>
      )}

      {/* دستگیره میانی جمع/باز کردن پنل دستیار در دسکتاپ */}
      {!collapsed && (
        <div className="hidden lg:flex lg:flex-col lg:items-center lg:justify-center lg:py-4">
          <div className="w-px flex-1 bg-line" />
          <button
            type="button"
            onClick={() => setCollapsed(true)}
            aria-label="جمع کردن پنل دستیار"
            title="جمع کردن پنل دستیار"
            className="my-2 flex h-16 w-6 flex-col items-center justify-center gap-1.5 rounded-full border border-line-strong bg-surface text-ink-secondary shadow-sm transition-colors hover:border-brand hover:text-brand"
          >
            <PanelRightCloseIcon className="h-3.5 w-3.5" />
            <span className="h-1 w-1 rounded-full bg-current opacity-50" />
            <span className="h-1 w-1 rounded-full bg-current opacity-50" />
          </button>
          <div className="w-px flex-1 bg-line" />
        </div>
      )}

      {/* ۲/۳ چپ در RTL (یا ۱۰۰٪ هنگام جمع شدن): بوم گزارش Power BI */}
      <section className="relative min-h-[460px] flex-1 min-w-0 lg:h-full">
        {collapsed && (
          <button
            type="button"
            onClick={() => setCollapsed(false)}
            aria-label="باز کردن پنل دستیار"
            className="fixed bottom-5 start-5 z-30 inline-flex items-center gap-2 rounded-full border border-brand/30 bg-brand px-4 py-2.5 text-xs font-semibold text-brand-on shadow-lg transition-colors hover:bg-brand-hover"
          >
            <PanelRightOpenIcon className="h-4 w-4" />
            <SparklesIcon className="h-3.5 w-3.5" />
            <span>دستیار هوشمند</span>
          </button>
        )}
        {primaryReport}
      </section>
    </div>
  );
}
