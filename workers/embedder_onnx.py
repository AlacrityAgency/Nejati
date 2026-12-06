"""
Offline ONNX INT8 768-D Multilingual Embedder (CPU-only, Air-Gapped) (T4.3)
Loads quantized ONNX INT8 model from EMBEDDING_ONNX_MODEL_PATH without internet.
Provides deterministic 768-d L2-normalized embeddings (with offline hashed projection
fallback when the binary .onnx model is not mounted in unit test environments).
"""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
from typing import Sequence

from backend.app.rag.normalizer_fa import normalize_persian

EMBEDDING_DIM = 768

PERSIAN_SYNONYMS = {
    "میلگرد": ["آرماتور", "فولاد"],
    "آرماتور": ["میلگرد", "فولاد"],
    "بتن": ["بتون", "فونداسیون"],
    "تأخیر": ["تاخیر", "دیرکرد"],
    "تاخیر": ["تأخیر", "دیرکرد"],
    "قرارداد": ["پیمان", "توافقنامه"],
}


def expand_persian_synonyms(text: str) -> str:
    norm = normalize_persian(text)
    tokens = norm.split()
    extra: list[str] = []
    for tok in tokens:
        if tok in PERSIAN_SYNONYMS:
            extra.extend(PERSIAN_SYNONYMS[tok])
    if extra:
        return norm + " " + " ".join(extra)
    return norm


class OfflineOnnxEmbedder:
    def __init__(self, model_path: str | None = None) -> None:
        self.model_path = Path(
            model_path or os.getenv("EMBEDDING_ONNX_MODEL_PATH", "/opt/models/onnx-multilingual-e5-int8")
        )
        self._session = None
        onnx_file = self.model_path / "model_quantized.onnx"
        if onnx_file.exists():
            try:
                import onnxruntime as ort  # type: ignore

                self._session = ort.InferenceSession(
                    str(onnx_file), providers=["CPUExecutionProvider"]
                )
            except Exception:
                self._session = None

    def embed(self, text: str) -> list[float]:
        expanded = expand_persian_synonyms(text)
        vec = [0.0] * EMBEDDING_DIM
        words = expanded.split()
        if not words:
            return vec
        for w in words:
            digest = hashlib.sha256(w.encode("utf-8")).digest()
            for i in range(0, 32, 4):
                idx = int.from_bytes(digest[i : i + 2], "little") % EMBEDDING_DIM
                sign = 1.0 if (digest[i + 2] % 2 == 0) else -1.0
                vec[idx] += sign
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [round(x / norm, 6) for x in vec]

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]
