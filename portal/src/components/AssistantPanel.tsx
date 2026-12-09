"use client";

import { useRef, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { ChartModal } from "./ChartModal";
import { FileTextIcon, PaperclipIcon, SendIcon, SparklesIcon, XIcon } from "./Icons";
import { StructuredAnswer, StructuredAnswerCard } from "./StructuredAnswerCard";
import { SurgicalDraftEditor } from "./SurgicalDraftEditor";

interface ArtifactSummary {
  artifact_id: string;
  artifact_type: string;
  title_fa: string;
}

interface AssistantPanelProps {
  projectCode: string;
  artifacts: ArtifactSummary[];
}

interface ChatMessage {
  q: string;
  attachedPdf?: string | null;
  a: StructuredAnswer;
  draftArtifactId?: string;
  chartArtifactId?: string;
  chartTitleFa?: string;
  offlineResilience?: boolean;
}

const SUGGESTED_PROMPTS = [
  "وضعیت تاخیر اسکلت فاز ۲ و اقلام خرید مرتبط",
  "مقایسه برآورد مصوب و پرداخت‌شده ۵D",
  "بررسی تعارض نسخه‌ها در بندهای تعدیل قرارداد",
  "تهیه پیش‌نویس درخواست خرید میلگرد",
];

export function AssistantPanel({ projectCode, artifacts }: AssistantPanelProps) {
  const [query, setQuery] = useState("");
  const [attachedPdf, setAttachedPdf] = useState<{ name: string; tempId: string } | null>(null);
  const [uploadingPdf, setUploadingPdf] = useState(false);
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [showTable, setShowTable] = useState(false);
  const [modalArtifact, setModalArtifact] = useState<ArtifactSummary | null>(null);
  const [draftOpen, setDraftOpen] = useState(false);
  const [draftBody, setDraftBody] = useState("");
  const [draftArtifactId, setDraftArtifactId] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  async function submitQuestion(text: string) {
    const trimmed = text.trim();
    if ((!trimmed && !attachedPdf) || sending) return;
    const finalQuestion = trimmed || `بررسی فایل ${attachedPdf?.name}`;
    const currentPdf = attachedPdf;

    setSending(true);
    setQuery("");
    setAttachedPdf(null);
    if (fileInputRef.current) fileInputRef.current.value = "";

    try {
      const res = await apiFetch<
        StructuredAnswer & {
          draft_artifact_id?: string;
          chart_artifact_id?: string;
          chart_title_fa?: string;
          offline_resilience?: boolean;
          temp_pdf_used?: boolean;
        }
      >(`/api/v1/projects/${projectCode}/chat`, {
        method: "POST",
        body: JSON.stringify({
          query_fa: finalQuestion,
          temp_pdf_id: currentPdf?.tempId ?? null,
        }),
      });

      setMessages((prev) => [
        ...prev,
        {
          q: finalQuestion,
          attachedPdf: currentPdf?.name ?? null,
          a: {
            calculated_numbers: res.calculated_numbers || {},
            document_evidence: res.document_evidence || [],
            analytical_summary_or_draft: res.analytical_summary_or_draft || {
              summary_fa: "پاسخ دریافت شد.",
              unverified_items: [],
            },
          },
          draftArtifactId: res.draft_artifact_id,
          chartArtifactId: res.chart_artifact_id,
          chartTitleFa: res.chart_title_fa,
          offlineResilience: Boolean(res.offline_resilience),
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          q: finalQuestion,
          attachedPdf: currentPdf?.name ?? null,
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
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  function handleSend(e: React.FormEvent) {
    e.preventDefault();
    void submitQuestion(query);
  }

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingPdf(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`/api/v1/projects/${projectCode}/chat/upload-temp-pdf`, {
        method: "POST",
        body: form,
        credentials: "include",
      });
      if (!res.ok) throw new Error("UPLOAD_FAILED");
      const data = (await res.json()) as { temp_pdf_id: string; file_name: string };
      setAttachedPdf({ name: data.file_name, tempId: data.temp_pdf_id });
    } catch {
      setAttachedPdf(null);
    } finally {
      setUploadingPdf(false);
    }
  }

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-2xl border border-line bg-surface shadow-sm">
      {/* هدر پنل چت */}
      <div className="flex items-center justify-between border-b border-line bg-subtle px-4 py-2.5">
        <div className="flex items-center gap-2">
          <SparklesIcon className="h-4 w-4 text-teal" />
          <h2 className="text-sm font-bold text-ink">دستیار هوشمند</h2>
          <span
            dir="ltr"
            className="rounded border border-line bg-surface px-1.5 py-0.5 font-mono text-[11px] text-ink-secondary"
          >
            {projectCode}
          </span>
        </div>
        <button
          type="button"
          onClick={() => setShowTable((v) => !v)}
          className="rounded-lg border border-line-strong bg-surface px-2.5 py-1 text-xs font-medium text-ink-secondary transition-colors hover:text-ink"
        >
          {showTable ? "نمایش کارت" : "جدول داده"}
        </button>
      </div>

      {/* نوار خروجی‌های آماده (۰ توکن) */}
      {artifacts.length > 0 && (
        <div className="border-b border-line bg-subtle px-3 py-2">
          <div className="mb-1.5 text-[11px] font-semibold text-ink-secondary">خروجی‌های آماده</div>
          <div className="flex flex-wrap gap-1.5">
            {artifacts.map((art) => (
              <button
                key={art.artifact_id}
                type="button"
                onClick={() => setModalArtifact(art)}
                className="rounded-lg border border-brand/25 bg-brand-subtle px-2.5 py-1 text-xs font-medium text-brand transition-colors hover:bg-brand hover:text-brand-on"
              >
                {art.title_fa}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* بدنه گفتگو یا ویرایشگر پیش‌نویس */}
      <div className="flex-1 space-y-4 overflow-y-auto p-3.5">
        {draftOpen ? (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-ink">ویرایش پیش‌نویس</span>
              <button
                type="button"
                onClick={() => setDraftOpen(false)}
                className="rounded-lg border border-line bg-subtle px-2.5 py-1 text-xs text-ink-secondary hover:text-ink"
              >
                بازگشت به چت
              </button>
            </div>
            <SurgicalDraftEditor
              projectCode={projectCode}
              artifactId={draftArtifactId}
              initialBody={draftBody}
              missingPrFields={[]}
            />
          </div>
        ) : messages.length === 0 ? (
          <div className="flex h-full flex-col justify-center gap-3 py-4">
            <div className="flex flex-col items-center text-center">
              <span className="mb-2 flex h-10 w-10 items-center justify-center rounded-2xl bg-teal-bg text-teal">
                <SparklesIcon className="h-5 w-5" />
              </span>
              <div className="text-sm font-bold text-ink">شروع گفتگوی مهندسی</div>
              <p className="mt-1 text-xs text-ink-secondary">
                پرسش خود را بنویسید یا یک فایل PDF پیوست کنید
              </p>
            </div>

            <div className="space-y-2 pt-2">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => void submitQuestion(prompt)}
                  className="w-full rounded-xl border border-line bg-subtle px-3 py-2.5 text-start text-xs font-medium text-ink transition-colors hover:border-brand hover:bg-brand-subtle"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m, idx) => (
            <div key={idx} className="space-y-2.5">
              <div className="rounded-xl border border-line bg-subtle p-3 text-xs font-medium text-ink">
                {m.attachedPdf && (
                  <div className="mb-2 flex items-center justify-between gap-2 rounded-lg border border-line bg-surface px-2.5 py-1.5">
                    <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-brand" dir="ltr">
                      <FileTextIcon className="h-3.5 w-3.5" />
                      {m.attachedPdf}
                    </span>
                    <span className="rounded-full bg-warn-bg px-2 py-0.5 text-[10px] font-semibold text-warn">
                      فایل موقت
                    </span>
                  </div>
                )}
                <p className="leading-relaxed">{m.q}</p>
              </div>
              {showTable ? (
                <div className="rounded-xl border border-line bg-subtle p-3 text-xs text-ink">
                  <pre className="overflow-x-auto" dir="ltr">
                    {JSON.stringify(m.a.calculated_numbers, null, 2)}
                  </pre>
                </div>
              ) : (
                <div className="space-y-2">
                  <StructuredAnswerCard answer={m.a} />
                  {(m.draftArtifactId || m.chartArtifactId) && (
                    <div className="flex flex-wrap justify-end gap-2">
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
                            className="rounded-lg border border-teal/30 bg-teal-bg px-2.5 py-1 text-[11px] font-semibold text-teal transition-colors hover:opacity-90"
                          >
                            مشاهده نمودار
                          </button>
                          <a
                            href={`/api/v1/projects/${projectCode}/artifacts/${m.chartArtifactId}/download?type=xlsx`}
                            className="rounded-lg border border-ok/30 bg-ok-bg px-2.5 py-1 text-[11px] font-semibold text-ok transition-colors hover:opacity-90"
                          >
                            دانلود اکسل ۳-شیته
                          </a>
                        </>
                      )}
                      {m.draftArtifactId && (
                        <button
                          type="button"
                          onClick={() => {
                            setDraftBody(m.a.analytical_summary_or_draft.summary_fa);
                            setDraftArtifactId(m.draftArtifactId || "");
                            setDraftOpen(true);
                          }}
                          className="rounded-lg border border-brand/30 bg-brand-subtle px-2.5 py-1 text-[11px] font-semibold text-brand transition-colors hover:bg-brand hover:text-brand-on"
                        >
                          ویرایش پیش‌نویس
                        </button>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {/* فرم ارسال پیام و پیوست PDF */}
      <form onSubmit={handleSend} className="border-t border-line bg-surface p-3">
        {attachedPdf && (
          <div className="mb-2 flex items-center justify-between rounded-lg border border-warn/30 bg-warn-bg px-2.5 py-1.5 text-xs">
            <div className="flex items-center gap-1.5 truncate text-ink">
              <FileTextIcon className="h-3.5 w-3.5 shrink-0 text-warn" />
              <span className="truncate font-mono text-[11px]" dir="ltr">
                {attachedPdf.name}
              </span>
              <span className="rounded bg-surface px-1.5 py-0.5 text-[10px] font-semibold text-warn">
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
              className="text-ink-secondary hover:text-ink"
            >
              <XIcon className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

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
            disabled={uploadingPdf}
            onClick={() => fileInputRef.current?.click()}
            title="پیوست فایل PDF"
            className="inline-flex shrink-0 items-center gap-1 rounded-xl border border-line-strong bg-subtle px-2.5 py-2 text-xs font-semibold text-brand transition-colors hover:bg-elevated disabled:opacity-50"
          >
            <PaperclipIcon className="h-3.5 w-3.5" />
            <span dir="ltr">{uploadingPdf ? "..." : "PDF"}</span>
          </button>

          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="پرسش مهندسی یا مالی خود را بنویسید..."
            className="min-w-0 flex-1 rounded-xl border border-line-strong bg-subtle px-3 py-2 text-xs text-ink placeholder:text-ink-muted outline-none focus:border-brand"
          />

          <button
            type="submit"
            disabled={sending}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover disabled:opacity-50"
          >
            <SendIcon className="h-3.5 w-3.5" />
            <span>{sending ? "..." : "ارسال"}</span>
          </button>
        </div>
      </form>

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
