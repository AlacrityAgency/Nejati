from pathlib import Path

from workers.tasks_ocr_rag import InMemoryRagStore, index_document_incremental


def test_incremental_doc_indexing_reuses_blobs_without_re_ocr(tmp_path: Path):
    store = InMemoryRagStore()
    docs = []
    for i in range(1, 4):
        p = tmp_path / f"doc_{i}.txt"
        p.write_text(f"متن قرارداد شماره {i} جهت تست نمایه‌سازی افزایشی محتوا محور پروژه.", encoding="utf-8")
        docs.append(p)

    # Publish v1 with 3 documents
    for i, p in enumerate(docs, start=1):
        res = index_document_incremental(
            store,
            version_id="v1",
            file_path=p,
            doc_canonical_key=f"doc_{i}",
            native_pages_override=[p.read_text(encoding="utf-8") + " " * 10 + "توضیحات تکمیلی قرارداد ساختمانی پروژه"],
        )
        assert res["reused_blob"] is False

    assert store.ocr_run_count == 3
    assert store.embedding_run_count == 3
    chunks_after_v1 = sum(len(v) for v in store.chunks_by_blob.values())

    # Publish v2: 3 unchanged docs + 1 new doc
    doc4 = tmp_path / "doc_4.txt"
    doc4.write_text("سند الحاقیه جدید شماره ۴ مربوط به فونداسیون سنگین پروژه", encoding="utf-8")

    ocr_before_v2 = store.ocr_run_count
    emb_before_v2 = store.embedding_run_count

    for i, p in enumerate(docs, start=1):
        res = index_document_incremental(
            store,
            version_id="v2",
            file_path=p,
            doc_canonical_key=f"doc_{i}",
            native_pages_override=[p.read_text(encoding="utf-8")],
        )
        assert res["reused_blob"] is True

    # Zero new OCR/embedding runs for the 3 unchanged docs!
    assert store.ocr_run_count == ocr_before_v2
    assert store.embedding_run_count == emb_before_v2
    assert sum(len(v) for v in store.chunks_by_blob.values()) == chunks_after_v1

    # New doc 4 triggers 1 OCR + 1 embedding
    res4 = index_document_incremental(
        store,
        version_id="v2",
        file_path=doc4,
        doc_canonical_key="doc_4",
        native_pages_override=[doc4.read_text(encoding="utf-8") + " توضیحات تکمیلی ماده ۲ قرارداد پیمان"],
    )
    assert res4["reused_blob"] is False
    assert store.ocr_run_count == 4
    assert store.embedding_run_count == 4
