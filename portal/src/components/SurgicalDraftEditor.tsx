"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api-client";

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
    setStatusMsg("در حال اعمال اصلاح جراحی...");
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
      setStatusMsg(`اصلاح اعمال شد (صرفه‌جویی برآوردی: ${res.tokens_saved_est} توکن).`);
      setInstruction("");
    } catch {
      setStatusMsg("خطا در اعمال اصلاح جراحی.");
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-2 text-sm font-bold text-slate-900">
        ویرایشگر پیش‌نویس (فاقد ارسال خودکار)
      </h3>

      {missingPrFields.length > 0 && (
        <div className="mb-3 rounded-lg bg-amber-50 p-2.5 text-xs text-amber-900">
          <strong>اطلاعات ناقص نیازمند تکمیل:</strong> {missingPrFields.join("، ")}
        </div>
      )}

      <textarea
        value={body}
        onChange={(e) => setBody(e.target.value)}
        rows={8}
        className="mb-3 w-full rounded-lg border border-slate-300 p-2.5 text-xs text-slate-800"
      />

      <form onSubmit={handleSurgicalEdit} className="flex gap-2">
        <input
          type="text"
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          placeholder="دستور اصلاح جراحی (مثلاً فقط تاریخ تحویل را به ۳۰ آذر تغییر بده)"
          className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
        />
        <button
          type="submit"
          className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
        >
          اصلاح جراحی با دستیار
        </button>
      </form>
      {statusMsg && <p className="mt-2 text-xs text-slate-600">{statusMsg}</p>}
    </div>
  );
}
