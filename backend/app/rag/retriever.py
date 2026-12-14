"""
Hybrid Scoped Retriever: Persian FTS + pgvector Cosine + RRF (T4.3)
Enforces version_id, is_deleted_in_version = FALSE, and allowed_domains (RLS parity).
"""
from __future__ import annotations

import math
import re
from collections.abc import Sequence
from typing import Any

from backend.app.rag.normalizer_fa import normalize_persian
from workers.embedder_onnx import OfflineOnnxEmbedder, expand_persian_synonyms
from workers.tasks_ocr_rag import InMemoryRagStore, PostgresRagStore


def _cosine_sim(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class HybridRetriever:
    def __init__(
        self,
        rag_store: Any = None,
        embedder: OfflineOnnxEmbedder | None = None,
        pg_pool: Any = None,
    ) -> None:
        self.store = rag_store
        self.embedder = embedder or OfflineOnnxEmbedder()
        self.pg_pool = pg_pool

    def _search_postgres(
        self,
        schema: str,
        version_id: str,
        allowed_domains: Sequence[str],
        query_fa: str,
        top_k: int,
    ) -> list[dict[str, Any]]:
        from sqlalchemy import text

        from backend.app.core.db import (
            get_project_ro_sync_session,
            validate_project_schema,
        )

        allowed_list = list(allowed_domains)
        if not allowed_list:
            return []

        valid_schema = validate_project_schema(schema)
        q_expanded = expand_persian_synonyms(query_fa)
        sanitized_tokens = [re.sub(r"[&|!():*'\\]", "", t) for t in q_expanded.split()]
        sanitized_tokens = [t for t in sanitized_tokens if t]
        ts_or = " | ".join(sanitized_tokens)

        q_vec = self.embedder.embed(query_fa)
        vec_lit = "[" + ",".join(f"{float(v):.6f}" for v in q_vec) + "]"

        sql_str = f"""
            WITH scoped_chunks AS (
                SELECT
                    dc.chunk_id::text AS chunk_id,
                    vd.file_name,
                    vd.doc_version_label,
                    dc.page_number,
                    dc.clause_or_section_ref,
                    vd.has_version_conflict,
                    vd.conflict_summary_fa,
                    dc.chunk_text_clean,
                    CASE
                        WHEN :ts_or <> '' THEN COALESCE(
                            ts_rank_cd(
                                COALESCE(dc.tsv_persian, to_tsvector('simple', dc.chunk_text_clean)),
                                to_tsquery('simple', :ts_or)
                            ),
                            0.0
                        )
                        ELSE 0.0
                    END AS fts_score,
                    CASE
                        WHEN dc.embedding_vec IS NOT NULL
                        THEN 1.0 - (dc.embedding_vec <=> CAST(:qvec AS vector))
                        ELSE 0.0
                    END AS vec_score
                FROM {valid_schema}.document_chunks dc
                JOIN {valid_schema}.version_documents vd
                  ON vd.doc_blob_id = dc.doc_blob_id
                WHERE vd.version_id = CAST(:vid AS uuid)
                  AND vd.is_deleted_in_version = FALSE
                  AND vd.data_domain = ANY(:domains)
            ),
            ranked AS (
                SELECT
                    *,
                    ROW_NUMBER() OVER (ORDER BY fts_score DESC, chunk_id ASC) AS fts_rank,
                    ROW_NUMBER() OVER (ORDER BY vec_score DESC, chunk_id ASC) AS vec_rank
                FROM scoped_chunks
            )
            SELECT
                chunk_id,
                file_name,
                doc_version_label,
                page_number,
                clause_or_section_ref,
                has_version_conflict,
                conflict_summary_fa,
                chunk_text_clean,
                fts_score,
                vec_score,
                ROUND(((1.0 / (60.0 + fts_rank)) + (1.0 / (60.0 + vec_rank)))::numeric, 6) AS rrf_score
            FROM ranked
            ORDER BY rrf_score DESC
            LIMIT :top_k
        """
        params = {
            "ts_or": ts_or,
            "qvec": vec_lit,
            "vid": version_id,
            "domains": allowed_list,
            "top_k": top_k,
        }

        if self.pg_pool is not None:
            if hasattr(self.pg_pool, "connection"):
                pg_sql = re.sub(r":([a-zA-Z_][a-zA-Z0-9_]*)", r"%(\1)s", sql_str)
                with self.pg_pool.connection() as conn:
                    rows = conn.execute(pg_sql, params).fetchall()
            elif hasattr(self.pg_pool, "connect"):
                with self.pg_pool.connect() as conn:
                    rows = conn.execute(text(sql_str), params).fetchall()
            else:
                try:
                    cm = self.pg_pool(valid_schema, allowed_list)
                except TypeError:
                    cm = self.pg_pool()
                with cm as s:
                    rows = s.execute(text(sql_str), params).fetchall()
        else:
            with get_project_ro_sync_session(valid_schema, allowed_list) as s:
                rows = s.execute(text(sql_str), params).fetchall()

        results: list[dict[str, Any]] = []
        for r in rows:
            if hasattr(r, "_mapping"):
                m = r._mapping
                results.append(
                    {
                        "chunk_id": str(m["chunk_id"]),
                        "file_name": m["file_name"],
                        "doc_version_label": m["doc_version_label"],
                        "page_number": int(m["page_number"]),
                        "clause_or_section_ref": m["clause_or_section_ref"],
                        "has_version_conflict": bool(m["has_version_conflict"]),
                        "conflict_summary_fa": m["conflict_summary_fa"],
                        "chunk_text_clean": m["chunk_text_clean"],
                        "_fts": float(m["fts_score"]),
                        "_vec": float(m["vec_score"]),
                        "rrf_score": float(m["rrf_score"]),
                    }
                )
            else:
                results.append(
                    {
                        "chunk_id": str(r[0]),
                        "file_name": r[1],
                        "doc_version_label": r[2],
                        "page_number": int(r[3]),
                        "clause_or_section_ref": r[4],
                        "has_version_conflict": bool(r[5]),
                        "conflict_summary_fa": r[6],
                        "chunk_text_clean": r[7],
                        "_fts": float(r[8]),
                        "_vec": float(r[9]),
                        "rrf_score": float(r[10]),
                    }
                )
        return results

    def search(
        self,
        schema: str,
        version_id: str,
        allowed_domains: Sequence[str],
        query_fa: str,
        top_k: int = 12,
    ) -> list[dict[str, Any]]:
        if self.pg_pool is not None or isinstance(self.store, PostgresRagStore):
            return self._search_postgres(schema, version_id, allowed_domains, query_fa, top_k)

        if not isinstance(self.store, InMemoryRagStore) and self.store is None:
            return []

        allowed_set = set(allowed_domains)
        eligible_vdocs = [
            vd
            for vd in self.store.version_docs
            if vd["version_id"] == version_id
            and not vd["is_deleted_in_version"]
            and vd["data_domain"] in allowed_set
        ]
        if not eligible_vdocs:
            return []

        q_expanded = expand_persian_synonyms(query_fa)
        q_tokens = set(q_expanded.split())
        q_vec = self.embedder.embed(query_fa)

        candidates: list[dict[str, Any]] = []
        for vd in eligible_vdocs:
            for ch in self.store.chunks_by_blob.get(vd["doc_blob_id"], []):
                ch_tokens = set(normalize_persian(ch["chunk_text_clean"]).split())
                fts_overlap = len(q_tokens & ch_tokens)
                vec_score = _cosine_sim(q_vec, ch["embedding_vec"])
                candidates.append(
                    {
                        "chunk_id": ch["chunk_id"],
                        "file_name": vd["file_name"],
                        "doc_version_label": vd["doc_version_label"],
                        "page_number": ch["page_number"],
                        "clause_or_section_ref": ch["clause_or_section_ref"],
                        "has_version_conflict": vd["has_version_conflict"],
                        "conflict_summary_fa": vd.get("conflict_summary_fa"),
                        "chunk_text_clean": ch["chunk_text_clean"],
                        "_fts": fts_overlap,
                        "_vec": vec_score,
                    }
                )

        if not candidates:
            return []

        fts_ranked = sorted(candidates, key=lambda x: x["_fts"], reverse=True)
        vec_ranked = sorted(candidates, key=lambda x: x["_vec"], reverse=True)

        fts_rank_map = {c["chunk_id"]: idx + 1 for idx, c in enumerate(fts_ranked)}
        vec_rank_map = {c["chunk_id"]: idx + 1 for idx, c in enumerate(vec_ranked)}

        for c in candidates:
            cid = c["chunk_id"]
            c["rrf_score"] = round(
                (1.0 / (60 + fts_rank_map[cid])) + (1.0 / (60 + vec_rank_map[cid])),
                6,
            )

        candidates.sort(key=lambda x: x["rrf_score"], reverse=True)
        return candidates[:top_k]
