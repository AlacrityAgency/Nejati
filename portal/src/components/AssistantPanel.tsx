"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { ChartModal } from "./ChartModal";
import {
  ActivityIcon,
  ArrowDownIcon,
  BarChartIcon,
  CheckIcon,
  ChevronDownIcon,
  CodeIcon,
  CopyIcon,
  DownloadIcon,
  FileTextIcon,
  PaperclipIcon,
  SendIcon,
  SparklesIcon,
  SpinnerIcon,
  TrashIcon,
  XIcon,
} from "./Icons";
import { InlineChatChart } from "./InlineChatChart";
import { StructuredAnswer, StructuredAnswerCard } from "./StructuredAnswerCard";
import { SourceCitationInput, SurgicalDraftEditor } from "./SurgicalDraftEditor";
import { Badge, Button, StatusBanner } from "./ui/Primitives";

interface ArtifactSummary {
  artifact_id: string;
  artifact_type: string;
  title_fa: string;
}

interface ArtifactDetailResponse {
  artifact_id: string;
  artifact_type: string;
  title_fa: string;
  editable_markdown_body?: string | null;
  missing_pr_fields?: string[] | null;
  source_citations_json?: SourceCitationInput[] | null;
  echarts_spec_json?: Record<string, unknown> | null;
  version_id?: string | null;
}

interface AssistantPanelProps {
  projectCode: string;
  artifacts: ArtifactSummary[];
}

interface ChatMessage {
  id: string;
  q: string;
  attachedPdf?: string | null;
  pending?: boolean;
  a?: StructuredAnswer;
  draftArtifactId?: string;
  draftArtifactType?: string;
  chartArtifactId?: string;
  chartTitleFa?: string;
  offlineResilience?: boolean;
  ttftMs?: number | null;
  totalLatencyMs?: number | null;
  tokensIn?: number | null;
  tokensOut?: number | null;
  missingPrFields?: string[];
  sourceCitations?: SourceCitationInput[];
}

interface JobProgressItem {
  job_id: string;
  pct: number;
  estimated_remaining_sec: number | null;
  current_stage: string;
  status?: string;
}

interface ChatApiResponse extends StructuredAnswer {
  draft_artifact_id?: string;
  draft_artifact_type?: string;
  chart_artifact_id?: string;
  chart_title_fa?: string;
  offline_resilience?: boolean;
  temp_pdf_used?: boolean;
  ttft_ms?: number | null;
  total_latency_ms?: number | null;
  tokens_in?: number | null;
  tokens_out?: number | null;
  provider_input_tokens?: number | null;
  provider_output_tokens?: number | null;
  missing_pr_fields?: string[];
}

const SUGGESTED_PROMPTS = [
  "وضعیت انحراف هزینه و پیشرفت تجمعی پروژه چقدر است؟",
  "گلوگاه‌های بحرانی برنامه زمان‌بندی پروژه را بررسی کن",
  "خلاصه مدارک قرارداد و ریسک‌های تدارکات را بنویس",
];

function isDraftArtifactType(artifactType: string): boolean {
  const upper = (artifactType || "").toUpperCase();
  return upper === "LETTER_DRAFT" || upper === "PURCHASE_REQ_DRAFT" || upper.includes("DRAFT");
}

function normalizeHistoryPayload(payload: unknown): ChatMessage[] {
  if (!payload) return [];
  const rawItems: unknown[] = Array.isArray(payload)
    ? payload
    : Array.isArray((payload as { items?: unknown[] }).items)
    ? ((payload as { items: unknown[] }).items)
    : Array.isArray((payload as { messages?: unknown[] }).messages)
    ? ((payload as { messages: unknown[] }).messages)
    : Array.isArray((payload as { history?: unknown[] }).history)
    ? ((payload as { history: unknown[] }).history)
    : [];

  const normalized: ChatMessage[] = [];
  for (let idx = 0; idx < rawItems.length; idx += 1) {
    const raw = rawItems[idx] as Record<string, unknown>;
    if (!raw || typeof raw !== "object") continue;

    // Support role-based message pairs if backend returns { role: "user" | "assistant", ... }
    if (raw.role === "user") {
      const nextRaw = rawItems[idx + 1] as Record<string, unknown> | undefined;
      const qText = String(raw.content || raw.query_fa || raw.text || "");
      if (nextRaw && nextRaw.role === "assistant") {
        idx += 1;
        const ansObj = (nextRaw.response || nextRaw.answer || nextRaw) as Partial<ChatApiResponse>;
        normalized.push({
          id: String(nextRaw.id || raw.id || `hist-${idx}`),
          q: qText,
          attachedPdf: (raw.temp_pdf_name as string | null) ?? null,
          a: {
            calculated_numbers: ansObj.calculated_numbers || {},
            document_evidence: ansObj.document_evidence || [],
            analytical_summary_or_draft: ansObj.analytical_summary_or_draft || {
              summary_fa: String(nextRaw.content || ""),
              unverified_items: [],
            },
          },
          draftArtifactId: ansObj.draft_artifact_id,
          draftArtifactType: ansObj.draft_artifact_type,
          chartArtifactId: ansObj.chart_artifact_id,
          chartTitleFa: ansObj.chart_title_fa,
          offlineResilience: Boolean(ansObj.offline_resilience),
          ttftMs: ansObj.ttft_ms ?? null,
          totalLatencyMs: ansObj.total_latency_ms ?? null,
          tokensIn: ansObj.tokens_in ?? ansObj.provider_input_tokens ?? null,
          tokensOut: ansObj.tokens_out ?? ansObj.provider_output_tokens ?? null,
          missingPrFields: ansObj.missing_pr_fields,
          sourceCitations: ansObj.document_evidence,
        });
      } else {
        normalized.push({
          id: String(raw.id || `hist-${idx}`),
          q: qText,
          attachedPdf: (raw.temp_pdf_name as string | null) ?? null,
        });
      }
      continue;
    }

    const ansSource = (raw.response || raw.answer || raw) as Partial<ChatApiResponse>;
    const qText = String(raw.query_fa || raw.q || raw.question || "");
    if (!qText && !ansSource.analytical_summary_or_draft) continue;

    normalized.push({
      id: String(raw.id || raw.turn_id || `hist-${idx}`),
      q: qText || "پرسش ثبت‌شده",
      attachedPdf: (raw.attached_pdf as string | null) ?? (raw.temp_pdf_name as string | null) ?? null,
      a: {
        calculated_numbers: ansSource.calculated_numbers || {},
        document_evidence: ansSource.document_evidence || [],
        analytical_summary_or_draft: ansSource.analytical_summary_or_draft || {
          summary_fa: "پاسخ دریافت شد.",
          unverified_items: [],
        },
      },
      draftArtifactId: ansSource.draft_artifact_id,
      draftArtifactType: ansSource.draft_artifact_type,
      chartArtifactId: ansSource.chart_artifact_id,
      chartTitleFa: ansSource.chart_title_fa,
      offlineResilience: Boolean(ansSource.offline_resilience),
      ttftMs: ansSource.ttft_ms ?? null,
      totalLatencyMs: ansSource.total_latency_ms ?? null,
      tokensIn: ansSource.tokens_in ?? ansSource.provider_input_tokens ?? null,
      tokensOut: ansSource.tokens_out ?? ansSource.provider_output_tokens ?? null,
      missingPrFields: ansSource.missing_pr_fields,
      sourceCitations: ansSource.document_evidence,
    });
  }
  return normalized;
}

export function AssistantPanel({ projectCode, artifacts }: AssistantPanelProps) {
  const [query, setQuery] = useState("");
  const [attachedPdf, setAttachedPdf] = useState<{ name: string; tempId: string } | null>(null);
  const [uploadingPdf, setUploadingPdf] = useState(false);
  const [sending, setSending] = useState(false);
  const [clearingHistory, setClearingHistory] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [elapsedTenths, setElapsedTenths] = useState(0);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [openJsonIds, setOpenJsonIds] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [artifactsExpanded, setArtifactsExpanded] = useState(false);
  const [isNearBottom, setIsNearBottom] = useState(true);

  const [modalArtifact, setModalArtifact] = useState<ArtifactSummary | null>(null);
  const [draftOpen, setDraftOpen] = useState(false);
  const [draftLoading, setDraftLoading] = useState(false);
  const [draftBody, setDraftBody] = useState("");
  const [draftArtifactId, setDraftArtifactId] = useState("");
  const [draftArtifactType, setDraftArtifactType] = useState<string | undefined>(undefined);
  const [draftMissingFields, setDraftMissingFields] = useState<string[]>([]);
  const [draftSourceCitations, setDraftSourceCitations] = useState<SourceCitationInput[]>([]);
  const [chartSpecsById, setChartSpecsById] = useState<Record<string, Record<string, unknown>>>({});

  const [jobs, setJobs] = useState<JobProgressItem[]>([]);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const msgSeqRef = useRef(0);

  // بارگذاری تاریخچه گفتگوی ذخیره‌شده پروژه
  useEffect(() => {
    let active = true;
    setLoadingHistory(true);
    setMessages([]);
    setDraftOpen(false);
    setModalArtifact(null);

    apiFetch<unknown>(`/api/v1/projects/${projectCode}/chat/history`)
      .then((res) => {
        if (!active) return;
        setMessages(normalizeHistoryPayload(res));
      })
      .catch(() => {
        if (!active) return;
        setMessages([]);
      })
      .finally(() => {
        if (active) setLoadingHistory(false);
      });

    return () => {
      active = false;
    };
  }, [projectCode]);

  // بارگذاری خودکار نمودارهای تعاملی ECharts برای پیام‌های دارای خروجی نمودار (صفر-توکن)
  useEffect(() => {
    const missingIds = messages
      .map((m) => m.chartArtifactId)
      .filter((id): id is string => Boolean(id && !chartSpecsById[id]));
    if (missingIds.length === 0) return;

    let active = true;
    for (const cid of Array.from(new Set(missingIds))) {
      apiFetch<ArtifactDetailResponse>(`/api/v1/projects/${projectCode}/artifacts/${cid}`)
        .then((res) => {
          if (!active || !res.echarts_spec_json) return;
          setChartSpecsById((prev) => ({
            ...prev,
            [cid]: res.echarts_spec_json as Record<string, unknown>,
          }));
        })
        .catch(() => {
          // Ignore transient chart metadata lookup errors
        });
    }
    return () => {
      active = false;
    };
  }, [messages, projectCode, chartSpecsById]);

  const fetchJobs = useCallback(async () => {
    try {
      const res = await apiFetch<{ jobs: JobProgressItem[] }>(
        `/api/v1/projects/${projectCode}/jobs`
      );
      setJobs(res.jobs || []);
    } catch {
      // Ignore transient job polling errors
    }
  }, [projectCode]);

  useEffect(() => {
    void fetchJobs();
  }, [fetchJobs]);

  const activeJobs = jobs.filter(
    (j) => j.status === "QUEUED" || j.status === "RUNNING" || (!j.status && j.pct < 100)
  );
  const hasActiveJobs = activeJobs.length > 0;

  useEffect(() => {
    if (!hasActiveJobs) return;
    const timer = window.setInterval(() => {
      void fetchJobs();
    }, 4000);
    return () => window.clearInterval(timer);
  }, [hasActiveJobs, fetchJobs]);

  // تایمر زنده در حال پردازش دستیار
  useEffect(() => {
    if (!sending) {
      setElapsedTenths(0);
      return;
    }
    const start = Date.now();
    const timer = window.setInterval(() => {
      setElapsedTenths(Math.floor((Date.now() - start) / 100));
    }, 100);
    return () => window.clearInterval(timer);
  }, [sending]);

  // تنظیم خودکار ارتفاع textarea متناسب با متن
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 144)}px`;
  }, [query]);

  // اسکرول خودکار هوشمند در زمان دریافت پیام جدید وقتی کاربر پایین صفحه است
  useEffect(() => {
    if (!isNearBottom || draftOpen) return;
    const container = scrollContainerRef.current;
    if (!container) return;
    container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
  }, [messages, sending, isNearBottom, draftOpen]);

  function handleScroll() {
    const container = scrollContainerRef.current;
    if (!container) return;
    const distance = container.scrollHeight - container.scrollTop - container.clientHeight;
    setIsNearBottom(distance < 80);
  }

  function scrollToBottom() {
    const container = scrollContainerRef.current;
    if (!container) return;
    container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
    setIsNearBottom(true);
  }

  async function openDraftArtifact(
    artifactId: string,
    fallbackBody = "",
    fallbackMissing: string[] = [],
    fallbackCitations: SourceCitationInput[] = [],
    fallbackType?: string
  ) {
    if (!artifactId) return;
    setErrorMsg(null);
    setDraftArtifactId(artifactId);
    setDraftArtifactType(fallbackType);
    setDraftBody(fallbackBody);
    setDraftMissingFields(fallbackMissing);
    setDraftSourceCitations(fallbackCitations);
    setDraftOpen(true);
    setDraftLoading(true);

    try {
      const detail = await apiFetch<ArtifactDetailResponse>(
        `/api/v1/projects/${projectCode}/artifacts/${artifactId}`
      );
      setDraftArtifactId(detail.artifact_id || artifactId);
      setDraftArtifactType(detail.artifact_type || fallbackType);
      setDraftBody(detail.editable_markdown_body ?? fallbackBody);
      setDraftMissingFields(
        detail.missing_pr_fields && detail.missing_pr_fields.length > 0
          ? detail.missing_pr_fields
          : fallbackMissing
      );
      setDraftSourceCitations(
        detail.source_citations_json && detail.source_citations_json.length > 0
          ? detail.source_citations_json
          : fallbackCitations
      );
    } catch {
      if (!fallbackBody) {
        setErrorMsg("دریافت متن پیش‌نویس ذخیره‌شده با خطا مواجه شد.");
      }
    } finally {
      setDraftLoading(false);
    }
  }

  function handleOpenSavedArtifact(art: ArtifactSummary) {
    if (isDraftArtifactType(art.artifact_type)) {
      void openDraftArtifact(art.artifact_id, "", [], [], art.artifact_type);
      return;
    }
    setModalArtifact(art);
  }

  async function handleClearHistory() {
    if (sending || clearingHistory) return;
    setClearingHistory(true);
    setErrorMsg(null);
    try {
      await apiFetch(`/api/v1/projects/${projectCode}/chat/history`, {
        method: "DELETE",
      });
      setMessages([]);
      setOpenJsonIds({});
    } catch {
      setErrorMsg("پاک‌سازی تاریخچه گفتگو در سرور با خطا مواجه شد.");
    } finally {
      setClearingHistory(false);
    }
  }

  async function submitQuestion(text: string) {
    const trimmed = text.trim();
    if ((!trimmed && !attachedPdf) || sending) return;
    const finalQuestion = trimmed || `بررسی فایل ${attachedPdf?.name}`;
    const currentPdf = attachedPdf;
    const msgId = `msg-${++msgSeqRef.current}`;

    setErrorMsg(null);
    setSending(true);
    setQuery("");
    setAttachedPdf(null);
    setDraftOpen(false);
    setIsNearBottom(true);
    if (fileInputRef.current) fileInputRef.current.value = "";

    setMessages((prev) => [
      ...prev,
      {
        id: msgId,
        q: finalQuestion,
        attachedPdf: currentPdf?.name ?? null,
        pending: true,
      },
    ]);

    try {
      const res = await apiFetch<ChatApiResponse>(
        `/api/v1/projects/${projectCode}/chat`,
        {
          method: "POST",
          body: JSON.stringify({
            query_fa: finalQuestion,
            temp_pdf_id: currentPdf?.tempId ?? null,
          }),
        }
      );

      setMessages((prev) =>
        prev.map((item) =>
          item.id === msgId
            ? {
                ...item,
                pending: false,
                a: {
                  calculated_numbers: res.calculated_numbers || {},
                  document_evidence: res.document_evidence || [],
                  analytical_summary_or_draft: res.analytical_summary_or_draft || {
                    summary_fa: "پاسخ دریافت شد.",
                    unverified_items: [],
                  },
                },
                draftArtifactId: res.draft_artifact_id,
                draftArtifactType: res.draft_artifact_type,
                chartArtifactId: res.chart_artifact_id,
                chartTitleFa: res.chart_title_fa,
                offlineResilience: Boolean(res.offline_resilience),
                ttftMs: res.ttft_ms ?? null,
                totalLatencyMs: res.total_latency_ms ?? null,
                tokensIn: res.tokens_in ?? res.provider_input_tokens ?? null,
                tokensOut: res.tokens_out ?? res.provider_output_tokens ?? null,
                missingPrFields:
                  res.missing_pr_fields ||
                  res.analytical_summary_or_draft?.unverified_items ||
                  [],
                sourceCitations: res.document_evidence || [],
              }
            : item
        )
      );
    } catch {
      setErrorMsg("پاسخ‌گویی دستیار با خطا مواجه شد؛ حالت آفلاین قطعی فعال شد.");
      setMessages((prev) =>
        prev.map((item) =>
          item.id === msgId
            ? {
                ...item,
                pending: false,
                offlineResilience: true,
                a: {
                  calculated_numbers: { project_code: projectCode },
                  document_evidence: [],
                  analytical_summary_or_draft: {
                    summary_fa:
                      "ارتباط با سرویس چت برقرار نشد؛ گزارش‌های PBIRS و خروجی‌های ذخیره‌شده همچنان فعال هستند.",
                    unverified_items: [],
                  },
                },
              }
            : item
        )
      );
    } finally {
      setSending(false);
    }
  }

  function handleSend(e: React.FormEvent) {
    e.preventDefault();
    void submitQuestion(query);
  }

  function handleTextareaKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void submitQuestion(query);
    }
  }

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg(null);
    setUploadingPdf(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`/api/v1/projects/${projectCode}/chat/upload-temp-pdf`, {
        method: "POST",
        body: form,
        credentials: "include",
      });
      if (!res.ok) {
        let detail = "بارگذاری فایل PDF با خطا مواجه شد.";
        try {
          const payload = (await res.json()) as { detail?: string };
          if (payload.detail) detail = payload.detail;
        } catch {
          // استفاده از پیام پیش‌فرض
        }
        throw new Error(detail);
      }
      const data = (await res.json()) as { temp_pdf_id: string; file_name: string };
      setAttachedPdf({ name: data.file_name, tempId: data.temp_pdf_id });
    } catch (err: unknown) {
      setAttachedPdf(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      setErrorMsg(
        err instanceof Error && err.message
          ? err.message
          : "خطا در آپلود فایل PDF. حجم یا قالب فایل را بررسی کنید."
      );
    } finally {
      setUploadingPdf(false);
    }
  }

  async function handleCopySummary(msgId: string, summary: string) {
    try {
      await navigator.clipboard.writeText(summary);
      setCopiedId(msgId);
      window.setTimeout(() => {
        setCopiedId((curr) => (curr === msgId ? null : curr));
      }, 1800);
    } catch {
      setErrorMsg("امکان کپی متن در کلیپ‌بورد وجود نداشت.");
    }
  }

  function toggleMessageJson(msgId: string) {
    setOpenJsonIds((prev) => ({ ...prev, [msgId]: !prev[msgId] }));
  }

  const formattedElapsed = `${formatPersianNumber((elapsedTenths / 10).toFixed(1))} ثانیه`;
  const lastCompletedMsg = [...messages].reverse().find((m) => !m.pending && m.a);
  const isOfflineResilienceActive = Boolean(lastCompletedMsg?.offlineResilience);

  return (
    <div className="relative flex h-full flex-col overflow-hidden rounded-2xl border border-line bg-surface shadow-card">
      {/* هدر فشرده پنل دستیار */}
      <div className="flex min-h-[44px] flex-wrap items-center justify-between gap-2 border-b border-line bg-chrome/70 px-3.5 py-2">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-ai-subtle text-ai">
            <SparklesIcon className="h-3.5 w-3.5" />
          </span>
          <h2 className="truncate text-xs font-bold text-ink sm:text-sm">دستیار هوشمند پروژه</h2>
          <Badge
            tone={sending ? "ai" : isOfflineResilienceActive ? "warn" : "ok"}
            dot
            pulse={sending}
          >
            {sending
              ? "در حال تحلیل"
              : isOfflineResilienceActive
              ? "حالت آفلاین قطعی — داده‌ها و خروجی‌ها فعال"
              : "آماده"}
          </Badge>
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          {messages.length > 0 && !draftOpen && (
            <Button
              size="xs"
              variant="ghost"
              disabled={sending || clearingHistory}
              loading={clearingHistory}
              onClick={() => void handleClearHistory()}
              icon={<TrashIcon className="h-3.5 w-3.5" />}
            >
              پاک‌سازی گفتگو
            </Button>
          )}
        </div>
      </div>

      {/* بدنه گفتگو یا ویرایشگر جراحی پیش‌نویس */}
      <div
        ref={scrollContainerRef}
        onScroll={handleScroll}
        className="relative flex-1 space-y-5 overflow-y-auto px-3.5 py-4"
      >
        {draftOpen ? (
          <div className="animate-fade-up space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-ink">ویرایش پیش‌نویس قرارداد / درخواست</span>
                {draftLoading && <SpinnerIcon className="h-3.5 w-3.5 text-ai" />}
              </div>
              <Button
                size="xs"
                variant="secondary"
                onClick={() => setDraftOpen(false)}
              >
                بازگشت به گفتگو
              </Button>
            </div>
            <SurgicalDraftEditor
              projectCode={projectCode}
              artifactId={draftArtifactId}
              initialBody={draftBody}
              missingPrFields={draftMissingFields}
              sourceCitations={draftSourceCitations}
              artifactType={draftArtifactType}
              onArtifactUpdated={(newId, newBody) => {
                setDraftArtifactId(newId);
                setDraftBody(newBody);
              }}
            />
          </div>
        ) : loadingHistory ? (
          <div className="flex min-h-full items-center justify-center py-8 text-xs text-ink-muted">
            <span className="inline-flex items-center gap-2">
              <SpinnerIcon className="h-4 w-4 text-ai" />
              <span>در حال بارگذاری تاریخچه گفتگو...</span>
            </span>
          </div>
        ) : messages.length === 0 ? (
          <div className="flex min-h-full flex-col items-center justify-center py-6">
            <div className="flex max-w-sm flex-col items-center text-center">
              <span className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-ai/25 bg-ai-subtle text-ai shadow-sm">
                <SparklesIcon className="h-6 w-6" />
              </span>
              <h3 className="text-sm font-bold text-ink sm:text-base">
                چطور می‌توانم در تحلیل پروژه کمکتان کنم؟
              </h3>
              <p className="mt-1.5 text-xs leading-6 text-ink-secondary">
                تحلیل برنامه زمان‌بندی، بررسی برآورد و جریان نقدینگی، و استخراج شواهد از
                اسناد پروژه و فایل‌های PDF پیوست.
              </p>
            </div>

            <div className="mt-5 w-full max-w-md space-y-2">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => void submitQuestion(prompt)}
                  className="group flex w-full cursor-pointer items-center justify-between gap-2 rounded-xl border border-line bg-subtle/45 px-3.5 py-2.5 text-start text-xs font-medium text-ink transition-all duration-150 hover:border-ai/40 hover:bg-ai-subtle/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45"
                >
                  <span className="leading-5">{prompt}</span>
                  <SparklesIcon className="h-3.5 w-3.5 shrink-0 text-ink-muted transition-colors group-hover:text-ai" />
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m, idx) => {
            const isLatest = idx === messages.length - 1;
            const jsonOpen = Boolean(openJsonIds[m.id]);

            return (
              <div key={m.id} className="animate-message-in flex flex-col gap-3">
                {/* حباب پیام کاربر */}
                <div className="max-w-[88%] self-end rounded-2xl rounded-ee-sm border border-line bg-subtle px-4 py-2.5 text-xs text-ink shadow-sm">
                  {m.attachedPdf && (
                    <div className="mb-2 flex items-center justify-between gap-2 rounded-lg border border-line bg-surface px-2.5 py-1.5">
                      <span
                        dir="ltr"
                        className="ltr-island inline-flex items-center gap-1.5 font-mono text-[11px] text-ink"
                      >
                        <FileTextIcon className="h-3.5 w-3.5 text-ai" />
                        {m.attachedPdf}
                      </span>
                      <Badge tone="warn">فایل موقت</Badge>
                    </div>
                  )}
                  <p className="whitespace-pre-wrap leading-6 font-medium">{m.q}</p>
                </div>

                {/* پاسخ دستیار یا بلوک تفکر زنده */}
                {m.pending ? (
                  <div className="flex items-start gap-2.5 px-1 py-1">
                    <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-ai-subtle text-ai">
                      <SparklesIcon className="ai-spark-breathe h-3.5 w-3.5" />
                    </span>
                    <div className="flex flex-col gap-1">
                      <span className="ai-shimmer-text text-xs font-semibold">
                        در حال تحلیل داده‌ها و اسناد پروژه...
                      </span>
                      <span className="metric-num text-[11px] text-ink-muted">
                        زمان سپری‌شده: {formattedElapsed}
                      </span>
                    </div>
                  </div>
                ) : (
                  m.a && (
                    <div className="group flex flex-col gap-2">
                      <div className="flex items-start gap-2.5">
                        <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-ai-subtle text-ai">
                          <SparklesIcon className="h-3.5 w-3.5" />
                        </span>
                        <div className="min-w-0 flex-1 space-y-2.5">
                          <div className="flex flex-wrap items-center gap-1.5">
                            {m.offlineResilience && (
                              <Badge tone="warn" dot>
                                پاسخ پایدار آفلاین
                              </Badge>
                            )}
                            {m.ttftMs !== null && m.ttftMs !== undefined && (
                              <Badge tone="neutral" className="metric-num">
                                TTFT: {formatPersianNumber(m.ttftMs)} ms
                              </Badge>
                            )}
                            {m.totalLatencyMs !== null && m.totalLatencyMs !== undefined && (
                              <Badge tone="neutral" className="metric-num">
                                زمان کل: {formatPersianNumber(m.totalLatencyMs)} ms
                              </Badge>
                            )}
                            {(m.tokensIn !== null && m.tokensIn !== undefined) ||
                            (m.tokensOut !== null && m.tokensOut !== undefined) ? (
                              <Badge tone="info" className="metric-num">
                                توکن: {formatPersianNumber(m.tokensIn ?? 0)} ورودی /{" "}
                                {formatPersianNumber(m.tokensOut ?? 0)} خروجی
                              </Badge>
                            ) : null}
                          </div>

                          <StructuredAnswerCard answer={m.a} />

                          {m.chartArtifactId && chartSpecsById[m.chartArtifactId] && (
                            <InlineChatChart
                              title={m.chartTitleFa || "نمودار تحلیلی پروژه"}
                              option={chartSpecsById[m.chartArtifactId]}
                              height={220}
                              zeroTokenBadge
                              xlsxUrl={`/api/v1/projects/${projectCode}/artifacts/${m.chartArtifactId}/download?type=xlsx`}
                              pngUrl={`/api/v1/projects/${projectCode}/artifacts/${m.chartArtifactId}/download?type=png`}
                              onExpand={() =>
                                setModalArtifact({
                                  artifact_id: m.chartArtifactId || "",
                                  artifact_type: "CHART_BUNDLE",
                                  title_fa: m.chartTitleFa || "نمودار تحلیلی پروژه",
                                })
                              }
                            />
                          )}

                          {jsonOpen && (
                            <div className="animate-fade-up overflow-hidden rounded-xl border border-line bg-subtle/50 p-2.5">
                              <div className="mb-1.5 flex items-center justify-between text-[11px] font-medium text-ink-secondary">
                                <span>خروجی ساخت‌یافته داده‌های محاسبه‌شده (JSON)</span>
                              </div>
                              <pre
                                dir="ltr"
                                className="ltr-island max-h-60 overflow-auto rounded-lg border border-line bg-surface p-2.5 font-mono text-[11px] text-ink"
                              >
                                {JSON.stringify(m.a.calculated_numbers, null, 2)}
                              </pre>
                            </div>
                          )}

                          {/* نوار ابزار پاسخ */}
                          <div
                            className={`flex flex-wrap items-center gap-1.5 pt-0.5 transition-opacity duration-150 ${
                              isLatest
                                ? "opacity-100"
                                : "opacity-100 lg:opacity-0 lg:group-hover:opacity-100 lg:group-focus-within:opacity-100"
                            }`}
                          >
                            <button
                              type="button"
                              onClick={() =>
                                void handleCopySummary(
                                  m.id,
                                  m.a?.analytical_summary_or_draft.summary_fa || ""
                                )
                              }
                              className="inline-flex h-7 cursor-pointer items-center gap-1 rounded-lg border border-line bg-surface px-2 text-[11px] font-medium text-ink-secondary transition-colors hover:border-line-strong hover:bg-subtle hover:text-ink"
                            >
                              {copiedId === m.id ? (
                                <>
                                  <CheckIcon className="h-3 w-3 text-ok" />
                                  <span className="text-ok">کپی شد</span>
                                </>
                              ) : (
                                <>
                                  <CopyIcon className="h-3 w-3" />
                                  <span>کپی</span>
                                </>
                              )}
                            </button>

                            {m.chartArtifactId && (
                              <>
                                <button
                                  type="button"
                                  onClick={() =>
                                    setModalArtifact({
                                      artifact_id: m.chartArtifactId || "",
                                      artifact_type: "CHART_BUNDLE",
                                      title_fa: m.chartTitleFa || "نمودار تحلیلی پروژه",
                                    })
                                  }
                                  className="inline-flex h-7 cursor-pointer items-center gap-1 rounded-lg border border-teal/25 bg-teal-bg px-2 text-[11px] font-medium text-teal transition-opacity hover:opacity-85"
                                >
                                  <BarChartIcon className="h-3 w-3" />
                                  <span>مشاهده نمودار</span>
                                </button>
                                <a
                                  href={`/api/v1/projects/${projectCode}/artifacts/${m.chartArtifactId}/download?type=xlsx`}
                                  className="inline-flex h-7 items-center gap-1 rounded-lg border border-ok/25 bg-ok-bg px-2 text-[11px] font-medium text-ok transition-opacity hover:opacity-85"
                                >
                                  <DownloadIcon className="h-3 w-3" />
                                  <span>اکسل ۳-شیته</span>
                                </a>
                              </>
                            )}

                            {m.draftArtifactId && (
                              <button
                                type="button"
                                onClick={() =>
                                  void openDraftArtifact(
                                    m.draftArtifactId || "",
                                    m.a?.analytical_summary_or_draft.summary_fa || "",
                                    m.missingPrFields ||
                                      m.a?.analytical_summary_or_draft.unverified_items ||
                                      [],
                                    m.sourceCitations || m.a?.document_evidence || [],
                                    m.draftArtifactType
                                  )
                                }
                                className="inline-flex h-7 cursor-pointer items-center gap-1 rounded-lg border border-ai/25 bg-ai-subtle px-2 text-[11px] font-medium text-ai transition-opacity hover:opacity-85"
                              >
                                <FileTextIcon className="h-3 w-3" />
                                <span>ویرایش پیش‌نویس</span>
                              </button>
                            )}

                            <button
                              type="button"
                              onClick={() => toggleMessageJson(m.id)}
                              aria-expanded={jsonOpen}
                              className={`inline-flex h-7 cursor-pointer items-center gap-1 rounded-lg border px-2 text-[11px] font-medium transition-colors ${
                                jsonOpen
                                  ? "border-ai/35 bg-ai-subtle text-ai"
                                  : "border-line bg-surface text-ink-secondary hover:border-line-strong hover:bg-subtle hover:text-ink"
                              }`}
                            >
                              <CodeIcon className="h-3 w-3" />
                              <span>جزئیات فنی (JSON)</span>
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>
                  )
                )}
              </div>
            );
          })
        )}
      </div>

      {/* دکمه شناور پرش به آخرین پیام */}
      {!isNearBottom && messages.length > 0 && !draftOpen && (
        <div className="pointer-events-none absolute inset-x-0 bottom-[132px] z-10 flex justify-center">
          <button
            type="button"
            onClick={scrollToBottom}
            className="pointer-events-auto inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-line-strong bg-surface/95 px-3 py-1.5 text-[11px] font-semibold text-ink shadow-popover backdrop-blur-sm transition-all hover:border-ai hover:text-ai"
          >
            <ArrowDownIcon className="h-3.5 w-3.5" />
            <span>پرش به آخرین پیام</span>
          </button>
        </div>
      )}

      {/* بخش پایینی: پیشرفت کارهای فعال + خروجی‌های آماده + خطاها + کامپوزر */}
      <div className="space-y-2 border-t border-line bg-canvas/55 p-2.5">
        {/* نوار باریک پیشرفت کارهای فعال (Queue / OCR / Ingestion) */}
        {hasActiveJobs && (
          <div className="space-y-1.5 rounded-xl border border-info/25 bg-info-bg/45 px-3 py-2 text-[11px]">
            {activeJobs.slice(0, 2).map((job) => (
              <div key={job.job_id} className="space-y-1">
                <div className="flex items-center justify-between gap-2 font-medium text-ink">
                  <span className="inline-flex min-w-0 items-center gap-1.5 truncate">
                    <ActivityIcon className="h-3.5 w-3.5 shrink-0 text-info" />
                    <span className="truncate">{job.current_stage}</span>
                  </span>
                  <span className="metric-num shrink-0 font-semibold text-info">
                    {formatPersianNumber(job.pct)}٪
                    {job.estimated_remaining_sec !== null
                      ? ` · ${formatPersianNumber(job.estimated_remaining_sec)} ثانیه`
                      : ""}
                  </span>
                </div>
                <div className="h-1 w-full overflow-hidden rounded-full bg-surface">
                  <div
                    className="h-full rounded-full bg-info transition-all duration-300"
                    style={{ width: `${Math.max(0, Math.min(100, job.pct))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}

        {/* نوار فشرده و جمع‌شونده خروجی‌های آماده (صفر-توکن با تفکیک نوع نمودار / پیش‌نویس) */}
        {artifacts.length > 0 && (
          <div className="overflow-hidden rounded-xl border border-line bg-surface/90">
            <button
              type="button"
              onClick={() => setArtifactsExpanded((v) => !v)}
              aria-expanded={artifactsExpanded}
              className="flex w-full cursor-pointer items-center justify-between px-3 py-1.5 text-[11px] font-semibold text-ink-secondary transition-colors hover:bg-subtle/60 hover:text-ink"
            >
              <div className="flex items-center gap-1.5">
                <BarChartIcon className="h-3.5 w-3.5 text-teal" />
                <span>خروجی‌های آماده پروژه (بدون مصرف توکن)</span>
                <span className="metric-num rounded-full bg-subtle px-1.5 py-0.5 text-[10px] font-semibold text-ink">
                  {formatPersianNumber(artifacts.length)}
                </span>
              </div>
              <ChevronDownIcon
                className={`h-3.5 w-3.5 transition-transform duration-200 ${
                  artifactsExpanded ? "rotate-180" : ""
                }`}
              />
            </button>

            <div className="accordion-grid" data-open={artifactsExpanded ? "true" : "false"}>
              <div className="accordion-inner">
                <div className="flex flex-wrap gap-1.5 border-t border-line p-2">
                  {artifacts.map((art) => {
                    const isDraft = isDraftArtifactType(art.artifact_type);
                    return (
                      <button
                        key={art.artifact_id}
                        type="button"
                        onClick={() => handleOpenSavedArtifact(art)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-line-strong bg-subtle/60 px-2.5 py-1 text-[11px] font-medium text-ink transition-colors hover:border-ai/40 hover:bg-ai-subtle hover:text-ai"
                      >
                        {isDraft ? (
                          <FileTextIcon className="h-3 w-3 shrink-0 text-ai" />
                        ) : (
                          <BarChartIcon className="h-3 w-3 shrink-0 text-teal" />
                        )}
                        <span>{art.title_fa}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        )}

        {errorMsg && (
          <StatusBanner tone="err" message={errorMsg} onDismiss={() => setErrorMsg(null)} />
        )}

        <form
          onSubmit={handleSend}
          className="composer-dock rounded-[20px] border border-line bg-surface p-2.5"
        >
          {attachedPdf && (
            <div className="mb-2 flex items-center justify-between gap-2 rounded-xl border border-warn/30 bg-warn-bg px-2.5 py-1.5 text-xs">
              <div className="flex min-w-0 items-center gap-1.5 text-ink">
                <FileTextIcon className="h-3.5 w-3.5 shrink-0 text-warn" />
                <span dir="ltr" className="ltr-island truncate font-mono text-[11px]">
                  {attachedPdf.name}
                </span>
                <span className="shrink-0 rounded bg-surface px-1.5 py-0.5 text-[10px] font-semibold text-warn">
                  فایل موقت
                </span>
              </div>
              <button
                type="button"
                onClick={() => {
                  setAttachedPdf(null);
                  if (fileInputRef.current) fileInputRef.current.value = "";
                }}
                aria-label="حذف فایل پیوست"
                className="cursor-pointer rounded-md p-0.5 text-ink-secondary transition-colors hover:bg-surface hover:text-ink"
              >
                <XIcon className="h-3.5 w-3.5" />
              </button>
            </div>
          )}

          <textarea
            ref={textareaRef}
            rows={1}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleTextareaKeyDown}
            placeholder="پرسش مهندسی، زمان‌بندی یا مالی خود را بنویسید... (Enter برای ارسال)"
            className="max-h-36 w-full resize-none bg-transparent px-1.5 py-1 text-xs leading-6 text-ink placeholder:text-ink-muted focus:outline-none"
          />

          <div className="mt-1.5 flex items-center justify-between gap-2 border-t border-line-subtle pt-2">
            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf"
                onChange={(e) => void handleFileChange(e)}
                className="hidden"
              />
              <button
                type="button"
                disabled={uploadingPdf || sending}
                onClick={() => fileInputRef.current?.click()}
                title="پیوست فایل PDF موقت"
                className="inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-xl border border-line bg-subtle/60 px-2.5 text-xs font-medium text-ink-secondary transition-colors hover:border-line-strong hover:bg-subtle hover:text-ink disabled:cursor-not-allowed disabled:opacity-50"
              >
                {uploadingPdf ? (
                  <SpinnerIcon className="h-3.5 w-3.5 text-ai" />
                ) : (
                  <PaperclipIcon className="h-3.5 w-3.5 text-ai" />
                )}
                <span>{uploadingPdf ? "در حال آپلود..." : "پیوست PDF"}</span>
              </button>
              <span
                dir="ltr"
                className="hidden font-mono text-[10px] text-ink-muted sm:inline"
              >
                temp_pdf
              </span>
            </div>

            <button
              type="submit"
              disabled={sending || (!query.trim() && !attachedPdf)}
              aria-label="ارسال پرسش"
              className="inline-flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-full bg-ai text-ai-on shadow-sm transition-all duration-150 hover:bg-ai-hover active:scale-[0.95] disabled:cursor-not-allowed disabled:opacity-45"
            >
              {sending ? (
                <SpinnerIcon className="h-4 w-4" />
              ) : (
                <SendIcon className="h-4 w-4" />
              )}
            </button>
          </div>
        </form>
      </div>

      <ChartModal
        open={Boolean(modalArtifact)}
        title={modalArtifact?.title_fa || ""}
        artifactId={modalArtifact?.artifact_id || ""}
        projectCode={projectCode}
        onClose={() => setModalArtifact(null)}
      />
    </div>
  );
}
