"""
Flux Plan/Act Gate (T5.1)
Enforces read-only planning & draft generation; blocks autonomous write/send actions
without explicit human approval.
"""
from __future__ import annotations

READ_ONLY_TOOLS = frozenset(
    {
        "get_cashflow_str_summary",
        "get_4d_delayed_activities",
        "get_5d_cost_ledger",
        "get_procurement_acceptance_chain",
        "hybrid_rag_search",
    }
)


def assert_read_only_tool(tool_name: str) -> None:
    if tool_name not in READ_ONLY_TOOLS:
        raise PermissionError(f"Tool {tool_name!r} is blocked by Plan/Act read-only gate.")
