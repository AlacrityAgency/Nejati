"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { CheckCircleIcon, CpuIcon } from "./Icons";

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
    <div className="space-y-5">
      <form
        onSubmit={handleSave}
        className="grid grid-cols-1 gap-3.5 rounded-2xl border border-line bg-surface p-5 shadow-sm md:grid-cols-2"
      >
        <div>
          <label htmlFor="prov-code" className="mb-1 block text-xs font-medium text-ink-secondary">
            کد سرویس
          </label>
          <input
            id="prov-code"
            name="provider_code"
            placeholder="مثلاً: avalai"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            required
            dir="ltr"
            className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink placeholder:text-ink-muted outline-none focus:border-brand"
          />
        </div>
        <div>
          <label htmlFor="prov-name" className="mb-1 block text-xs font-medium text-ink-secondary">
            نام نمایشی
          </label>
          <input
            id="prov-name"
            name="display_name_fa"
            placeholder="نام سرویس‌دهنده"
            value={nameFa}
            onChange={(e) => setNameFa(e.target.value)}
            required
            className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted outline-none focus:border-brand"
          />
        </div>
        <div>
          <label htmlFor="prov-url" className="mb-1 block text-xs font-medium text-ink-secondary">
            آدرس پایه (`Base URL`)
          </label>
          <input
            id="prov-url"
            name="base_url"
            placeholder="https://api.example.ir/v1"
            value={baseUrl}
            onChange={(e) => setBaseUrl(e.target.value)}
            required
            dir="ltr"
            className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink placeholder:text-ink-muted outline-none focus:border-brand"
          />
        </div>
        <div>
          <label htmlFor="prov-key" className="mb-1 block text-xs font-medium text-ink-secondary">
            کلید API
          </label>
          <input
            id="prov-key"
            name="api_key"
            type="password"
            autoComplete="new-password"
            placeholder="sk-..."
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            required
            dir="ltr"
            className="w-full rounded-xl border border-line-strong bg-subtle px-3.5 py-2.5 text-left text-sm text-ink placeholder:text-ink-muted outline-none focus:border-brand"
          />
        </div>
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover md:col-span-2"
        >
          <CpuIcon className="h-4 w-4" />
          <span>ذخیره و فعال‌سازی</span>
        </button>
      </form>

      <div className="space-y-2.5">
        {providers.length === 0 ? (
          <div className="rounded-2xl border border-line bg-surface p-4 text-xs text-ink-secondary">
            هنوز هیچ سرویس‌دهنده API ثبت نشده است.
          </div>
        ) : (
          providers.map((p) => (
          <div
            key={p.provider_code}
            className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-surface p-4 shadow-sm"
          >
            <div>
              <div className="text-sm font-bold text-ink">
                {p.display_name_fa} ({p.provider_code})
              </div>
              <div className="mt-1 font-mono text-xs text-ink-secondary" dir="ltr">
                {p.base_url} · {p.fast_model_name} / {p.primary_model_name}
              </div>
            </div>
            <button
              type="button"
              onClick={() => handleActivate(p.provider_code)}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                p.is_active
                  ? "bg-ok-bg text-ok"
                  : "border border-line-strong bg-subtle text-ink hover:bg-elevated"
              }`}
            >
              {p.is_active && <CheckCircleIcon className="h-3.5 w-3.5" />}
              <span>{p.is_active ? "فعال" : "فعال‌سازی"}</span>
            </button>
          </div>
          ))
        )}
      </div>
    </div>
  );
}
