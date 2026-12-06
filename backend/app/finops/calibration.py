"""
Tokenizer Calibration Helper (T5.4)
Applies provider-specific tokenizer_calibration to local offline tiktoken counts
and explicitly labels estimates vs provider actual receipts.
"""
from __future__ import annotations

from flux_core.retrieval import count_tokens_offline


def calibrate_local_tokens(text: str, tokenizer_calibration: float = 1.0) -> dict[str, int | float | str]:
    raw_local = count_tokens_offline(text, calibration_factor=1.0)
    calibrated = max(1, int(round(raw_local * tokenizer_calibration))) if raw_local > 0 else 0
    return {
        "estimated_local_tiktoken": raw_local,
        "calibrated_local_tokens": calibrated,
        "tokenizer_calibration": tokenizer_calibration,
        "label": "برآوردی - tiktoken کالیبره‌شده",
    }
