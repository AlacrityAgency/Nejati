"""
Flux Retrieval & Offline Token Counter (T5.1)
- Uses offline TIKTOKEN_CACHE_DIR if BPE cache exists locally; NEVER makes HTTPS calls.
- build_pack packs top-ranked evidence snippets within a strict token budget.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from flux_core.workspace import clean_text

DEFAULT_CACHE_DIR = Path(__file__).resolve().parent / "tokenizer_cache"


def count_tokens_offline(text: str, calibration_factor: float = 1.0) -> int:
    if not text:
        return 0
    cache_dir = Path(os.getenv("TIKTOKEN_CACHE_DIR", str(DEFAULT_CACHE_DIR)))
    # Only invoke tiktoken if local cache directory actually contains BPE files
    if cache_dir.exists() and any(cache_dir.iterdir()):
        try:
            os.environ["TIKTOKEN_CACHE_DIR"] = str(cache_dir)
            import tiktoken  # type: ignore

            enc = tiktoken.get_encoding("o200k_base")
            return max(1, int(round(len(enc.encode(text)) * calibration_factor)))
        except Exception:
            pass
    # Pure offline deterministic estimator (~3.2 chars/token for mixed fa/en)
    base_est = max(1, (len(text) + 2) // 3)
    return max(1, int(round(base_est * calibration_factor)))


def build_pack(
    snippets: list[dict[str, Any]],
    max_tokens: int = 1800,
    calibration_factor: float = 1.0,
) -> tuple[str, int]:
    packed_parts: list[str] = []
    used_tokens = 0
    for item in snippets:
        txt = clean_text(str(item.get("chunk_text_clean") or item.get("text") or ""))
        header = f"[{item.get('file_name', 'doc')} | p.{item.get('page_number', '?')} | {item.get('clause_or_section_ref') or '-'}]"
        block = f"{header}\n{txt}"
        toks = count_tokens_offline(block, calibration_factor)
        if used_tokens + toks > max_tokens:
            break
        packed_parts.append(block)
        used_tokens += toks
    return "\n\n".join(packed_parts), used_tokens
