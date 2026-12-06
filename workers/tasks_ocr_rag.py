"""
Content-Addressed Incremental Document Indexing (T4.2)
Checks sha256_hash in document_blobs BEFORE running OCR, chunking, or embedding.
If already indexed, performs ZERO OCR/chunk/embedding calls and inserts only a
lightweight version_documents link.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from backend.app.rag.normalizer_fa import chunk_document_pages, normalize_persian
from workers.embedder_onnx import OfflineOnnxEmbedder
from workers.pdf_ocr import extract_pdf_dual_layer
from workers.tasks_ingest import compute_sha256


@dataclass
class InMemoryRagStore:
    blobs_by_sha: dict[str, dict[str, Any]] = field(default_factory=dict)
    chunks_by_blob: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    version_docs: list[dict[str, Any]] = field(default_factory=list)
    ocr_run_count: int = 0
    embedding_run_count: int = 0


def index_document_incremental(
    store: InMemoryRagStore,
    version_id: str,
    file_path: Path,
    doc_canonical_key: str,
    doc_version_label: str = "Rev1",
    data_domain: str = "CONTRACTS_DOCS",
    embedder: OfflineOnnxEmbedder | None = None,
    ocr_runner: Callable[[bytes, int], tuple[str, float]] | None = None,
    native_pages_override: list[str] | None = None,
) -> dict[str, Any]:
    sha = compute_sha256(file_path)
    existing_blob = store.blobs_by_sha.get(sha)

    if existing_blob is not None:
        doc_blob_id = existing_blob["doc_blob_id"]
        reused = True
    else:
        reused = False
        ocr_res = extract_pdf_dual_layer(
            file_path,
            ocr_runner=ocr_runner,
            native_pages_override=native_pages_override,
        )
        store.ocr_run_count += 1
        doc_blob_id = str(uuid.uuid4())
        store.blobs_by_sha[sha] = {
            "doc_blob_id": doc_blob_id,
            "sha256_hash": sha,
            "file_size_bytes": file_path.stat().st_size,
            "page_count": ocr_res.page_count,
            "ocr_engine": ocr_res.ocr_engine,
            "ocr_avg_confidence": ocr_res.ocr_avg_confidence,
            "unreadable_pages": ocr_res.unreadable_pages,
        }

        chunks = chunk_document_pages([(p.page_number, p.text) for p in ocr_res.pages])
        emb = embedder or OfflineOnnxEmbedder()
        chunk_records: list[dict[str, Any]] = []
        for ch in chunks:
            vec = emb.embed(ch.chunk_text_clean)
            store.embedding_run_count += 1
            chunk_records.append(
                {
                    "chunk_id": str(uuid.uuid4()),
                    "doc_blob_id": doc_blob_id,
                    "page_number": ch.page_number,
                    "clause_or_section_ref": ch.clause_or_section_ref,
                    "chunk_text_clean": ch.chunk_text_clean,
                    "tokens_fts": set(normalize_persian(ch.chunk_text_clean).split()),
                    "embedding_vec": vec,
                }
            )
        store.chunks_by_blob[doc_blob_id] = chunk_records

    vdoc = {
        "version_doc_id": str(uuid.uuid4()),
        "version_id": version_id,
        "doc_blob_id": doc_blob_id,
        "data_domain": data_domain,
        "doc_canonical_key": doc_canonical_key,
        "file_name": file_path.name,
        "doc_version_label": doc_version_label,
        "has_version_conflict": False,
        "conflict_summary_fa": None,
        "is_deleted_in_version": False,
    }
    store.version_docs.append(vdoc)
    return {"version_doc": vdoc, "reused_blob": reused}
