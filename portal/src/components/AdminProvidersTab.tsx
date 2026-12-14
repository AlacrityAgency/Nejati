"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { ActivityIcon, CheckCircleIcon, CpuIcon, LockIcon, XIcon } from "./Icons";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  StatusBanner,
} from "./ui/Primitives";

interface ProviderItem {
  provider_code: string;
  display_name_fa: string;
  base_url: string;
  fast_model_name: string;
  primary_model_name: string;
  tokenizer_calibration?: number;
  rate_in_micros_per_1k?: number;
  rate_out_micros_per_1k?: number;
  is_active: boolean;
  has_api_key: boolean;
}

type BannerState = {
  tone: "ok" | "warn" | "err" | "info";
  text: string;
};

export function AdminProvidersTab() {
  const [providers, setProviders] = useState<ProviderItem[]>([]);
  const [editingCode, setEditingCode] = useState<string | null>(null);

  const [code, setCode] = useState("");
  const [nameFa, setNameFa] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [fastModelName, setFastModelName] = useState("qwen-14b");
  const [primaryModelName, setPrimaryModelName] = useState("qwen-72b");
  const [tokenizerCalibration, setTokenizerCalibration] = useState("1.0");
  const [rateInMicros, setRateInMicros] = useState("1000");
  const [rateOutMicros, setRateOutMicros] = useState("2000");
  const [activateOnSave, setActivateOnSave] = useState(true);

  const [saving, setSaving] = useState(false);
  const [activatingCode, setActivatingCode] = useState<string | null>(null);
  const [testingCode, setTestingCode] = useState<string | null>(null);
  const [banner, setBanner] = useState<BannerState | null>(null);

  async function loadProviders() {
    try {
      const list = await apiFetch<ProviderItem[]>("/api/v1/admin/llm-providers");
      setProviders(list);
    } catch {
      setProviders([]);
      setBanner({ tone: "err", text: "دریافت فهرست سرویس‌دهنده‌های API ناموفق بود." });
    }
  }

  useEffect(() => {
    void loadProviders();
  }, []);

  function resetForm() {
    setEditingCode(null);
    setCode("");
    setNameFa("");
    setBaseUrl("");
    setApiKey("");
    setFastModelName("qwen-14b");
    setPrimaryModelName("qwen-72b");
    setTokenizerCalibration("1.0");
    setRateInMicros("1000");
    setRateOutMicros("2000");
    setActivateOnSave(true);
  }

  function startEdit(p: ProviderItem) {
    setEditingCode(p.provider_code);
    setCode(p.provider_code);
    setNameFa(p.display_name_fa);
    setBaseUrl(p.base_url);
    setApiKey("");
    setFastModelName(p.fast_model_name);
    setPrimaryModelName(p.primary_model_name);
    setTokenizerCalibration(String(p.tokenizer_calibration ?? 1.0));
    setRateInMicros(String(p.rate_in_micros_per_1k ?? 1000));
    setRateOutMicros(String(p.rate_out_micros_per_1k ?? 2000));
    setActivateOnSave(p.is_active);
    setBanner({
      tone: "info",
      text: `در حال ویرایش سرویس‌دهنده «${p.provider_code}». در صورت خالی گذاشتن کلید API، کلید قبلی حفظ می‌شود.`,
    });
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setBanner(null);

    const payload: Record<string, unknown> = {
      provider_code: code.trim(),
      display_name_fa: nameFa.trim(),
      base_url: baseUrl.trim(),
      fast_model_name: fastModelName.trim() || "qwen-14b",
      primary_model_name: primaryModelName.trim() || "qwen-72b",
      tokenizer_calibration: Number(tokenizerCalibration) || 1.0,
      rate_in_micros_per_1k: Math.max(0, Math.round(Number(rateInMicros) || 0)),
      rate_out_micros_per_1k: Math.max(0, Math.round(Number(rateOutMicros) || 0)),
      is_active: activateOnSave,
    };

    if (apiKey.trim()) {
      payload.api_key = apiKey.trim();
    } else if (!editingCode) {
      setBanner({ tone: "err", text: "وارد کردن کلید API برای سرویس‌دهنده جدید الزامی است." });
      setSaving(false);
      return;
    }

    try {
      await apiFetch("/api/v1/admin/llm-providers", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setBanner({
        tone: "ok",
        text: editingCode
          ? `تنظیمات سرویس‌دهنده «${code.trim()}» با موفقیت به‌روزرسانی شد.`
          : "سرویس‌دهنده API ذخیره و تنظیم شد.",
      });
      resetForm();
      await loadProviders();
    } catch {
      setBanner({ tone: "err", text: "ذخیره تنظیمات سرویس‌دهنده با خطا مواجه شد." });
    } finally {
      setSaving(false);
    }
  }

  async function handleActivate(pcode: string) {
    setActivatingCode(pcode);
    setBanner(null);
    try {
      await apiFetch(`/api/v1/admin/llm-providers/${pcode}/activate`, { method: "PUT" });
      setBanner({ tone: "ok", text: `سرویس‌دهنده «${pcode}» با موفقیت فعال شد.` });
      await loadProviders();
    } catch {
      setBanner({ tone: "err", text: `فعال‌سازی سرویس‌دهنده «${pcode}» ناموفق بود.` });
    } finally {
      setActivatingCode(null);
    }
  }

  async function handleTestConnection(pcode: string) {
    setTestingCode(pcode);
    setBanner(null);
    try {
      const res = await apiFetch<{
        ok?: boolean;
        status?: string;
        latency_ms?: number;
        model?: string;
        message?: string;
        detail?: string;
      }>(`/api/v1/admin/llm-providers/${pcode}/test`, { method: "POST" });

      const failed = res.ok === false || (res.status || "").toUpperCase() === "FAILED";
      const latencyNote =
        res.latency_ms !== undefined ? ` (زمان پاسخ: ${formatPersianNumber(res.latency_ms)} ms)` : "";
      if (failed) {
        setBanner({
          tone: "err",
          text: `تست اتصال «${pcode}» ناموفق بود: ${res.message || res.detail || "خطا در برقراری ارتباط"}`,
        });
      } else {
        setBanner({
          tone: "ok",
          text: `اتصال به «${pcode}» با موفقیت برقرار شد${latencyNote}.`,
        });
      }
    } catch (err: unknown) {
      const detail = (err as { detail?: string })?.detail;
      setBanner({
        tone: "err",
        text: `تست اتصال «${pcode}» ناموفق بود${detail ? `: ${detail}` : "."}`,
      });
    } finally {
      setTestingCode(null);
    }
  }

  return (
    <div className="space-y-5">
      {banner && (
        <StatusBanner
          tone={banner.tone}
          message={banner.text}
          onDismiss={() => setBanner(null)}
        />
      )}

      <Card className="p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <CpuIcon className="h-4 w-4 text-ink-secondary" />
            <h2 className="text-sm font-bold text-ink">
              {editingCode ? `ویرایش سرویس‌دهنده (${editingCode})` : "افزودن یا ویرایش سرویس‌دهنده LLM"}
            </h2>
          </div>
          {editingCode && (
            <Button
              type="button"
              size="xs"
              variant="ghost"
              onClick={resetForm}
              icon={<XIcon className="h-3.5 w-3.5" />}
            >
              انصراف از ویرایش
            </Button>
          )}
        </div>

        <form onSubmit={handleSave} className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <div>
            <label htmlFor="prov-code" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              کد سرویس
            </label>
            <Input
              id="prov-code"
              name="provider_code"
              placeholder="مثلاً: avalai"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              disabled={editingCode !== null}
              required
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-name" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              نام نمایشی
            </label>
            <Input
              id="prov-name"
              name="display_name_fa"
              placeholder="نام فارسی سرویس‌دهنده"
              value={nameFa}
              onChange={(e) => setNameFa(e.target.value)}
              required
              className="h-9 text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-url" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              آدرس پایه سرویس (Base URL)
            </label>
            <Input
              id="prov-url"
              name="base_url"
              placeholder="https://api.example.ir/v1"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              required
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-key" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              کلید API {editingCode ? "(اختیاری در ویرایش)" : ""}
            </label>
            <Input
              id="prov-key"
              name="api_key"
              type="password"
              autoComplete="new-password"
              placeholder={editingCode ? "برای حفظ کلید فعلی، خالی بگذارید" : "sk-..."}
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              required={!editingCode}
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-fast-model" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              مدل سریع (Fast Model)
            </label>
            <Input
              id="prov-fast-model"
              name="fast_model_name"
              placeholder="qwen-14b"
              value={fastModelName}
              onChange={(e) => setFastModelName(e.target.value)}
              required
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-primary-model" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              مدل اصلی (Primary Model)
            </label>
            <Input
              id="prov-primary-model"
              name="primary_model_name"
              placeholder="qwen-72b"
              value={primaryModelName}
              onChange={(e) => setPrimaryModelName(e.target.value)}
              required
              className="ltr-island h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-cal" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              ضریب کالیبراسیون توکنایزر
            </label>
            <Input
              id="prov-cal"
              name="tokenizer_calibration"
              type="number"
              step="0.01"
              min="0.1"
              value={tokenizerCalibration}
              onChange={(e) => setTokenizerCalibration(e.target.value)}
              required
              className="ltr-island metric-num h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-rate-in" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              تعرفه ورودی (میکرو به ازای ۱۰۰۰ توکن)
            </label>
            <Input
              id="prov-rate-in"
              name="rate_in_micros_per_1k"
              type="number"
              min="0"
              value={rateInMicros}
              onChange={(e) => setRateInMicros(e.target.value)}
              required
              className="ltr-island metric-num h-9 font-mono text-xs"
            />
          </div>

          <div>
            <label htmlFor="prov-rate-out" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              تعرفه خروجی (میکرو به ازای ۱۰۰۰ توکن)
            </label>
            <Input
              id="prov-rate-out"
              name="rate_out_micros_per_1k"
              type="number"
              min="0"
              value={rateOutMicros}
              onChange={(e) => setRateOutMicros(e.target.value)}
              required
              className="ltr-island metric-num h-9 font-mono text-xs"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 md:col-span-2 lg:col-span-3">
            <label className="flex h-9 cursor-pointer items-center gap-2 rounded-xl border border-line bg-subtle/60 px-3 text-xs font-medium text-ink">
              <input
                type="checkbox"
                checked={activateOnSave}
                onChange={(e) => setActivateOnSave(e.target.checked)}
                className="h-4 w-4 rounded accent-brand"
              />
              <span>به‌عنوان سرویس‌دهنده فعال تنظیم شود</span>
            </label>

            <Button
              type="submit"
              variant="primary"
              size="md"
              loading={saving}
              icon={<CpuIcon className="h-4 w-4" />}
            >
              {editingCode ? "ذخیره تغییرات" : "ذخیره و ثبت"}
            </Button>
          </div>
        </form>
      </Card>

      <Card className="p-5">
        <div className="mb-3.5 flex items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-ink">سرویس‌دهنده‌های ثبت‌شده</h3>
          <Badge tone="neutral" className="metric-num">
            {formatPersianNumber(providers.length)} سرویس
          </Badge>
        </div>

        {providers.length === 0 ? (
          <EmptyState
            icon={<CpuIcon className="h-5 w-5 text-ink-muted" />}
            title="هنوز هیچ سرویس‌دهنده API ثبت نشده است"
            description="مشخصات سرویس‌دهنده و کلید API خود را در فرم بالا وارد کنید."
            className="py-8"
          />
        ) : (
          <div className="space-y-2.5">
            {providers.map((p) => {
              const isActivating = activatingCode === p.provider_code;
              const isTesting = testingCode === p.provider_code;
              return (
                <div
                  key={p.provider_code}
                  className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 transition-colors ${
                    p.is_active
                      ? "border-ok/30 bg-ok-bg/25"
                      : "border-line bg-surface hover:bg-subtle/40"
                  }`}
                >
                  <div className="min-w-0 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-ink">{p.display_name_fa}</span>
                      <Badge tone="neutral" className="ltr-island font-mono">
                        {p.provider_code}
                      </Badge>
                      {p.is_active && (
                        <Badge tone="ok" dot>
                          فعال
                        </Badge>
                      )}
                      <Badge
                        tone={p.has_api_key ? "teal" : "warn"}
                        className="gap-1"
                      >
                        <LockIcon className="h-3 w-3" />
                        <span>{p.has_api_key ? "کلید ثبت شده" : "بدون کلید"}</span>
                      </Badge>
                    </div>
                    <div className="ltr-island font-mono text-[11px] text-ink-secondary">
                      {p.base_url} · {p.fast_model_name} / {p.primary_model_name}
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-[11px] text-ink-muted">
                      <span className="metric-num">
                        کالیبراسیون توکنایزر: {formatPersianNumber(p.tokenizer_calibration ?? 1)}
                      </span>
                      <span>·</span>
                      <span className="metric-num">
                        تعرفه ورودی: {formatPersianNumber(p.rate_in_micros_per_1k ?? 1000)} / ۱k
                      </span>
                      <span>·</span>
                      <span className="metric-num">
                        تعرفه خروجی: {formatPersianNumber(p.rate_out_micros_per_1k ?? 2000)} / ۱k
                      </span>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <Button
                      variant="secondary"
                      size="sm"
                      loading={isTesting}
                      disabled={testingCode !== null || activatingCode !== null}
                      onClick={() => void handleTestConnection(p.provider_code)}
                      icon={<ActivityIcon className="h-3.5 w-3.5 text-teal" />}
                    >
                      تست اتصال
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={saving}
                      onClick={() => startEdit(p)}
                    >
                      ویرایش
                    </Button>
                    <Button
                      variant={p.is_active ? "secondary" : "primary"}
                      size="sm"
                      disabled={p.is_active || activatingCode !== null}
                      loading={isActivating}
                      onClick={() => void handleActivate(p.provider_code)}
                      icon={p.is_active ? <CheckCircleIcon className="h-3.5 w-3.5 text-ok" /> : undefined}
                    >
                      {p.is_active ? "فعال" : "فعال‌سازی"}
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}
