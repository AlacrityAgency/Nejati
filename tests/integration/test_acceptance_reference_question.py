from datetime import date
from pathlib import Path

from backend.app.analytics.sql_tools import ProjectAnalyticsDataset, ReadOnlySqlTools
from backend.app.llm.orchestrator import AssistantOrchestrator
from backend.app.llm.tool_runner import ToolRunner
from backend.app.rag.retriever import HybridRetriever
from workers.tasks_ocr_rag import InMemoryRagStore, index_document_incremental


def test_acceptance_reference_question_verified_and_unverified_links(tmp_path: Path):
    rag_store = InMemoryRagStore()
    doc = tmp_path / "Letter_Rebar.pdf"
    doc.write_text("letter-rebar", encoding="utf-8")
    vdoc_res = index_document_incremental(
        rag_store,
        version_id="v1",
        file_path=doc,
        doc_canonical_key="letter_rebar",
        native_pages_override=["بند ۳ نامه تایید تاخیر تحویل میلگرد A3 فونداسیون پروژه توسط کارفرما."],
    )
    vdoc_id = vdoc_res["version_doc"]["version_doc_id"]

    ds = ProjectAnalyticsDataset(
        version_id="v1",
        cutoff_date_miladi=date(2026, 12, 1),
        cutoff_date_jalali="1405-09-10",
        default_euro_rate_ktmn=65.0,
        schedule_activities={
            "A-101": {
                "activity_uid": "A-101",
                "wbs_code": "1.2.1",
                "task_name": "آرماتوربندی فونداسیون",
                "planned_pct_at_cutoff": 80.0,
                "actual_pct_at_cutoff": 30.0,
                "total_float_days": 0.0,
                "is_critical_verified": True,
            },
        },
        procurement_items={
            "PR-01": {"item_title_fa": "میلگرد A3 سایز ۲۰", "missing_pr_fields": ["تاریخ تحویل درخواستی"]},
            "PR-02": {"item_title_fa": "میلگرد مشابه بدون نگاشت رسمی", "missing_pr_fields": []},
        },
        procurement_activity_links=[
            {"procurement_item_id": "PR-01", "activity_uid": "A-101", "is_verified": True},
        ],
        procurement_evidence_links=[
            {"procurement_item_id": "PR-01", "version_doc_id": vdoc_id, "page_number": 1, "clause_ref": "بند ۳", "is_verified": True},
        ],
        version_documents={vdoc_id: vdoc_res["version_doc"]},
    )

    orch = AssistantOrchestrator(ToolRunner(ReadOnlySqlTools(ds), HybridRetriever(rag_store)))
    out = orch.handle_query(
        project_code="proj_01",
        version_id="v1",
        cutoff_date_jalali="1405-09-10",
        default_euro_rate_ktmn=65.0,
        allowed_domains=["4D_PLANNING", "PROCUREMENT", "CONTRACTS_DOCS"],
        query_fa="آیا تاخیر آرماتوربندی ناشی از خرید میلگرد است و مدارک قرارداد چه می‌گویند؟",
    )

    assert "calculated_numbers" in out
    assert "document_evidence" in out and len(out["document_evidence"]) >= 1
    assert "analytical_summary_or_draft" in out
    # PR-02 has no official mapping -> server MUST lock 'تأیید نشده'
    assert "تأیید نشده" in out["analytical_summary_or_draft"]["summary_fa"]
    assert any("PR-02" in u for u in out["analytical_summary_or_draft"]["unverified_items"])
