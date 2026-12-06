"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";

interface ProviderItem {
  provider_code: string;
  display_name_fa: string;
  base_url: string;
  fast_model_name: string;
  primary_model_name: string;
  is_active: boolean;
  has_api_key: boolean;
}

export function AdminProvidersTab() {
  const [providers, setProviders] = useState<ProviderItem[]>([]);
  const [code, setCode] = useState("");
  const [nameFa, setNameFa] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");

  async function loadProviders() {
    try {
      const list = await apiFetch<ProviderItem[]>("/api/v1/admin/llm-providers");
      setProviders(list);
    } catch {
      setProviders([]);
    }
  }

  useEffect(() => {
    loadProviders();
  }, []);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/v1/admin/llm-providers", {
      method: "POST",
      body: JSON.stringify({
        provider_code: code,
        display_name_fa: nameFa,
        base_url: baseUrl,
        api_key: apiKey,
        fast_model_name: "qwen-14b",
        primary_model_name: "qwen-72b",
        is_active: true,
      }),
    });
    setApiKey("");
    await loadProviders();
  }

  async function handleActivate(pcode: string) {
    await apiFetch(`/api/v1/admin/llm-providers/${pcode}/activate`, { method: "PUT" });
    await loadProviders();
  }

  return (
    <div className="space-y-6">
      <form onSubmit={handleSave} className="grid grid-cols-1 gap-3 rounded-xl border bg-white p-4 md:grid-cols-2">
        <input
          placeholder="کد ارائه‌دهنده (مثلاً iran_llm)"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          required
          className="rounded-lg border px-3 py-2 text-sm"
        />
        <input
          placeholder="نام فارسی"
          value={nameFa}
          onChange={(e) => setNameFa(e.target.value)}
          required
          className="rounded-lg border px-3 py-2 text-sm"
        />
        <input
          placeholder="Base URL (https://.../v1)"
          value={baseUrl}
          onChange={(e) => setBaseUrl(e.target.value)}
          required
          dir="ltr"
          className="rounded-lg border px-3 py-2 text-sm text-left"
        />
        <input
          type="password"
          placeholder="کلید API جدید (هرگز بازخوانی نمی‌شود)"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          required
          dir="ltr"
          className="rounded-lg border px-3 py-2 text-sm text-left"
        />
        <button type="submit" className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white md:col-span-2">
          ذخیره رمزنگاری‌شده و فعال‌سازی
        </button>
      </form>

      <div className="space-y-2">
        {providers.map((p) => (
          <div key={p.provider_code} className="flex items-center justify-between rounded-xl border bg-white p-4">
            <div>
              <div className="font-bold text-slate-900">
                {p.display_name_fa} ({p.provider_code})
              </div>
              <div className="text-xs text-slate-500" dir="ltr">
                {p.base_url} | Fast: {p.fast_model_name} | Primary: {p.primary_model_name}
              </div>
            </div>
            <button
              type="button"
              onClick={() => handleActivate(p.provider_code)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                p.is_active ? "bg-emerald-600 text-white" : "border bg-slate-50 text-slate-700"
              }`}
            >
              {p.is_active ? "فعال جاری" : "فعال‌سازی"}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
