import pytest

from backend.app.finops.budget_ledger import (
    ProjectBudgetExceededError,
    reset_budget_ledger,
)


def test_budget_ledger_isolation_hard_stop_and_held_unknown():
    ledger = reset_budget_ledger()
    ledger.set_budget("proj_01", "1405-09", cap_micros=100_000)
    ledger.set_budget("proj_02", "1405-09", cap_micros=100_000)

    # 1. Normal reserve & settle in proj_01 (uses 95,000 micros)
    r1 = ledger.reserve_call(
        "proj_01", "1405-09", "u1",
        estimated_max_micros=95_000,
        rate_in_micros_per_1k=1000,
        rate_out_micros_per_1k=2000,
    )
    ledger.settle_call(r1.receipt_id, provider_in_tokens=50_000, provider_out_tokens=22_500, ttft_ms=400, total_latency_ms=900)
    # cost = 50*1000 + 22.5*2000 = 95,000 micros
    b1 = ledger.budgets[("proj_01", "1405-09")]
    assert b1.spent_micros == 95_000

    # 2. Next call exceeding cap_micros (100,000) MUST raise PROJECT_BUDGET_EXCEEDED
    with pytest.raises(ProjectBudgetExceededError):
        ledger.reserve_call("proj_01", "1405-09", "u1", estimated_max_micros=10_000)

    # 3. Zero-token artifact open in proj_01 STILL works even after cap is reached
    z = ledger.record_zero_call("proj_01", "1405-09", "u1", saved_artifact_tokens=1500)
    assert z.settlement_status == "ZERO_CALL"
    assert z.provider_input_tokens is None

    # 4. proj_02 is completely unaffected
    r2 = ledger.reserve_call("proj_02", "1405-09", "u2", estimated_max_micros=40_000)
    # Simulate network drop -> HELD_UNKNOWN locks amount in unknown_micros
    ledger.mark_unknown(r2.receipt_id)
    b2 = ledger.budgets[("proj_02", "1405-09")]
    assert b2.reserved_micros == 0
    assert b2.unknown_micros == 40_000
    assert r2.settlement_status == "HELD_UNKNOWN"
