"""
Project Chat & Temporary Session PDF Upload Router (A1.1)
- POST /api/v1/projects/{code}/chat
- POST /api/v1/projects/{code}/chat/upload-temp-pdf
Strictly enforces require_project_context (403 on cross-project access),
separates temporary session PDFs from official PBIRS/Inbox versions,
and degrades gracefully when LLM provider is offline or budget cap is reached.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from datetime import UTC, date, datetime, timedelta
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
from backend.app.llm.adapter import IranianLLMClient
from backend.app.llm.intent_router import route_intent
from backend.app.llm.orchestrator import AssistantOrchestrator
from backend.app.llm.tool_runner import ToolRunner
from backend.app.rag.normalizer_fa import TextChunk, chunk_document_pages, normalize_persian
from backend.app.rag.retriever import HybridRetriever
from flux_core.retrieval import count_tokens_offline
from workers.tasks_ocr_rag import get_rag_store

router = APIRouter(prefix="/api/v1/projects/{code}/chat", tags=["chat"])

# Session-scoped temporary PDF text cache (never mixed into official PBIRS/Inbox versions)
_TEMP_SESSION_PDFS: dict[str, dict[str, Any]] = {}
_RAG_STORE = get_rag_store()
# Per-project, per-user chat history cache: keyed by (project_code, user_id)
_CHAT_HISTORY: dict[tuple[str, str], list[dict[str, Any]]] = {}


class ChatRequest(BaseModel):
    query_fa: str = Field(..., min_length=1, max_length=4000)
    temp_pdf_id: str | None = None
    euro_rate_ktmn: float | None = None


def _as_uuid_or_none(val: str | None) -> str | None:
    if not val:
        return None
    try:
        return str(uuid.UUID(str(val)))
    except (ValueError, TypeError):
        return None


def _load_pg_version_params(project_code: str, version_id: str) -> tuple[str | None, float | None]:
    vid_uuid = _as_uuid_or_none(version_id)
    if not vid_uuid:
        return None, None
    from sqlalchemy import text
    from sqlalchemy.orm import sessionmaker

    from backend.app.core.db import get_sync_engine, validate_project_schema

    schema = validate_project_schema(project_code)
    SessionLocal = sessionmaker(bind=get_sync_engine(), expire_on_commit=False)
    with SessionLocal() as s:
        row = s.execute(
            text(
                f"SELECT cutoff_date_jalali, default_euro_rate_ktmn "
                f"FROM {schema}.data_versions WHERE version_id = CAST(:vid AS uuid)"
            ),
            {"vid": vid_uuid},
        ).fetchone()
        if not row:
            return None, None
        return (
            str(row.cutoff_date_jalali) if row.cutoff_date_jalali else None,
            float(row.default_euro_rate_ktmn) if row.default_euro_rate_ktmn is not None else None,
        )


def _persist_chat_turn_pg(
    project_code: str,
    user_id: str,
    version_id: str,
    user_payload: dict[str, Any],
    assistant_payload: dict[str, Any],
    receipt_id: str | None,
    artifact_ids: list[str],
) -> None:
    uid_uuid = _as_uuid_or_none(user_id)
    if not uid_uuid:
        return
    from sqlalchemy import text
    from sqlalchemy.orm import sessionmaker

    from backend.app.core.db import get_sync_engine, validate_project_schema

    schema = validate_project_schema(project_code)
    vid_uuid = _as_uuid_or_none(version_id)
    rid_uuid = _as_uuid_or_none(receipt_id)
    valid_art_ids = [a for a in (_as_uuid_or_none(aid) for aid in artifact_ids) if a]

    SessionLocal = sessionmaker(bind=get_sync_engine(), expire_on_commit=False)
    with SessionLocal() as s, s.begin():
        sess_row = s.execute(
            text(
                f"SELECT session_id FROM {schema}.chat_sessions "
                "WHERE user_id = CAST(:uid AS uuid) ORDER BY updated_at DESC LIMIT 1"
            ),
            {"uid": uid_uuid},
        ).fetchone()
        if sess_row:
            session_id = str(sess_row.session_id)
            s.execute(
                text(
                    f"UPDATE {schema}.chat_sessions SET updated_at = NOW() "
                    "WHERE session_id = CAST(:sid AS uuid)"
                ),
                {"sid": session_id},
            )
        else:
            session_id = str(uuid.uuid4())
            title = str(user_payload.get("query_fa") or "گفتگو")[:190]
            s.execute(
                text(
                    f"INSERT INTO {schema}.chat_sessions (session_id, user_id, title_fa) "
                    "VALUES (CAST(:sid AS uuid), CAST(:uid AS uuid), :title)"
                ),
                {"sid": session_id, "uid": uid_uuid, "title": title},
            )

        s.execute(
            text(
                f"INSERT INTO {schema}.chat_messages "
                "(message_id, session_id, version_id, role, content_structured_json, receipt_id, artifact_ids) "
                "VALUES (CAST(:mid AS uuid), CAST(:sid AS uuid), CAST(:vid AS uuid), 'USER', "
                "CAST(:body AS jsonb), NULL, '{}')"
            ),
            {
                "mid": str(uuid.uuid4()),
                "sid": session_id,
                "vid": vid_uuid,
                "body": json.dumps(user_payload, ensure_ascii=False),
            },
        )
        s.execute(
            text(
                f"INSERT INTO {schema}.chat_messages "
                "(message_id, session_id, version_id, role, content_structured_json, receipt_id, artifact_ids) "
                "VALUES (CAST(:mid AS uuid), CAST(:sid AS uuid), CAST(:vid AS uuid), 'ASSISTANT', "
                "CAST(:body AS jsonb), CAST(:rid AS uuid), CAST(:aids AS uuid[]))"
            ),
            {
                "mid": str(uuid.uuid4()),
                "sid": session_id,
                "vid": vid_uuid,
                "body": json.dumps(assistant_payload, ensure_ascii=False),
                "rid": rid_uuid,
                "aids": valid_art_ids,
            },
        )


def _load_chat_history_pg(project_code: str, user_id: str) -> list[dict[str, Any]]:
    uid_uuid = _as_uuid_or_none(user_id)
    if not uid_uuid:
        return []
    from sqlalchemy import text
    from sqlalchemy.orm import sessionmaker

    from backend.app.core.db import get_sync_engine, validate_project_schema

    schema = validate_project_schema(project_code)
    SessionLocal = sessionmaker(bind=get_sync_engine(), expire_on_commit=False)
    with SessionLocal() as s:
        rows = s.execute(
            text(
                f"SELECT m.message_id, m.role, m.version_id, m.content_structured_json, "
                f"m.artifact_ids, m.created_at "
                f"FROM {schema}.chat_messages m "
                f"JOIN {schema}.chat_sessions s ON s.session_id = m.session_id "
                "WHERE s.user_id = CAST(:uid AS uuid) "
                "ORDER BY m.created_at ASC"
            ),
            {"uid": uid_uuid},
        ).fetchall()
        items: list[dict[str, Any]] = []
        for r in rows:
            content = dict(r.content_structured_json or {})
            items.append(
                {
                    "message_id": str(r.message_id),
                    "role": r.role,
                    "version_id": str(r.version_id) if r.version_id else None,
                    "content": content,
                    "query_fa": content.get("query_fa"),
                    "summary_fa": (content.get("analytical_summary_or_draft") or {}).get("summary_fa"),
                    "draft_artifact_id": content.get("draft_artifact_id"),
                    "artifact_ids": [str(a) for a in (r.artifact_ids or [])],
                    "created_at": r.created_at.isoformat() if r.created_at else "",
                }
            )
        return items


def _clear_chat_history_pg(project_code: str, user_id: str) -> None:
    uid_uuid = _as_uuid_or_none(user_id)
    if not uid_uuid:
        return
    from sqlalchemy import text
    from sqlalchemy.orm import sessionmaker

    from backend.app.core.db import get_sync_engine, validate_project_schema

    schema = validate_project_schema(project_code)
    SessionLocal = sessionmaker(bind=get_sync_engine(), expire_on_commit=False)
    with SessionLocal() as s, s.begin():
        s.execute(
            text(f"DELETE FROM {schema}.chat_sessions WHERE user_id = CAST(:uid AS uuid)"),
            {"uid": uid_uuid},
        )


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


@router.get("/history")
def get_chat_history(
    code: str,
    ctx: AuthContext = Depends(require_project_context),
):
    settings = get_settings()
    if settings.use_postgres_store:
        items = _load_chat_history_pg(code, ctx.user.user_id)
    else:
        items = list(_CHAT_HISTORY.get((code, ctx.user.user_id), []))
    return {"project_code": code, "items": items}


@router.delete("/history")
def clear_chat_history(
    code: str,
    ctx: AuthContext = Depends(require_project_context),
):
    _CHAT_HISTORY.pop((code, ctx.user.user_id), None)
    if get_settings().use_postgres_store:
        _clear_chat_history_pg(code, ctx.user.user_id)
    return {"status": "CLEARED"}


@router.post("")
def project_chat(
    code: str,
    body: ChatRequest,
    ctx: AuthContext = Depends(require_project_context),
    ing_store: InMemoryIngestionStore = Depends(get_ingestion_store),
    ledger: BudgetLedgerStore = Depends(get_budget_ledger),
):
    t_start = time.perf_counter()
    active_vid = ing_store.active_version_by_project.get(code) or "v_initial"
    active_ver = ing_store.get_version(active_vid) if active_vid else None
    settings = get_settings()

    pg_cutoff, pg_euro = (
        _load_pg_version_params(code, active_vid)
        if settings.use_postgres_store
        else (None, None)
    )
    cutoff_jalali = (
        (active_ver.cutoff_date_jalali if active_ver and active_ver.cutoff_date_jalali else None)
        or pg_cutoff
        or "1405-09-15"
    )
    default_euro = float(
        getattr(active_ver, "default_euro_rate_ktmn", None) or pg_euro or 75.0
    )
    resolved_euro = float(body.euro_rate_ktmn) if body.euro_rate_ktmn is not None else default_euro

    iam_store = get_iam_store()
    proj = iam_store.get_project_by_code(code)
    pid = proj.project_id if proj else code
    active_provider = get_provider_store().get_active()
    decision = route_intent(body.query_fa)

    matching_buckets = [b for (bpid, _), b in ledger.budgets.items() if bpid == pid]
    reserved_receipt = None
    if matching_buckets:
        bucket = matching_buckets[-1]
        raw_est = max(1, count_tokens_offline(body.query_fa))
        model_name = (
            (
                active_provider.fast_model_name
                if decision.model_tier == "fast"
                else active_provider.primary_model_name
            )
            if active_provider is not None
            else "offline"
        )
        try:
            reserved_receipt = ledger.reserve_call(
                project_id=pid,
                period_key=bucket.period_key,
                user_id=ctx.user.user_id,
                estimated_max_micros=500,
                call_category="CHAT",
                provider_code=active_provider.provider_code if active_provider else "offline",
                model_name=model_name,
                rate_in_micros_per_1k=active_provider.rate_in_micros_per_1k if active_provider else 1000,
                rate_out_micros_per_1k=active_provider.rate_out_micros_per_1k if active_provider else 2000,
                raw_baseline_in_local=raw_est,
                flux_rendered_in_local=raw_est,
            )
        except ProjectBudgetExceededError:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="PROJECT_BUDGET_EXCEEDED",
            )

    allowed_domains = ctx.allowed_domains or ["4D_PLANNING", "5D_COST", "PROCUREMENT", "CONTRACTS_DOCS"]
    dataset = ProjectAnalyticsDataset(
        version_id=active_vid,
        cutoff_date_miladi=date.today(),
        cutoff_date_jalali=cutoff_jalali,
        default_euro_rate_ktmn=resolved_euro,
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
        dataset.procurement_items = {
            "PR-301": {
                "procurement_item_id": "PR-301",
                "item_title_fa": "میلگرد آرماتور آجدار A3 سایز ۲۲ (زون A)",
                "required_qty": 120.0,
                "unit_name": "تن",
                "delivery_status": "OVERDUE",
            },
            "PR-302": {
                "procurement_item_id": "PR-302",
                "item_title_fa": "اتصالات پیچ‌ومهره‌ای پرمقاومت گرید ۱۰.۹",
                "required_qty": 18.5,
                "unit_name": "تن",
                "delivery_status": "PENDING_SHIPMENT",
            },
        }
        dataset.procurement_activity_links = [
            {"procurement_item_id": "PR-301", "activity_uid": "ACT-101", "is_verified": True},
            {"procurement_item_id": "PR-302", "activity_uid": "ACT-204", "is_verified": False},
        ]
        dataset.activity_boq_links = [
            {"activity_uid": "ACT-101", "boq_row_code": "BOQ-01", "allocation_ratio": 1.0, "is_verified": True},
            {"activity_uid": "ACT-204", "boq_row_code": "BOQ-02", "allocation_ratio": 1.0, "is_verified": False},
        ]
        dataset.version_documents = {
            "DOC-ADD-03": {
                "version_doc_id": "DOC-ADD-03",
                "file_name": "Contract_Addendum_03.pdf",
                "doc_version_label": "Addendum-03",
            },
        }
        dataset.procurement_evidence_links = [
            {
                "procurement_item_id": "PR-301",
                "version_doc_id": "DOC-ADD-03",
                "page_number": 1,
                "clause_ref": "ماده ۵",
                "is_verified": True,
            },
        ]
    sql_tools: Any = (
        PostgresSqlTools(code, active_vid, allowed_domains)
        if settings.use_postgres_store
        else ReadOnlySqlTools(dataset)
    )
    rag_store = get_rag_store()
    retriever = HybridRetriever(rag_store)
    orchestrator = AssistantOrchestrator(ToolRunner(sql_tools, retriever))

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
            if reserved_receipt is not None:
                ledger.release_reservation(
                    pid,
                    reserved_receipt.period_key,
                    reserved_receipt.reserved_micros,
                    receipt_id=reserved_receipt.receipt_id,
                )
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

    result = orchestrator.handle_query(
        project_code=code,
        version_id=active_vid,
        cutoff_date_jalali=dataset.cutoff_date_jalali,
        default_euro_rate_ktmn=resolved_euro,
        allowed_domains=allowed_domains,
        query_fa=effective_query,
        llm_client=llm_client,
    )
    offline_resilience = bool(result.get("offline_resilience", False))
    llm_status = str(
        result.get("llm_status")
        or ("OFFLINE_RESILIENCE" if offline_resilience else ("OFFLINE_NO_PROVIDER" if llm_client is None else "LIVE_OK"))
    )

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

    usage = result.pop("usage", None)
    telemetry = result.pop("_telemetry", None) or {}
    ttft_ms = int(telemetry.get("ttft_ms", 0))
    total_latency_ms = int(telemetry.get("total_latency_ms") or int((time.perf_counter() - t_start) * 1000))

    if offline_resilience or llm_client is None:
        tokens_in, tokens_out = 0, 0
        if reserved_receipt is not None:
            ledger.release_reservation(
                pid,
                reserved_receipt.period_key,
                reserved_receipt.reserved_micros,
                receipt_id=reserved_receipt.receipt_id,
            )
    elif isinstance(usage, dict) and (
        usage.get("prompt_tokens") is not None or usage.get("completion_tokens") is not None
    ):
        tokens_in = int(usage.get("prompt_tokens") or 0)
        tokens_out = int(usage.get("completion_tokens") or 0)
        if reserved_receipt is not None:
            ledger.settle_call(
                reserved_receipt.receipt_id,
                provider_in_tokens=tokens_in,
                provider_out_tokens=tokens_out,
                ttft_ms=ttft_ms,
                total_latency_ms=total_latency_ms,
                reserved_micros=reserved_receipt.reserved_micros,
            )
    else:
        tokens_in, tokens_out = 0, 0
        if reserved_receipt is not None:
            ledger.mark_unknown(
                reserved_receipt.receipt_id,
                total_latency_ms=total_latency_ms,
                reserved_micros=reserved_receipt.reserved_micros,
            )

    pr_draft = result.get("purchase_req_draft")
    summary_body = result.get("analytical_summary_or_draft", {}).get("summary_fa", "")
    if pr_draft:
        draft_artifact_type = "PURCHASE_REQ_DRAFT"
        draft_body = pr_draft["markdown_body"]
        draft_title = f"پیش‌نویس درخواست خرید: {str(pr_draft.get('item_title_fa') or body.query_fa)[:40]}"
        real_missing_pr = list(result.get("missing_pr_fields") or pr_draft.get("missing_pr_fields") or [])
        draft_domain = "PROCUREMENT" if "PROCUREMENT" in allowed_domains else (allowed_domains[0] if allowed_domains else "4D_PLANNING")
    else:
        draft_artifact_type = "LETTER_DRAFT"
        draft_body = summary_body
        draft_title = f"پیش‌نویس پاسخ: {body.query_fa[:40]}"
        real_missing_pr = list(result.get("analytical_summary_or_draft", {}).get("unverified_items", []))
        draft_domain = allowed_domains[0] if allowed_domains else "4D_PLANNING"

    draft_id = str(uuid.uuid4())
    citations = list(result.get("document_evidence", []))
    get_artifact_store().save(
        SavedArtifactRecord(
            artifact_id=draft_id,
            project_code=code,
            version_id=active_vid,
            created_by=ctx.user.user_id,
            data_domain=draft_domain,
            artifact_type=draft_artifact_type,
            title_fa=draft_title,
            applied_filters_json={"query_fa": body.query_fa},
            source_citations_json=citations,
            editable_markdown_body=draft_body,
            missing_pr_fields=real_missing_pr,
        )
    )

    result["draft_artifact_id"] = draft_id
    result["draft_artifact_type"] = draft_artifact_type
    result["missing_pr_fields"] = real_missing_pr
    result["source_citations"] = citations

    artifact_ids_for_msg = [draft_id]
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
        if chart_info.get("chart_artifact_id"):
            artifact_ids_for_msg.append(chart_info["chart_artifact_id"])

    result["temp_pdf_used"] = bool(temp_pdf_meta)
    result["offline_resilience"] = offline_resilience
    result["llm_status"] = llm_status
    result["ttft_ms"] = ttft_ms
    result["total_latency_ms"] = total_latency_ms
    result["model_tier"] = result.get("model_tier", decision.model_tier)
    result["tokens_in"] = tokens_in
    result["tokens_out"] = tokens_out

    now_iso = datetime.now(UTC).isoformat()
    user_payload = {
        "query_fa": body.query_fa,
        "temp_pdf_used": bool(temp_pdf_meta),
        "euro_rate_ktmn": resolved_euro,
    }
    if settings.use_postgres_store:
        _persist_chat_turn_pg(
            project_code=code,
            user_id=ctx.user.user_id,
            version_id=active_vid,
            user_payload=user_payload,
            assistant_payload=result,
            receipt_id=reserved_receipt.receipt_id if reserved_receipt else None,
            artifact_ids=artifact_ids_for_msg,
        )
    else:
        hist = _CHAT_HISTORY.setdefault((code, ctx.user.user_id), [])
        hist.append(
            {
                "message_id": str(uuid.uuid4()),
                "role": "USER",
                "version_id": active_vid,
                "content": user_payload,
                "query_fa": body.query_fa,
                "created_at": now_iso,
            }
        )
        hist.append(
            {
                "message_id": str(uuid.uuid4()),
                "role": "ASSISTANT",
                "version_id": active_vid,
                "content": dict(result),
                "summary_fa": summary_body,
                "draft_artifact_id": draft_id,
                "artifact_ids": artifact_ids_for_msg,
                "created_at": now_iso,
            }
        )

    return result
