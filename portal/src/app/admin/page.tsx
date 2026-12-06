"use client";

import { useState } from "react";
import Link from "next/link";
import { AdminFinOpsTab } from "@/components/AdminFinOpsTab";
import { AdminIamTab } from "@/components/AdminIamTab";
import { AdminOpsTab } from "@/components/AdminOpsTab";
import { AdminProvidersTab } from "@/components/AdminProvidersTab";

type TabKey = "iam" | "providers" | "finops" | "ops";

export default function AdminPage() {
  const [tab, setTab] = useState<TabKey>("iam");

  const tabs: Array<{ key: TabKey; label: string }> = [
    { key: "iam", label: "مدیریت حساب‌ها (IAM)" },
    { key: "providers", label: "تنظیمات API ایرانی" },
    { key: "finops", label: "بودجه و FinOps" },
    { key: "ops", label: "عملیات وب و عیب‌یابی" },
  ];

  return (
    <main className="mx-auto max-w-6xl space-y-6 p-6">
      <div className="flex items-center justify-between border-b pb-4">
        <h1 className="text-2xl font-bold text-slate-900">پنل مدیریت مرکزی سامانه</h1>
        <Link
          href="/workspace/proj_01"
          className="rounded-lg border bg-white px-4 py-2 text-sm font-medium hover:bg-slate-50"
        >
          ورود به فضای کاری پروژه
        </Link>
      </div>

      <div className="flex flex-wrap gap-2 border-b pb-3">
        {tabs.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => setTab(t.key)}
            className={`rounded-lg px-4 py-2 text-sm font-medium ${
              tab === t.key ? "bg-blue-600 text-white" : "bg-white text-slate-700 hover:bg-slate-100"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "iam" && <AdminIamTab />}
      {tab === "providers" && <AdminProvidersTab />}
      {tab === "finops" && <AdminFinOpsTab />}
      {tab === "ops" && <AdminOpsTab />}
    </main>
  );
}
