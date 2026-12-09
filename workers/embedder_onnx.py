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
from collections.abc import Sequence
from pathlib import Path
from typing import Any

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
        self._tokenizer = None
        onnx_file = self.model_path / "model_quantized.onnx"
        if not onnx_file.exists():
            onnx_file = self.model_path / "model.onnx"
        tok_file = self.model_path / "tokenizer.json"
        if onnx_file.exists():
            try:
                import onnxruntime as ort  # type: ignore

                self._session = ort.InferenceSession(
                    str(onnx_file), providers=["CPUExecutionProvider"]
                )
                if tok_file.exists():
                    from tokenizers import Tokenizer  # type: ignore

                    self._tokenizer = Tokenizer.from_file(str(tok_file))
                    self._tokenizer.enable_truncation(max_length=512)
                    self._tokenizer.enable_padding(pad_id=0, pad_token="<pad>")
            except Exception:
                self._session = None
                self._tokenizer = None

    def _run_onnx_batch(self, texts: Sequence[str]) -> list[list[float]]:
        import numpy as np  # type: ignore

        encodings = self._tokenizer.encode_batch(list(texts))
        input_ids = np.array([e.ids for e in encodings], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        feed: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        input_names = {inp.name for inp in self._session.get_inputs()}
        if "token_type_ids" in input_names:
            feed["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)

        outputs = self._session.run(None, feed)
        hidden = outputs[0]
        mask_exp = np.expand_dims(attention_mask, axis=-1).astype(np.float32)
        summed = np.sum(hidden * mask_exp, axis=1)
        counts = np.clip(mask_exp.sum(axis=1), a_min=1e-9, a_max=None)
        pooled = summed / counts
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        norms = np.clip(norms, a_min=1e-12, a_max=None)
        normalized = pooled / norms
        return [[round(float(v), 6) for v in row[:EMBEDDING_DIM]] for row in normalized]

    def _hash_fallback(self, text: str) -> list[float]:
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

    def embed(self, text: str) -> list[float]:
        if self._session is not None and self._tokenizer is not None:
            expanded = expand_persian_synonyms(text)
            if not expanded.strip():
                return [0.0] * EMBEDDING_DIM
            return self._run_onnx_batch([f"passage: {expanded}"])[0]
        return self._hash_fallback(text)

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        if self._session is not None and self._tokenizer is not None and texts:
            expanded = [f"passage: {expand_persian_synonyms(t)}" for t in texts]
            return self._run_onnx_batch(expanded)
        return [self.embed(t) for t in texts]
