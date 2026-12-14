"""
Content-Addressed Incremental Document Indexing (T4.2)
Checks sha256_hash in document_blobs BEFORE running OCR, chunking, or embedding.
If already indexed, performs ZERO OCR/chunk/embedding calls and inserts only a
lightweight version_documents link.
"""
from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backend.app.rag.normalizer_fa import chunk_document_pages, normalize_persian
from workers.celery_app import celery_app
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

    def list_unreadable_pages(
        self, project_code: str, version_id: str | None = None
    ) -> list[dict[str, Any]]:
        blobs_by_id = {b["doc_blob_id"]: b for b in self.blobs_by_sha.values()}
        out: list[dict[str, Any]] = []
        for vd in self.version_docs:
            if vd.get("project_code") and vd.get("project_code") != project_code:
                continue
            if version_id and vd.get("version_id") != version_id:
                continue
            blob = blobs_by_id.get(vd.get("doc_blob_id", ""))
            pages = list(blob.get("unreadable_pages") or []) if blob else []
            if pages:
                out.append({"file_name": vd["file_name"], "pages": pages})
        return out

    def count_indexed_docs(self, project_code: str, version_id: str | None = None) -> int:
        matched = [
            vd
            for vd in self.version_docs
            if not vd.get("is_deleted_in_version")
            and (
                vd.get("project_code") == project_code
                or (version_id is not None and vd.get("version_id") == version_id)
            )
        ]
        if version_id is not None:
            matched = [vd for vd in matched if vd.get("version_id") == version_id]
        return len(matched)


class PostgresRagStore:
    """PostgreSQL + pgvector RAG & OCR Store (A3.3)."""

    def __init__(self, session_factory: Callable[[], Any] | None = None) -> None:
        self._session_factory = session_factory

    def _session(self):
        if self._session_factory is None:
            from sqlalchemy.orm import sessionmaker

            from backend.app.core.db import get_sync_engine

            self._session_factory = sessionmaker(bind=get_sync_engine(), expire_on_commit=False)
        return self._session_factory()

    def get_blob_by_sha(self, project_code: str, sha: str) -> dict[str, Any] | None:
        from sqlalchemy import text

        from backend.app.core.db import validate_project_schema

        schema = validate_project_schema(project_code)
        with self._session() as s:
            row = s.execute(
                text(
                    f"SELECT doc_blob_id, sha256_hash, page_count, ocr_engine, "
                    f"ocr_avg_confidence, unreadable_pages FROM {schema}.document_blobs "
                    "WHERE sha256_hash = :sha"
                ),
                {"sha": sha},
            ).fetchone()
            if not row:
                return None
            return {
                "doc_blob_id": str(row.doc_blob_id),
                "sha256_hash": row.sha256_hash,
                "page_count": int(row.page_count),
                "ocr_engine": row.ocr_engine,
                "ocr_avg_confidence": float(row.ocr_avg_confidence),
                "unreadable_pages": list(row.unreadable_pages or []),
            }

    def save_blob_and_chunks(
        self,
        project_code: str,
        blob: dict[str, Any],
        chunks: list[dict[str, Any]],
    ) -> None:
        from sqlalchemy import text

        from backend.app.core.db import validate_project_schema

        schema = validate_project_schema(project_code)
        with self._session() as s, s.begin():
            s.execute(
                text(
                    f"INSERT INTO {schema}.document_blobs "
                    "(doc_blob_id, sha256_hash, file_size_bytes, page_count, ocr_engine, "
                    "ocr_avg_confidence, unreadable_pages) "
                    "VALUES (:bid, :sha, :sz, :pc, :eng, :conf, :unr) "
                    "ON CONFLICT (sha256_hash) DO NOTHING"
                ),
                {
                    "bid": blob["doc_blob_id"],
                    "sha": blob["sha256_hash"],
                    "sz": blob["file_size_bytes"],
                    "pc": blob["page_count"],
                    "eng": blob["ocr_engine"],
                    "conf": blob["ocr_avg_confidence"],
                    "unr": list(blob["unreadable_pages"]),
                },
            )
            for ch in chunks:
                vec_lit = "[" + ",".join(f"{float(v):.6f}" for v in ch["embedding_vec"]) + "]"
                s.execute(
                    text(
                        f"INSERT INTO {schema}.document_chunks "
                        "(chunk_id, doc_blob_id, page_number, clause_or_section_ref, "
                        "chunk_text_clean, tsv_persian, embedding_vec) "
                        "VALUES (:cid, :bid, :pg, :cref, :txt, to_tsvector('simple', :txt), CAST(:vec AS vector))"
                    ),
                    {
                        "cid": ch["chunk_id"],
                        "bid": blob["doc_blob_id"],
                        "pg": ch["page_number"],
                        "cref": ch.get("clause_or_section_ref"),
                        "txt": ch["chunk_text_clean"],
                        "vec": vec_lit,
                    },
                )

    def link_version_document(self, project_code: str, vdoc: dict[str, Any]) -> None:
        from sqlalchemy import text

        from backend.app.core.db import validate_project_schema

        schema = validate_project_schema(project_code)
        with self._session() as s, s.begin():
            s.execute(
                text(
                    f"INSERT INTO {schema}.version_documents "
                    "(version_doc_id, version_id, doc_blob_id, data_domain, doc_canonical_key, "
                    "file_name, doc_version_label, has_version_conflict, conflict_summary_fa, is_deleted_in_version) "
                    "VALUES (:vdid, :vid, :bid, :dom, :ckey, :fname, :vlabel, :conf, :csum, :del)"
                ),
                {
                    "vdid": vdoc["version_doc_id"],
                    "vid": vdoc["version_id"],
                    "bid": vdoc["doc_blob_id"],
                    "dom": vdoc["data_domain"],
                    "ckey": vdoc["doc_canonical_key"],
                    "fname": vdoc["file_name"],
                    "vlabel": vdoc["doc_version_label"],
                    "conf": vdoc["has_version_conflict"],
                    "csum": vdoc["conflict_summary_fa"],
                    "del": vdoc["is_deleted_in_version"],
                },
            )

    def list_unreadable_pages(
        self, project_code: str, version_id: str | None = None
    ) -> list[dict[str, Any]]:
        from sqlalchemy import text

        from backend.app.core.db import validate_project_schema

        schema = validate_project_schema(project_code)
        with self._session() as s:
            rows = s.execute(
                text(
                    f"SELECT vd.file_name, db.unreadable_pages "
                    f"FROM {schema}.version_documents vd "
                    f"JOIN {schema}.document_blobs db ON db.doc_blob_id = vd.doc_blob_id "
                    "WHERE (:vid IS NULL OR vd.version_id = :vid) "
                    "AND COALESCE(array_length(db.unreadable_pages, 1), 0) > 0"
                ),
                {"vid": version_id},
            ).fetchall()
            return [{"file_name": r.file_name, "pages": list(r.unreadable_pages)} for r in rows]

    def count_indexed_docs(self, project_code: str, version_id: str | None = None) -> int:
        from sqlalchemy import text

        from backend.app.core.db import validate_project_schema

        schema = validate_project_schema(project_code)
        try:
            with self._session() as s:
                row = s.execute(
                    text(
                        f"SELECT COUNT(*) AS cnt FROM {schema}.version_documents "
                        "WHERE is_deleted_in_version = FALSE "
                        "AND (:vid IS NULL OR version_id = :vid)"
                    ),
                    {"vid": version_id},
                ).fetchone()
                return int(row.cnt) if row else 0
        except Exception:
            return 0


_rag_store: Any = None


def get_rag_store() -> Any:
    global _rag_store
    if _rag_store is None:
        from backend.app.core.config import get_settings

        if get_settings().use_postgres_store:
            _rag_store = PostgresRagStore()
        else:
            _rag_store = InMemoryRagStore()
    return _rag_store


def reset_rag_store(store: Any = None) -> Any:
    global _rag_store
    _rag_store = store if store is not None else InMemoryRagStore()
    return _rag_store


def index_document_incremental(
    store: Any,
    version_id: str,
    file_path: Path,
    doc_canonical_key: str,
    doc_version_label: str = "Rev1",
    data_domain: str = "CONTRACTS_DOCS",
    embedder: OfflineOnnxEmbedder | None = None,
    ocr_runner: Callable[[bytes, int], tuple[str, float]] | None = None,
    native_pages_override: list[str] | None = None,
    project_code: str = "proj_01",
) -> dict[str, Any]:
    sha = compute_sha256(file_path)
    is_pg = isinstance(store, PostgresRagStore)
    existing_blob = (
        store.get_blob_by_sha(project_code, sha) if is_pg else store.blobs_by_sha.get(sha)
    )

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
        if not is_pg:
            store.ocr_run_count += 1
        doc_blob_id = str(uuid.uuid4())
        blob_rec = {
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
            if not is_pg:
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
        if is_pg:
            store.save_blob_and_chunks(project_code, blob_rec, chunk_records)
        else:
            store.blobs_by_sha[sha] = blob_rec
            store.chunks_by_blob[doc_blob_id] = chunk_records

    vdoc = {
        "version_doc_id": str(uuid.uuid4()),
        "project_code": project_code,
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
    if is_pg:
        store.link_version_document(project_code, vdoc)
    else:
        store.version_docs.append(vdoc)
    return {"version_doc": vdoc, "reused_blob": reused}


@celery_app.task(name="workers.tasks_ocr_rag.index_document_task")
def index_document_task(
    project_code: str,
    version_id: str,
    file_path_str: str,
    doc_canonical_key: str,
    doc_version_label: str = "Rev1",
    data_domain: str = "CONTRACTS_DOCS",
) -> dict[str, Any]:
    store = get_rag_store()
    return index_document_incremental(
        store=store,
        version_id=version_id,
        file_path=Path(file_path_str),
        doc_canonical_key=doc_canonical_key,
        doc_version_label=doc_version_label,
        data_domain=data_domain,
        project_code=project_code,
    )
