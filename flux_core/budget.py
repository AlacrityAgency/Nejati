"""
Flux SharedBudget Micros Ledger Helper (T5.1)
All monetary values are integer micros (BIGINT).
"""
from __future__ import annotations


def compute_cost_micros(
    input_tokens: int,
    output_tokens: int,
    rate_in_micros_per_1k: int,
    rate_out_micros_per_1k: int,
) -> int:
    in_cost = (input_tokens * rate_in_micros_per_1k) // 1000
    out_cost = (output_tokens * rate_out_micros_per_1k) // 1000
    return int(in_cost + out_cost)
