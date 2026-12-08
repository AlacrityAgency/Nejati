"""
Project Chat & Temporary Session PDF Upload Router (A1.1)
- POST /api/v1/projects/{code}/chat
- POST /api/v1/projects/{code}/chat/upload-temp-pdf
Strictly enforces require_project_context (403 on cross-project access),
separates temporary session PDFs from official PBIRS/Inbox versions,
and degrades gracefully when LLM provider is offline or budget cap is reached.
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from backend.app.analytics.sql_tools import ProjectAnalyticsDataset, ReadOnlySqlTools
from backend.app.core.dependencies import AuthContext, require_project_context
from backend.app.finops.budget_ledger import BudgetLedgerStore, get_budget_ledger
from backend.app.ingestion.publisher import InMemoryIngestionStore, get_ingestion_store
from backend.app.llm.adapter import LLMProviderUnavailableError
from backend.app.llm.orchestrator import AssistantOrchestrator
from backend.app.llm.tool_runner import ToolRunner
from backend.app.rag.retriever import HybridRetriever
from workers.tasks_ocr_rag import InMemoryRagStore

router = APIRouter(prefix="/api/v1/projects/{code}/chat", tags=["chat"])

# Session-scoped temporary PDF text cache (never mixed into official PBIRS/Inbox versions)
_TEMP_SESSION_PDFS: dict[str, dict[str, Any]] = {}
_RAG_STORE = InMemoryRagStore()


class ChatRequest(BaseModel):
    query_fa: str = Field(..., min_length=1, max_length=4000)
    temp_pdf_id: str | None = None
    euro_rate_ktmn: float = 75.0


def _extract_pdf_text_bytes(raw_bytes: bytes) -> tuple[int, str]:
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=raw_bytes, filetype="pdf")
        pages = [p.get_text("text") or "" for p in doc]
        count = len(pages)
        doc.close()
        return count, "\n".join(pages).strip()
    except Exception:
        return 1, ""


@router.post("/upload-temp-pdf")
async def upload_temp_pdf(
    code: str,
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(require_project_context),
):
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ONLY_PDF_ALLOWED",
        )
    raw = await file.read()
    if len(raw) > 20 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF_TOO_LARGE",
        )
    page_count, text = _extract_pdf_text_bytes(raw)
    temp_id = str(uuid.uuid4())
    _TEMP_SESSION_PDFS[temp_id] = {
        "project_code": code,
        "user_id": ctx.user.user_id,
        "file_name": filename,
        "page_count": page_count,
        "text": text[:12000],
    }
    return {
        "temp_pdf_id": temp_id,
        "file_name": filename,
        "page_count": page_count,
        "temp_session_only": True,
        "extracted_preview": text[:240],
    }


@router.post("")
def project_chat(
    code: str,
    body: ChatRequest,
    ctx: AuthContext = Depends(require_project_context),
    ing_store: InMemoryIngestionStore = Depends(get_ingestion_store),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    active_vid = ing_store.active_version_by_project.get(code) or "v_initial"
    dataset = ProjectAnalyticsDataset(
        version_id=active_vid,
        cutoff_date_miladi=date.today(),
        cutoff_date_jalali="1405-09-15",
        default_euro_rate_ktmn=body.euro_rate_ktmn,
    )
    sql_tools = ReadOnlySqlTools(dataset)
    retriever = HybridRetriever(_RAG_STORE)
    orchestrator = AssistantOrchestrator(ToolRunner(sql_tools, retriever))

    temp_pdf_meta = None
    effective_query = body.query_fa
    if body.temp_pdf_id:
        meta = _TEMP_SESSION_PDFS.get(body.temp_pdf_id)
        if not meta or meta["project_code"] != code or meta["user_id"] != ctx.user.user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="TEMP_PDF_NOT_FOUND",
            )
        temp_pdf_meta = meta
        if meta["text"]:
            effective_query = f"{body.query_fa}\n\n[محتوای فایل موقت نشست ({meta['file_name']})]:\n{meta['text'][:2000]}"

    offline_resilience = False
    try:
        result = orchestrator.handle_query(
            project_code=code,
            version_id=active_vid,
            cutoff_date_jalali=dataset.cutoff_date_jalali,
            default_euro_rate_ktmn=body.euro_rate_ktmn,
            allowed_domains=ctx.allowed_domains or ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"],
            query_fa=effective_query,
            llm_client=None,
        )
    except LLMProviderUnavailableError:
        offline_resilience = True
        result = {
            "calculated_numbers": {"project_code": code, "version_id": active_vid},
            "document_evidence": [],
            "analytical_summary_or_draft": {
                "summary_fa": "سرویس هوش مصنوعی موقتاً در دسترس نیست؛ گزارش‌های PBIRS و خروجی‌های ذخیره‌شده فعال هستند.",
                "unverified_items": [],
            },
        }

    if temp_pdf_meta:
        result.setdefault("document_evidence", []).insert(
            0,
            {
                "file_name": temp_pdf_meta["file_name"],
                "doc_version_label": "فایل موقت نشست",
                "page_count": temp_pdf_meta["page_count"],
                "page_number": 1,
                "clause_or_section_ref": "خارج از نسخه رسمی PBIRS",
                "has_version_conflict": False,
                "snippet": temp_pdf_meta["text"][:220] or "فایل PDF موقت پیوست شد.",
            },
        )

    result["temp_pdf_used"] = bool(temp_pdf_meta)
    result["offline_resilience"] = offline_resilience
    return result
