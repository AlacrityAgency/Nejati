"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { AlertTriangleIcon, SparklesIcon } from "./Icons";

interface SurgicalDraftEditorProps {
  projectCode: string;
  artifactId: string;
  initialBody: string;
  missingPrFields: string[];
}

export function SurgicalDraftEditor({
  projectCode,
  artifactId,
  initialBody,
  missingPrFields,
}: SurgicalDraftEditorProps) {
  const [body, setBody] = useState(initialBody);
  const [instruction, setInstruction] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function handleSurgicalEdit(e: React.FormEvent) {
    e.preventDefault();
    if (!instruction.trim()) return;
    setStatusMsg("در حال اعمال اصلاح...");
    try {
      const res = await apiFetch<{ editable_markdown_body: string; tokens_saved_est: number }>(
        `/api/v1/projects/${projectCode}/artifacts/${artifactId}/surgical-edit`,
        {
          method: "POST",
          body: JSON.stringify({
            instruction_fa: instruction,
            flux_edit_patch: instruction,
          }),
        }
      );
      setBody(res.editable_markdown_body);
      setStatusMsg(`اصلاح اعمال شد (صرفه‌جویی: ${res.tokens_saved_est} توکن).`);
      setInstruction("");
    } catch {
      setStatusMsg("خطا در اعمال اصلاح پیش‌نویس.");
    }
  }

  return (
    <div className="rounded-2xl border border-line bg-surface p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="text-sm font-bold text-ink">پیش‌نویس قابل ویرایش</h3>
        <span className="rounded-full bg-subtle px-2.5 py-0.5 text-[11px] font-medium text-ink-secondary">
          بدون ارسال خودکار
        </span>
      </div>

      {missingPrFields.length > 0 && (
        <div className="mb-3 flex items-start gap-2 rounded-xl border border-warn/30 bg-warn-bg p-2.5 text-xs text-warn">
          <AlertTriangleIcon className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <div>
            <strong className="me-1">اطلاعات ناقص:</strong>
            {missingPrFields.join("، ")}
          </div>
        </div>
      )}

      <textarea
        value={body}
        onChange={(e) => setBody(e.target.value)}
        rows={8}
        className="mb-3 w-full rounded-xl border border-line-strong bg-subtle p-3 text-xs leading-relaxed text-ink outline-none transition-colors focus:border-brand"
      />

      <form onSubmit={handleSurgicalEdit} className="flex gap-2">
        <input
          type="text"
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          placeholder="دستور اصلاح بخش مورد نظر..."
          className="flex-1 rounded-xl border border-line-strong bg-subtle px-3 py-2 text-xs text-ink placeholder:text-ink-muted outline-none focus:border-brand"
        />
        <button
          type="submit"
          className="inline-flex items-center gap-1.5 rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
        >
          <SparklesIcon className="h-3.5 w-3.5" />
          <span>اصلاح با دستیار</span>
        </button>
      </form>
      {statusMsg && <p className="mt-2 text-xs text-teal">{statusMsg}</p>}
    </div>
  );
}
