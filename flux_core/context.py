"""
Flux Context Admission Gate (T5.1)
"""
from __future__ import annotations

from flux_core.retrieval import count_tokens_offline


def admit_context(prompt_text: str, max_input_tokens: int = 6000) -> tuple[bool, int]:
    tokens = count_tokens_offline(prompt_text)
    return tokens <= max_input_tokens, tokens
