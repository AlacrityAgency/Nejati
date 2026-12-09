"""
Read-Only Tool Runner for LLM Orchestrator (T6.5)
Exposes ONLY whitelisted read-only SQL/RAG tools; never allows execute_raw_sql or
autonomous write/send actions (Plan/Act gate).
"""
from __future__ import annotations

from typing import Any

from backend.app.analytics.sql_tools import ReadOnlySqlTools
from backend.app.rag.retriever import HybridRetriever
from flux_core.plan_act import assert_read_only_tool


class ToolRunner:
    def __init__(self, sql_tools: ReadOnlySqlTools, retriever: HybridRetriever) -> None:
        self.sql_tools = sql_tools
        self.retriever = retriever

    def run(
        self,
        tool_name: str,
        args: dict[str, Any],
        schema: str,
        version_id: str,
        allowed_domains: list[str],
    ) -> Any:
        assert_read_only_tool(tool_name)

        if tool_name == "get_cashflow_str_summary":
            return self.sql_tools.get_cashflow_str_summary(**args)
        if tool_name == "get_4d_delayed_activities":
            return self.sql_tools.get_4d_delayed_activities(**args)
        if tool_name == "get_5d_cost_ledger":
            return self.sql_tools.get_5d_cost_ledger(**args)
        if tool_name == "get_procurement_acceptance_chain":
            return self.sql_tools.get_procurement_acceptance_chain()
        if tool_name == "hybrid_rag_search":
            return self.retriever.search(
                schema=schema,
                version_id=version_id,
                allowed_domains=allowed_domains,
                query_fa=str(args.get("query_fa", "")),
                top_k=int(args.get("top_k", 12)),
            )
        raise ValueError(f"Unhandled tool: {tool_name}")
