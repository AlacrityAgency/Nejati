"use client";

import { ReactNode } from "react";

interface SplitViewportProps {
  primaryReport: ReactNode;
  assistantPanel: ReactNode;
}

export function SplitViewport({ primaryReport, assistantPanel }: SplitViewportProps) {
  return (
    <div className="grid h-[calc(100vh-4rem)] grid-cols-1 gap-3 p-3 lg:grid-cols-12">
      {/* ۲/۳ (۶۶٪) برای گزارش Power BI */}
      <section className="h-full min-h-[420px] lg:col-span-8">{primaryReport}</section>
      {/* ۱/۳ (۳۴٪) برای دستیار فارسی */}
      <aside className="h-full min-h-[420px] lg:col-span-4">{assistantPanel}</aside>
    </div>
  );
}
