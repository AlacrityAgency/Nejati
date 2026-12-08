"use client";

import { useState } from "react";
import Link from "next/link";
import { AdminFinOpsTab } from "@/components/AdminFinOpsTab";
import { AdminIamTab } from "@/components/AdminIamTab";
import { AdminOpsTab } from "@/components/AdminOpsTab";
import { AdminProvidersTab } from "@/components/AdminProvidersTab";
import {
  ArrowRightIcon,
  CpuIcon,
  ServerIcon,
  ShieldIcon,
  WalletIcon,
} from "@/components/Icons";
import { ThemeToggle } from "@/components/ThemeToggle";
import { LogoutButton } from "@/components/LogoutButton";

type TabKey = "iam" | "providers" | "finops" | "ops";

export default function AdminPage() {
  const [tab, setTab] = useState<TabKey>("iam");

  const tabs: Array<{ key: TabKey; label: string; icon: React.ReactNode }> = [
    { key: "iam", label: "حساب‌ها", icon: <ShieldIcon className="h-4 w-4" /> },
    { key: "providers", label: "سرویس API", icon: <CpuIcon className="h-4 w-4" /> },
    { key: "finops", label: "بودجه و مصرف", icon: <WalletIcon className="h-4 w-4" /> },
    { key: "ops", label: "عملیات", icon: <ServerIcon className="h-4 w-4" /> },
  ];

  return (
    <div className="min-h-screen bg-canvas">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-subtle text-brand">
              <ShieldIcon className="h-4 w-4" />
            </span>
            <h1 className="text-sm font-bold text-ink sm:text-base">مدیریت سامانه</h1>
          </div>

          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link
              href="/workspace/proj_01"
              className="inline-flex items-center gap-1.5 rounded-lg border border-line-strong bg-subtle px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-elevated"
            >
              <ArrowRightIcon className="h-3.5 w-3.5" />
              <span>فضای کاری</span>
            </Link>
            <LogoutButton />
            <button
              type="button"
              onClick={async () => {
                await fetch("/api/v1/auth/logout", { method: "POST", credentials: "include" }).catch(() => {});
                window.location.href = "/login";
              }}
              className="rounded-lg border border-err/30 bg-err-bg px-3 py-1.5 text-xs font-semibold text-err transition-colors hover:opacity-90"
            >
              خروج
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
        <nav
          aria-label="بخش‌های مدیریت"
          className="flex flex-wrap gap-2 rounded-2xl border border-line bg-surface p-2 shadow-sm"
        >
          {tabs.map((t) => {
            const active = tab === t.key;
            return (
              <button
                key={t.key}
                type="button"
                onClick={() => setTab(t.key)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition-colors sm:text-sm ${
                  active
                    ? "bg-brand text-brand-on"
                    : "bg-subtle text-ink-secondary hover:bg-elevated hover:text-ink"
                }`}
              >
                {t.icon}
                <span>{t.label}</span>
              </button>
            );
          })}
        </nav>

        {tab === "iam" && <AdminIamTab />}
        {tab === "providers" && <AdminProvidersTab />}
        {tab === "finops" && <AdminFinOpsTab />}
        {tab === "ops" && <AdminOpsTab />}
      </main>
    </div>
  );
}
