from pathlib import Path

from backend.app.rag.retriever import HybridRetriever
from workers.tasks_ocr_rag import InMemoryRagStore, index_document_incremental


def test_hybrid_rag_finds_persian_synonym_and_respects_version_scope(tmp_path: Path):
    store = InMemoryRagStore()

    f1 = tmp_path / "spec_rebar.pdf"
    f1.write_text("rebar-v1", encoding="utf-8")
    index_document_incremental(
        store,
        version_id="v1",
        file_path=f1,
        doc_canonical_key="spec_rebar",
        native_pages_override=["ماده ۵ مشخصات فنی: آرماتور مصرفی فونداسیون باید از نوع A3 استاندارد باشد."],
    )

    f_deleted = tmp_path / "deleted_in_v2.pdf"
    f_deleted.write_text("deleted-doc", encoding="utf-8")
    res_del = index_document_incremental(
        store,
        version_id="v2",
        file_path=f_deleted,
        doc_canonical_key="deleted_doc",
        native_pages_override=["این سند در نسخه دوم حذف شده است و نباید برای آرماتور یا میلگرد برگردد."],
    )
    res_del["version_doc"]["is_deleted_in_version"] = True

    retriever = HybridRetriever(store)

    # Search with synonym "میلگرد" for text containing "آرماتور"
    hits = retriever.search("proj_01", "v1", ["CONTRACTS_DOCS"], "میلگرد فونداسیون", top_k=5)
    assert len(hits) == 1
    assert hits[0]["file_name"] == "spec_rebar.pdf"

    # Deleted doc in v2 must NEVER be returned; unauthorized domain must return []
    assert retriever.search("proj_01", "v2", ["CONTRACTS_DOCS"], "میلگرد", top_k=5) == []
    assert retriever.search("proj_01", "v1", ["4D_PLANNING"], "میلگرد", top_k=5) == []
