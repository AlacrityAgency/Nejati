"""
Hybrid Scoped Retriever: Persian FTS + pgvector Cosine + RRF (T4.3)
Enforces version_id, is_deleted_in_version = FALSE, and allowed_domains (RLS parity).
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from backend.app.rag.normalizer_fa import normalize_persian
from workers.embedder_onnx import OfflineOnnxEmbedder, expand_persian_synonyms
from workers.tasks_ocr_rag import InMemoryRagStore


def _cosine_sim(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class HybridRetriever:
    def __init__(self, rag_store: InMemoryRagStore, embedder: OfflineOnnxEmbedder | None = None) -> None:
        self.store = rag_store
        self.embedder = embedder or OfflineOnnxEmbedder()

    def search(
        self,
        schema: str,
        version_id: str,
        allowed_domains: Sequence[str],
        query_fa: str,
        top_k: int = 12,
    ) -> list[dict[str, Any]]:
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
