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
  UserIcon,
  WalletIcon,
} from "@/components/Icons";
import { LogoutButton } from "@/components/LogoutButton";
import { ThemeToggle } from "@/components/ThemeToggle";
import {
  Card,
  SegmentedControl,
  type SegmentedOption,
  Skeleton,
} from "@/components/ui/Primitives";

type TabKey = "iam" | "providers" | "finops" | "ops";

const ADMIN_TABS: Array<SegmentedOption<TabKey>> = [
  { value: "iam", label: "حساب‌ها", icon: <UserIcon className="h-3.5 w-3.5" /> },
  { value: "providers", label: "سرویس API", icon: <CpuIcon className="h-3.5 w-3.5" /> },
  { value: "finops", label: "بودجه و مصرف", icon: <WalletIcon className="h-3.5 w-3.5" /> },
  { value: "ops", label: "عملیات", icon: <ServerIcon className="h-3.5 w-3.5" /> },
];

export default function AdminPage() {
  const [tab, setTab] = useState<TabKey>("iam");
  const [authChecked, setAuthChecked] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [fallbackProject, setFallbackProject] = useState("proj_01");

  useEffect(() => {
    let active = true;
    apiFetch<{ is_system_admin?: boolean; projects?: Array<{ project_code: string }> }>(
      "/api/v1/auth/me"
    )
      .then((me) => {
        if (!active) return;
        setIsAdmin(Boolean(me.is_system_admin));
        if (me.projects && me.projects.length > 0) {
          setFallbackProject(me.projects[0].project_code);
        }
        setAuthChecked(true);
      })
      .catch(() => {
        if (!active) return;
        setIsAdmin(false);
        setAuthChecked(true);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-canvas">
      <header className="sticky top-0 z-30 border-b border-line bg-chrome/90 backdrop-blur-md">
        <div className="mx-auto flex h-[52px] max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-line bg-surface text-ink shadow-sm">
              <ShieldIcon className="h-3.5 w-3.5" />
            </span>
            <h1 className="text-sm font-bold text-ink">مدیریت سامانه</h1>
          </div>

          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link
              href={`/workspace/${fallbackProject}`}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 text-xs font-medium text-ink shadow-sm transition-colors hover:border-line-strong hover:bg-subtle"
            >
              <ArrowRightIcon className="h-3.5 w-3.5 rtl:rotate-180" />
              <span className="hidden sm:inline">فضای کاری</span>
            </Link>
            <LogoutButton />
          </div>
        </div>
      </header>

      {!authChecked ? (
        <main className="mx-auto max-w-6xl space-y-4 p-4 sm:p-6">
          <Skeleton className="h-11 w-full max-w-lg rounded-xl" />
          <Skeleton className="h-28 w-full rounded-2xl" />
          <Skeleton className="h-64 w-full rounded-2xl" />
        </main>
      ) : !isAdmin ? (
        <main className="mx-auto mt-14 max-w-md px-4">
          <Card className="border-err/30 p-6 text-center">
            <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-err-bg text-err">
              <ShieldIcon className="h-5 w-5" />
            </div>
            <h2 className="text-base font-bold text-err">عدم دسترسی (۴۰۳)</h2>
            <p className="mt-2 text-xs leading-6 text-ink-secondary">
              دسترسی به پنل مدیریت سامانه فقط برای مدیران سامانه مجاز است.
            </p>
            <div className="mt-5 flex justify-center">
              <Link
                href={`/workspace/${fallbackProject}`}
                className="inline-flex h-9 items-center gap-1.5 rounded-xl bg-brand px-4 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
              >
                <ArrowRightIcon className="h-3.5 w-3.5 rtl:rotate-180" />
                <span>بازگشت به فضای کاری</span>
              </Link>
            </div>
          </Card>
        </main>
      ) : (
        <main className="mx-auto max-w-6xl space-y-5 p-4 sm:p-6">
          <div className="overflow-x-auto pb-1">
            <SegmentedControl
              isTablist
              ariaLabel="بخش‌های مدیریت"
              options={ADMIN_TABS}
              value={tab}
              onChange={setTab}
              className="w-full min-w-[420px] sm:w-auto"
            />
          </div>

          <div role="tabpanel">
            {tab === "iam" && <AdminIamTab />}
            {tab === "providers" && <AdminProvidersTab />}
            {tab === "finops" && <AdminFinOpsTab />}
            {tab === "ops" && <AdminOpsTab />}
          </div>
        </main>
      )}
    </div>
  );
}
