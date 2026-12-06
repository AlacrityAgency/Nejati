"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";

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

  useEffect(() => {
    apiFetch<{ items: FinOpsItem[] }>("/api/v1/admin/finops/summary")
      .then((res) => setItems(res.items || []))
      .catch(() => setItems([]));
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-bold text-slate-900">داشبورد FinOps و کاهش مصرف توکن Flux</h2>
        <div className="flex gap-2">
          <a
            href="/api/v1/admin/finops/export?format=xlsx"
            className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs text-white"
          >
            خروجی Excel
          </a>
          <a
            href="/api/v1/admin/finops/export?format=csv"
            className="rounded-lg border bg-white px-3 py-1.5 text-xs text-slate-800"
          >
            خروجی CSV
          </a>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border bg-white">
        <table className="w-full text-right text-xs">
          <thead className="bg-slate-50 font-bold">
            <tr>
              <th className="px-3 py-2.5">پروژه / دوره</th>
              <th className="px-3 py-2.5">مصرف قطعی - رسید API (میکرو)</th>
              <th className="px-3 py-2.5">برآوردی - tiktoken کالیبره‌شده (مبنا)</th>
              <th className="px-3 py-2.5">رزرو نامعلوم شبکه (HELD_UNKNOWN)</th>
              <th className="px-3 py-2.5">کاهش توکن ورودی (%)</th>
              <th className="px-3 py-2.5">بازخوانی ۰-توکن</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {items.map((it) => (
              <tr key={`${it.project_id}-${it.period_key}`}>
                <td className="px-3 py-2 font-mono">
                  {it.project_id} ({it.period_key})
                </td>
                <td className="px-3 py-2">{formatPersianNumber(it.spent_micros_settled)}</td>
                <td className="px-3 py-2">{formatPersianNumber(it.estimated_baseline_in_local)}</td>
                <td className="px-3 py-2 text-amber-700">
                  {formatPersianNumber(it.held_unknown_micros)} ({it.held_unknown_count} مورد)
                </td>
                <td className="px-3 py-2 font-bold text-emerald-700">{it.input_reduction_pct}%</td>
                <td className="px-3 py-2">{formatPersianNumber(it.calls_zero_token_artifact_open)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
