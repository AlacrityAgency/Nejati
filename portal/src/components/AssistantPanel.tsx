"use client";

import { useState } from "react";
import { ChartModal } from "./ChartModal";
import { StructuredAnswer, StructuredAnswerCard } from "./StructuredAnswerCard";

interface ArtifactSummary {
  artifact_id: string;
  artifact_type: string;
  title_fa: string;
}

interface AssistantPanelProps {
  projectCode: string;
  artifacts: ArtifactSummary[];
}

export function AssistantPanel({ projectCode, artifacts }: AssistantPanelProps) {
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState<Array<{ q: string; a: StructuredAnswer }>>([]);
  const [showTable, setShowTable] = useState(false);
  const [modalArtifact, setModalArtifact] = useState<ArtifactSummary | null>(null);

  function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    const sampleAnswer: StructuredAnswer = {
      calculated_numbers: { project_code: projectCode, query },
      document_evidence: [],
      analytical_summary_or_draft: {
        summary_fa: "درخواست ثبت شد و آماده اتصال به موتور تحلیل پروژه است.",
        unverified_items: [],
      },
    };
    setMessages((prev) => [...prev, { q: query, a: sampleAnswer }]);
    setQuery("");
  }

  return (
    <div className="flex h-full flex-col rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b px-4 py-3">
        <h2 className="text-sm font-bold text-slate-900">دستیار هوشمند پروژه ({projectCode})</h2>
        <button
          type="button"
          onClick={() => setShowTable((v) => !v)}
          className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50"
        >
          {showTable ? "نمایش کارت" : "سوئیچ جدول داده"}
        </button>
      </div>

      {/* Zero-token saved artifacts bar */}
      {artifacts.length > 0 && (
        <div className="border-b bg-slate-50 px-3 py-2">
          <div className="mb-1 text-[11px] font-semibold text-slate-600">
            خروجی‌های ذخیره‌شده (بازخوانی ۰-توکن):
          </div>
          <div className="flex flex-wrap gap-1.5">
            {artifacts.map((art) => (
              <button
                key={art.artifact_id}
                type="button"
                onClick={() => setModalArtifact(art)}
                className="rounded-md border border-blue-200 bg-white px-2 py-1 text-xs text-blue-700 hover:bg-blue-50"
              >
                {art.title_fa}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="flex-1 space-y-4 overflow-y-auto p-3">
        {messages.map((m, idx) => (
          <div key={idx} className="space-y-2">
            <div className="rounded-lg bg-slate-100 p-2.5 text-sm font-medium text-slate-900">
              {m.q}
            </div>
            <StructuredAnswerCard answer={m.a} />
          </div>
        ))}
      </div>

      <form onSubmit={handleSend} className="border-t p-3">
        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="سؤال مهندسی ۴D/۵D، خرید یا قراردادی خود را بپرسید..."
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            ارسال
          </button>
        </div>
      </form>

      {modalArtifact && (
        <ChartModal
          open={Boolean(modalArtifact)}
          title={modalArtifact.title_fa}
          artifactId={modalArtifact.artifact_id}
          projectCode={projectCode}
          onClose={() => setModalArtifact(null)}
        />
      )}
    </div>
  );
}
