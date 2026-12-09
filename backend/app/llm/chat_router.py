"""
Project Chat & Temporary Session PDF Upload Router (A1.1)
- POST /api/v1/projects/{code}/chat
- POST /api/v1/projects/{code}/chat/upload-temp-pdf
Strictly enforces require_project_context (403 on cross-project access),
separates temporary session PDFs from official PBIRS/Inbox versions,
and degrades gracefully when LLM provider is offline or budget cap is reached.
"""
from __future__ import annotations

import os
import uuid
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from backend.app.analytics.artifact_store import SavedArtifactRecord, get_artifact_store
from backend.app.analytics.chat_report_builder import (
    build_chat_chart_bundle,
    wants_chart_or_excel,
)
from backend.app.analytics.sql_tools import PostgresSqlTools, ProjectAnalyticsDataset, ReadOnlySqlTools
from backend.app.core.config import get_settings
from backend.app.core.dependencies import AuthContext, require_project_context
from backend.app.finops.budget_ledger import (
    BudgetLedgerStore,
    ProjectBudgetExceededError,
    get_budget_ledger,
)
from backend.app.finops.provider_admin_router import get_provider_store
from backend.app.iam.store import get_iam_store
from backend.app.ingestion.publisher import InMemoryIngestionStore, get_ingestion_store
from backend.app.llm.adapter import IranianLLMClient, LLMProviderUnavailableError
from backend.app.llm.orchestrator import AssistantOrchestrator
from backend.app.llm.tool_runner import ToolRunner
from backend.app.rag.normalizer_fa import TextChunk, chunk_document_pages, normalize_persian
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


def _tables_to_markdown(page: Any) -> str:
    try:
        tables = page.find_tables()
    except Exception:
        return ""
    md_blocks: list[str] = []
    for tbl in getattr(tables, "tables", []) or []:
        rows = tbl.extract() or []
        if not rows:
            continue
        cleaned_rows = [
            [str(cell or "").replace("\n", " ").strip() for cell in row]
            for row in rows
        ]
        header = cleaned_rows[0]
        md_lines = [
            "| " + " | ".join(header) + " |",
            "| " + " | ".join("---" for _ in header) + " |",
        ]
        for r in cleaned_rows[1:]:
            md_lines.append("| " + " | ".join(r) + " |")
        md_blocks.append("\n".join(md_lines))
    return "\n\n".join(md_blocks)


def _extract_pdf_pages_and_tables(raw_bytes: bytes) -> tuple[int, list[tuple[int, str]], str]:
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=raw_bytes, filetype="pdf")
        pages: list[tuple[int, str]] = []
        for idx, page in enumerate(doc, start=1):
            txt = (page.get_text("text") or "").strip()
            tbl_md = _tables_to_markdown(page)
            combined = f"{txt}\n\n{tbl_md}".strip() if tbl_md else txt
            pages.append((idx, combined))
        count = len(pages)
        doc.close()
        full_text = "\n\n".join(p[1] for p in pages if p[1]).strip()
        return count, pages, full_text
    except Exception:
        return 1, [(1, "")], ""


def _rank_temp_pdf_chunks(chunks: list[TextChunk], query_fa: str, top_k: int = 5) -> list[TextChunk]:
    if not chunks:
        return []
    q_tokens = {t for t in normalize_persian(query_fa).split() if len(t) >= 2}
    scored: list[tuple[float, int, TextChunk]] = []
    for idx, ch in enumerate(chunks):
        c_norm = normalize_persian(ch.chunk_text_clean)
        c_tokens = set(c_norm.split())
        overlap = len(q_tokens & c_tokens) if q_tokens else 0
        clause_bonus = 0.5 if ch.clause_or_section_ref else 0.0
        table_bonus = 0.5 if "|" in ch.chunk_text_clean else 0.0
        score = float(overlap) + clause_bonus + table_bonus
        scored.append((score, -idx, ch))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [item[2] for item in scored[:top_k]]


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
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="INVALID_PDF_FILE",
        )
    try:
        page_count, pages, text = _extract_pdf_pages_and_tables(raw)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="INVALID_PDF_FILE",
        )
    chunks = chunk_document_pages(pages)
    temp_id = str(uuid.uuid4())
    _TEMP_SESSION_PDFS[temp_id] = {
        "project_code": code,
        "user_id": ctx.user.user_id,
        "file_name": filename,
        "page_count": page_count,
        "text": text[:40000],
        "chunks": chunks,
    }
    return {
        "temp_pdf_id": temp_id,
        "file_name": filename,
        "page_count": page_count,
        "chunk_count": len(chunks),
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
    iam_store = get_iam_store()
    proj = iam_store.get_project_by_code(code)
    pid = proj.project_id if proj else code
    matching_buckets = [b for (bpid, _), b in ledger.budgets.items() if bpid == pid]
    reserved_receipt = None
    if matching_buckets:
        bucket = matching_buckets[-1]
        try:
            reserved_receipt = ledger.reserve_call(
                project_id=pid,
                period_key=bucket.period_key,
                user_id=ctx.user.user_id,
                estimated_max_micros=500,
                call_category="CHAT",
            )
        except ProjectBudgetExceededError:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="PROJECT_BUDGET_EXCEEDED",
            )

    allowed_domains = ctx.allowed_domains or ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"]
    settings = get_settings()
    dataset = ProjectAnalyticsDataset(
        version_id=active_vid,
        cutoff_date_miladi=date.today(),
        cutoff_date_jalali="1405-09-15",
        default_euro_rate_ktmn=body.euro_rate_ktmn,
    )
    if (
        not settings.use_postgres_store
        and settings.app_env == "development"
        and not os.getenv("PYTEST_CURRENT_TEST")
        and code == "proj_01"
    ):
        today = date.today()
        dataset.bim_elements = {
            "E-STR-101": {"revit_element_id": "E-STR-101", "discipline_group": "STR"},
            "E-STR-102": {"revit_element_id": "E-STR-102", "discipline_group": "STR"},
            "E-STR-103": {"revit_element_id": "E-STR-103", "discipline_group": "STR"},
        }
        dataset.element_daily_cashflow = [
            {"revit_element_id": "E-STR-101", "date_miladi": today - timedelta(days=28), "periodic_cashflow_mrls": 1850.0},
            {"revit_element_id": "E-STR-102", "date_miladi": today - timedelta(days=21), "periodic_cashflow_mrls": 2420.0},
            {"revit_element_id": "E-STR-103", "date_miladi": today - timedelta(days=14), "periodic_cashflow_mrls": 3180.0},
            {"revit_element_id": "E-STR-101", "date_miladi": today - timedelta(days=7), "periodic_cashflow_mrls": 2760.0},
            {"revit_element_id": "E-STR-102", "date_miladi": today, "periodic_cashflow_mrls": 3640.0},
        ]
        dataset.schedule_activities = {
            "ACT-101": {
                "activity_uid": "ACT-101",
                "wbs_code": "1.2.1",
                "task_name": "فونداسیون و آرماتوربندی زون A",
                "planned_pct_at_cutoff": 85.0,
                "actual_pct_at_cutoff": 62.5,
                "total_float_days": -12,
                "is_critical_verified": True,
            },
            "ACT-204": {
                "activity_uid": "ACT-204",
                "wbs_code": "1.3.4",
                "task_name": "اسکلت فلزی و اتصالات طبقه سوم",
                "planned_pct_at_cutoff": 70.0,
                "actual_pct_at_cutoff": 48.0,
                "total_float_days": -7,
                "is_critical_verified": True,
            },
        }
        dataset.bim_5d_cost_ledger = {
            "BOQ-01": {
                "boq_row_code": "BOQ-01",
                "item_description_fa": "بتن‌ریزی فونداسیون و شمع‌ها",
                "unit_name": "میلیون ریال",
                "approved_amount_mrls": 4850.0,
                "paid_amount_mrls": 4120.0,
            },
            "BOQ-02": {
                "boq_row_code": "BOQ-02",
                "item_description_fa": "سازه فلزی و اتصالات پیچ‌ومهره‌ای",
                "unit_name": "میلیون ریال",
                "approved_amount_mrls": 6920.0,
                "paid_amount_mrls": 5340.0,
            },
            "BOQ-03": {
                "boq_row_code": "BOQ-03",
                "item_description_fa": "سقف عرشه فولادی و بتن سقف",
                "unit_name": "میلیون ریال",
                "approved_amount_mrls": 3480.0,
                "paid_amount_mrls": 2910.0,
            },
        }
    sql_tools: Any = (
        PostgresSqlTools(code, active_vid, allowed_domains)
        if settings.use_postgres_store
        else ReadOnlySqlTools(dataset)
    )
    retriever = HybridRetriever(_RAG_STORE)
    orchestrator = AssistantOrchestrator(ToolRunner(sql_tools, retriever))

    active_provider = get_provider_store().get_active()
    llm_client = (
        IranianLLMClient(active_provider, settings.provider_key_enc_secret)
        if active_provider is not None
        else None
    )

    temp_pdf_meta = None
    top_temp_chunks: list[TextChunk] = []
    effective_query = body.query_fa
    if body.temp_pdf_id:
        meta = _TEMP_SESSION_PDFS.get(body.temp_pdf_id)
        if not meta or meta["project_code"] != code or meta["user_id"] != ctx.user.user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="TEMP_PDF_NOT_FOUND",
            )
        temp_pdf_meta = meta
        top_temp_chunks = _rank_temp_pdf_chunks(meta.get("chunks") or [], body.query_fa, top_k=5)
        if top_temp_chunks:
            packed_temp = "\n\n".join(
                f"[صفحه {ch.page_number}"
                + (f" | {ch.clause_or_section_ref}" if ch.clause_or_section_ref else "")
                + f"]:\n{ch.chunk_text_clean}"
                for ch in top_temp_chunks
            )
            effective_query = f"{body.query_fa}\n\n[قطعات مرتبط فایل موقت نشست ({meta['file_name']})]:\n{packed_temp}"
        elif meta["text"]:
            effective_query = f"{body.query_fa}\n\n[محتوای فایل موقت نشست ({meta['file_name']})]:\n{meta['text'][:2000]}"

    offline_resilience = False
    try:
        result = orchestrator.handle_query(
            project_code=code,
            version_id=active_vid,
            cutoff_date_jalali=dataset.cutoff_date_jalali,
            default_euro_rate_ktmn=body.euro_rate_ktmn,
            allowed_domains=allowed_domains,
            query_fa=effective_query,
            llm_client=llm_client,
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
        if top_temp_chunks:
            for ch in reversed(top_temp_chunks[:3]):
                result.setdefault("document_evidence", []).insert(
                    0,
                    {
                        "file_name": temp_pdf_meta["file_name"],
                        "doc_version_label": "فایل موقت نشست",
                        "page_count": temp_pdf_meta["page_count"],
                        "page_number": ch.page_number,
                        "clause_or_section_ref": ch.clause_or_section_ref or "خارج از نسخه رسمی PBIRS",
                        "has_version_conflict": False,
                        "snippet": ch.chunk_text_clean[:240],
                    },
                )
        else:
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

    if reserved_receipt is not None:
        ledger.settle_call(
            reserved_receipt.receipt_id,
            provider_in_tokens=200,
            provider_out_tokens=100,
            ttft_ms=50,
            total_latency_ms=120,
        )

    summary_body = result.get("analytical_summary_or_draft", {}).get("summary_fa", "")
    draft_id = str(uuid.uuid4())
    draft_domain = ctx.allowed_domains[0] if ctx.allowed_domains else "4D_PLANNING"
    get_artifact_store().save(
        SavedArtifactRecord(
            artifact_id=draft_id,
            project_code=code,
            version_id=active_vid,
            created_by=ctx.user.user_id,
            data_domain=draft_domain,
            artifact_type="LETTER_DRAFT",
            title_fa=f"پیش‌نویس پاسخ: {body.query_fa[:40]}",
            applied_filters_json={"query_fa": body.query_fa},
            source_citations_json=result.get("document_evidence", []),
            editable_markdown_body=summary_body,
            missing_pr_fields=result.get("analytical_summary_or_draft", {}).get("unverified_items", []),
        )
    )

    result["draft_artifact_id"] = draft_id
    if wants_chart_or_excel(body.query_fa):
        chart_info = build_chat_chart_bundle(
            project_code=code,
            version_id=active_vid,
            cutoff_date_jalali=dataset.cutoff_date_jalali,
            created_by=ctx.user.user_id,
            data_domain=draft_domain,
            query_fa=body.query_fa,
            calculated_numbers=result.get("calculated_numbers") or {},
        )
        result.update(chart_info)

    result["temp_pdf_used"] = bool(temp_pdf_meta)
    result["offline_resilience"] = offline_resilience
    return result
