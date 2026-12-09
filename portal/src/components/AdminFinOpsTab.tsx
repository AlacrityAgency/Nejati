"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { DownloadIcon, WalletIcon } from "./Icons";

interface FinOpsItem {
  project_id: string;
  period_key: string;
  cap_micros: number;
  spent_micros_settled: number;
  held_unknown_micros: number;
  held_unknown_count: number;
  settled_provider_input_tokens: number;
  estimated_baseline_in_local: number;
  input_reduction_pct: number;
  cost_reduction_pct: number;
  calls_zero_token_artifact_open: number;
  hard_stop_reached: boolean;
}

export function AdminFinOpsTab() {
  const [items, setItems] = useState<FinOpsItem[]>([]);
  const [projectId, setProjectId] = useState("00000000-0000-0000-0000-000000000101");
  const [periodKey, setPeriodKey] = useState("1405-09");
  const [capMicros, setCapMicros] = useState("1000000");
  const [budgetMsg, setBudgetMsg] = useState<string | null>(null);

  function loadSummary() {
    apiFetch<{ items: FinOpsItem[] }>("/api/v1/admin/finops/summary")
      .then((res) => setItems(res.items || []))
      .catch(() => setItems([]));
  }

  useEffect(() => {
    loadSummary();
  }, []);

  async function handleUpdateBudget(e: React.FormEvent) {
    e.preventDefault();
    setBudgetMsg(null);
    try {
      await apiFetch("/api/v1/admin/finops/budget", {
        method: "PUT",
        body: JSON.stringify({
          project_id: projectId,
          period_key: periodKey,
          cap_micros: Number(capMicros) || 0,
        }),
      });
      setBudgetMsg("سقف بودجه پروژه با موفقیت ذخیره شد.");
      loadSummary();
    } catch {
      setBudgetMsg("خطا در ذخیره سقف بودجه.");
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-surface p-4 shadow-sm">
        <div className="flex items-center gap-2">
          <WalletIcon className="h-4 w-4 text-brand" />
          <h2 className="text-sm font-bold text-ink">گزارش بودجه و مصرف توکن</h2>
        </div>

        <div className="flex gap-2">
          <a
            href="/api/v1/admin/finops/export?format=xlsx"
            className="inline-flex items-center gap-1.5 rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
          >
            <DownloadIcon className="h-3.5 w-3.5" />
            <span>خروجی Excel</span>
          </a>
          <a
            href="/api/v1/admin/finops/export?format=csv"
            className="inline-flex items-center gap-1.5 rounded-xl border border-line-strong bg-subtle px-3.5 py-2 text-xs font-semibold text-ink transition-colors hover:bg-elevated"
          >
            <DownloadIcon className="h-3.5 w-3.5" />
            <span>خروجی CSV</span>
          </a>
        </div>
      </div>

      <form
        onSubmit={handleUpdateBudget}
        className="flex flex-wrap items-end gap-3 rounded-2xl border border-line bg-surface p-4 shadow-sm"
      >
        <div>
          <label htmlFor="finops-pid" className="mb-1 block text-xs font-medium text-ink-secondary">
            شناسه پروژه
          </label>
          <input
            id="finops-pid"
            type="text"
            dir="ltr"
            required
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="w-32 rounded-xl border border-line-strong bg-subtle px-3 py-1.5 text-left text-xs text-ink outline-none focus:border-brand"
          />
        </div>
        <div>
          <label htmlFor="finops-period" className="mb-1 block text-xs font-medium text-ink-secondary">
            دوره
          </label>
          <input
            id="finops-period"
            type="text"
            dir="ltr"
            required
            value={periodKey}
            onChange={(e) => setPeriodKey(e.target.value)}
            className="w-28 rounded-xl border border-line-strong bg-subtle px-3 py-1.5 text-left text-xs text-ink outline-none focus:border-brand"
          />
        </div>
        <div>
          <label htmlFor="finops-cap" className="mb-1 block text-xs font-medium text-ink-secondary">
            سقف بودجه (میکرو)
          </label>
          <input
            id="finops-cap"
            type="number"
            min={0}
            dir="ltr"
            required
            value={capMicros}
            onChange={(e) => setCapMicros(e.target.value)}
            className="w-40 rounded-xl border border-line-strong bg-subtle px-3 py-1.5 text-left text-xs text-ink outline-none focus:border-brand"
          />
        </div>
        <button
          type="submit"
          className="rounded-xl bg-brand px-4 py-1.5 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
        >
          تنظیم سقف بودجه
        </button>
        {budgetMsg && <span className="text-xs font-medium text-teal">{budgetMsg}</span>}
      </form>

      <div className="overflow-x-auto rounded-2xl border border-line bg-surface shadow-sm">
        <table className="w-full text-start text-xs">
          <thead className="border-b border-line bg-subtle font-bold text-ink-secondary">
            <tr>
              <th className="px-4 py-3 text-start">پروژه / دوره</th>
              <th className="px-4 py-3 text-start">مصرف قطعی</th>
              <th className="px-4 py-3 text-start">برآورد مبنا</th>
              <th className="px-4 py-3 text-start">رزرو نامعلوم</th>
              <th className="px-4 py-3 text-start">کاهش توکن</th>
              <th className="px-4 py-3 text-start">بازخوانی ۰-توکن</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {items.map((it) => (
              <tr key={`${it.project_id}-${it.period_key}`} className="transition-colors hover:bg-subtle">
                <td className="px-4 py-3 font-mono text-brand" dir="ltr">
                  {it.project_id} ({it.period_key})
                </td>
                <td className="px-4 py-3 tabular-nums text-ink">
                  {formatPersianNumber(it.spent_micros_settled)}
                </td>
                <td className="px-4 py-3 tabular-nums text-ink-secondary">
                  {formatPersianNumber(it.estimated_baseline_in_local)}
                </td>
                <td className="px-4 py-3 tabular-nums text-warn">
                  {formatPersianNumber(it.held_unknown_micros)} ({formatPersianNumber(it.held_unknown_count)})
                </td>
                <td className="px-4 py-3 font-bold tabular-nums text-ok">
                  {formatPersianNumber(it.input_reduction_pct)}٪
                </td>
                <td className="px-4 py-3 tabular-nums text-ink">
                  {formatPersianNumber(it.calls_zero_token_artifact_open)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
