"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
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
  const [authChecked, setAuthChecked] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [fallbackProject, setFallbackProject] = useState("proj_01");

  useEffect(() => {
    apiFetch<{ is_system_admin?: boolean; projects?: Array<{ project_code: string }> }>("/api/v1/auth/me")
      .then((me) => {
        setIsAdmin(Boolean(me.is_system_admin));
        if (me.projects && me.projects.length > 0) {
          setFallbackProject(me.projects[0].project_code);
        }
        setAuthChecked(true);
      })
      .catch(() => {
        setIsAdmin(false);
        setAuthChecked(true);
      });
  }, []);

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
          </div>
        </div>
      </header>

      {!authChecked ? (
        <div className="p-8 text-center text-xs text-ink-secondary">در حال بررسی دسترسی...</div>
      ) : !isAdmin ? (
        <main className="mx-auto mt-16 max-w-md rounded-2xl border border-err/30 bg-surface p-6 text-center shadow-sm">
          <h2 className="text-base font-bold text-err">عدم دسترسی (۴۰۳)</h2>
          <p className="mt-2 text-xs text-ink-secondary">
            دسترسی به پنل مدیریت سامانه فقط برای مدیران سامانه مجاز است.
          </p>
          <Link
            href={`/workspace/${fallbackProject}`}
            className="mt-4 inline-block rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-brand-on"
          >
            بازگشت به فضای کاری
          </Link>
        </main>
      ) : (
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
      )}
    </div>
  );
}
