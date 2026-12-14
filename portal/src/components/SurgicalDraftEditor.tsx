"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import {
  AlertTriangleIcon,
  CheckIcon,
  CopyIcon,
  EyeIcon,
  FileTextIcon,
  RotateCcwIcon,
  SparklesIcon,
} from "./Icons";
import { RichMarkdown } from "./RichMarkdown";
import { Badge, Button, Input, SegmentedControl, StatusBanner, Textarea } from "./ui/Primitives";

export type SourceCitationInput =
  | string
  | {
      file_name?: string;
      doc_version_label?: string;
      page_number?: number;
      clause_or_section_ref?: string | null;
      snippet?: string;
    };

interface SurgicalDraftEditorProps {
  projectCode: string;
  artifactId: string;
  initialBody: string;
  missingPrFields: string[];
  sourceCitations?: SourceCitationInput[];
  artifactType?: string;
  onArtifactUpdated?: (newArtifactId: string, newBody: string) => void;
}

type EditorMode = "edit" | "preview";

function formatCitationLabel(item: SourceCitationInput): string {
  if (typeof item === "string") return item;
  const parts: string[] = [];
  if (item.file_name) parts.push(item.file_name);
  if (item.doc_version_label) parts.push(item.doc_version_label);
  if (item.page_number !== undefined) parts.push(`ص ${formatPersianNumber(item.page_number)}`);
  if (item.clause_or_section_ref) parts.push(item.clause_or_section_ref);
  return parts.join(" · ") || "ارجاع سندی";
}

function mapArtifactTypeLabel(artifactType?: string): string {
  switch (artifactType) {
    case "PURCHASE_REQ_DRAFT":
      return "پیش‌نویس درخواست خرید";
    case "LETTER_DRAFT":
      return "پیش‌نویس نامه / گزارش";
    default:
      return "پیش‌نویس قابل ویرایش";
  }
}

export function SurgicalDraftEditor({
  projectCode,
  artifactId,
  initialBody,
  missingPrFields,
  sourceCitations = [],
  artifactType,
  onArtifactUpdated,
}: SurgicalDraftEditorProps) {
  const [currentArtifactId, setCurrentArtifactId] = useState(artifactId);
  const [body, setBody] = useState(initialBody);
  const [mode, setMode] = useState<EditorMode>("preview");
  const [instruction, setInstruction] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [tokensSaved, setTokensSaved] = useState<number | null>(null);
  const [copied, setCopied] = useState(false);
  const [status, setStatus] = useState<{ tone: "ok" | "err" | "info"; text: string } | null>(null);

  useEffect(() => {
    setCurrentArtifactId(artifactId);
    setBody(initialBody);
    setTokensSaved(null);
    setStatus(null);
  }, [initialBody, artifactId]);

  async function handleSurgicalEdit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = instruction.trim();
    if (!trimmed || submitting || !currentArtifactId) return;
    setSubmitting(true);
    setStatus(null);
    try {
      const res = await apiFetch<{
        artifact_id?: string;
        editable_markdown_body: string;
        tokens_saved_est: number;
      }>(`/api/v1/projects/${projectCode}/artifacts/${currentArtifactId}/surgical-edit`, {
        method: "POST",
        body: JSON.stringify({
          instruction_fa: trimmed,
          flux_edit_patch: trimmed,
        }),
      });
      const nextId = res.artifact_id || currentArtifactId;
      setCurrentArtifactId(nextId);
      setBody(res.editable_markdown_body);
      setTokensSaved(res.tokens_saved_est);
      if (onArtifactUpdated) {
        onArtifactUpdated(nextId, res.editable_markdown_body);
      }
      setStatus({
        tone: "ok",
        text: `اصلاح موضعی با موفقیت اعمال شد (${formatPersianNumber(res.tokens_saved_est)} توکن صرفه‌جویی).`,
      });
      setInstruction("");
    } catch {
      setStatus({
        tone: "err",
        text: "خطا در اعمال اصلاح پیش‌نویس. اتصال یا شناسه فایل را بررسی کنید.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(body);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setStatus({ tone: "err", text: "امکان کپی در کلیپ‌بورد وجود نداشت." });
    }
  }

  function handleReset() {
    setBody(initialBody);
    setStatus({ tone: "info", text: "متن به نسخه اولیه پیش‌نویس بازنشانی شد." });
  }

  return (
    <div className="space-y-3 rounded-2xl border border-line bg-surface p-3.5 shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <SegmentedControl<EditorMode>
            ariaLabel="حالت نمایش پیش‌نویس"
            value={mode}
            onChange={setMode}
            options={[
              { value: "preview", label: "نمای سند", icon: <EyeIcon className="h-3.5 w-3.5" /> },
              { value: "edit", label: "ویرایش متن خام", icon: <FileTextIcon className="h-3.5 w-3.5" /> },
            ]}
          />
          {artifactType && (
            <Badge tone="ai">{mapArtifactTypeLabel(artifactType)}</Badge>
          )}
          {tokensSaved !== null && (
            <Badge tone="ok" dot>
              <span className="metric-num">{formatPersianNumber(tokensSaved)} توکن صرفه‌جویی</span>
            </Badge>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          <Button
            size="xs"
            variant="ghost"
            onClick={() => void handleCopy()}
            icon={copied ? <CheckIcon className="h-3.5 w-3.5 text-ok" /> : <CopyIcon className="h-3.5 w-3.5" />}
          >
            {copied ? "کپی شد" : "کپی متن"}
          </Button>
          <Button
            size="xs"
            variant="ghost"
            disabled={body === initialBody}
            onClick={handleReset}
            icon={<RotateCcwIcon className="h-3.5 w-3.5" />}
          >
            بازنشانی
          </Button>
        </div>
      </div>

      {missingPrFields.length > 0 && (
        <div className="space-y-1.5 rounded-xl border border-warn/25 bg-warn-bg p-3 text-xs">
          <div className="flex items-center gap-1.5 font-semibold text-warn">
            <AlertTriangleIcon className="h-4 w-4 shrink-0" />
            <span>چک‌لیست اطلاعات ناقص نیازمند تکمیل پیش از تایید نهایی:</span>
          </div>
          <ul className="space-y-1 ps-5 text-ink">
            {missingPrFields.map((field, idx) => (
              <li key={`${field}-${idx}`} className="list-disc leading-5">
                {field}
              </li>
            ))}
          </ul>
        </div>
      )}

      {sourceCitations.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-line bg-subtle/40 px-3 py-2 text-[11px]">
          <span className="font-semibold text-ink-secondary">مبنای سندی:</span>
          {sourceCitations.map((cit, idx) => (
            <span
              key={idx}
              className="rounded-md border border-line bg-surface px-2 py-0.5 text-ink-secondary"
            >
              {formatCitationLabel(cit)}
            </span>
          ))}
        </div>
      )}

      {mode === "edit" ? (
        <Textarea
          value={body}
          onChange={(e) => setBody(e.target.value)}
          rows={10}
          className="ltr-island min-h-[220px] resize-y bg-subtle/40 font-mono text-xs leading-7"
          placeholder="متن پیش‌نویس..."
        />
      ) : (
        <div className="min-h-[220px] rounded-xl border border-line bg-subtle/30 p-4">
          {body ? (
            <RichMarkdown content={body} />
          ) : (
            <p className="text-xs text-ink-muted">متنی برای پیش‌نمایش وجود ندارد.</p>
          )}
        </div>
      )}

      <form onSubmit={(e) => void handleSurgicalEdit(e)} className="flex flex-col gap-2 sm:flex-row">
        <Input
          type="text"
          value={instruction}
          disabled={submitting}
          onChange={(e) => setInstruction(e.target.value)}
          placeholder="دستور اصلاح دقیق بخش مورد نظر (مثلاً: بند ۲ را با تاریخ جدید به‌روزرسانی کن)..."
          className="flex-1 text-xs"
        />
        <Button
          type="submit"
          variant="ai"
          size="md"
          loading={submitting}
          disabled={submitting || !instruction.trim()}
          icon={<SparklesIcon className="h-3.5 w-3.5" />}
          className="shrink-0"
        >
          اصلاح با دستیار
        </Button>
      </form>

      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line-subtle bg-subtle/50 px-3 py-1.5 text-[11px] text-ink-muted">
        <span>
          «برداشت تحلیلی / پیش‌نویس جهت تأیید انسانی؛ بدون ارسال خودکار و فاقد اثر حقوقی قطعی.»
        </span>
        <span dir="ltr" className="ltr-island font-mono text-[10px]">
          {currentArtifactId}
        </span>
      </div>

      {status && (
        <StatusBanner
          tone={status.tone}
          message={status.text}
          onDismiss={() => setStatus(null)}
        />
      )}
    </div>
  );
}
