"""
Three-Part Structured Assistant Orchestrator (T6.5)
Produces deterministic JSON with 3 strictly separated sections:
1. calculated_numbers: exact PostgreSQL SQL-tool numbers + version/cutoff label
2. document_evidence: exact RAG citations (file_name, doc_version_label, page_number,
   clause_or_section_ref, has_version_conflict)
3. analytical_summary_or_draft: engineering analysis + server-locked 'تأیید نشده'
   for any unverified link in procurement_activity_links / procurement_evidence_links.
"""
from __future__ import annotations

from typing import Any

from backend.app.llm.intent_router import route_intent
from backend.app.llm.tool_runner import ToolRunner
from flux_core.context import admit_context
from flux_core.retrieval import build_pack
from flux_core.sentinel import ContextSentinel
from flux_core.workspace import clean_text


class AssistantOrchestrator:
    def __init__(self, tool_runner: ToolRunner) -> None:
        self.tool_runner = tool_runner

    def handle_query(
        self,
        project_code: str,
        version_id: str,
        cutoff_date_jalali: str,
        default_euro_rate_ktmn: float,
        allowed_domains: list[str],
        query_fa: str,
        llm_client: Any = None,
    ) -> dict[str, Any]:
        decision = route_intent(query_fa)
        sentinel = ContextSentinel(
            project_code=project_code,
            version_id=version_id,
            cutoff_date_jalali=cutoff_date_jalali,
            default_euro_rate_ktmn=default_euro_rate_ktmn,
            allowed_domains=tuple(allowed_domains),
        )

        # 1. Gather grounded SQL numbers (no LLM math)
        delayed_4d = (
            self.tool_runner.run("get_4d_delayed_activities", {}, project_code, version_id, allowed_domains)
            if "4D_PLANNING" in allowed_domains
            else []
        )
        proc_chain = (
            self.tool_runner.run("get_procurement_acceptance_chain", {}, project_code, version_id, allowed_domains)
            if "PROCUREMENT" in allowed_domains
            else []
        )
        cost_5d = (
            self.tool_runner.run("get_5d_cost_ledger", {}, project_code, version_id, allowed_domains)
            if "5D_COST" in allowed_domains
            else []
        )
        cashflow_str = (
            self.tool_runner.run(
                "get_cashflow_str_summary",
                {"euro_rate_ktmn": default_euro_rate_ktmn},
                project_code,
                version_id,
                allowed_domains,
            )
            if "5D_COST" in allowed_domains
            else []
        )

        # 2. Gather scoped RAG evidence
        rag_hits = self.tool_runner.run(
            "hybrid_rag_search",
            {"query_fa": query_fa, "top_k": 6},
            project_code,
            version_id,
            allowed_domains,
        )

        # 3. Server-side lock: identify unverified links so LLM cannot fabricate causality
        unverified_items: list[str] = []
        verified_items: list[dict[str, Any]] = []
        for link in proc_chain:
            if not link.get("is_chain_verified"):
                unverified_items.append(
                    f"{link['item_title_fa']} ({link['procurement_item_id']}): تأیید نشده"
                )
            else:
                verified_items.append(link)

        packed_evidence, _ = build_pack(rag_hits, max_tokens=1500)
        calc_brief = (
            f"تعداد فعالیت تاخیردار ۴D: {len(delayed_4d)} | "
            f"ردیف‌های ۵D: {len(cost_5d)} | "
            f"نقاط نقدینگی هفتگی: {len(cashflow_str)} | "
            f"اقلام تدارکات: {len(proc_chain)}"
        )
        prompt_text = clean_text(
            f"{sentinel.render_header()}\n\n[خلاصه عددی قطعی]: {calc_brief}\n\n{packed_evidence}\n\nسؤال: {query_fa}"
        )
        admitted, _ = admit_context(prompt_text, max_input_tokens=6000)

        llm_narrative = ""
        if llm_client is not None and admitted:
            call_kwargs: dict[str, Any] = {
                "messages": [
                    {"role": "system", "content": sentinel.render_header()},
                    {"role": "user", "content": prompt_text},
                ]
            }
            if hasattr(llm_client, "provider"):
                call_kwargs["model_name"] = (
                    llm_client.provider.fast_model_name
                    if decision.model_tier == "fast"
                    else llm_client.provider.primary_model_name
                )
            resp = llm_client.chat_completion(**call_kwargs)
            choices = resp.get("choices") or []
            if choices:
                llm_narrative = choices[0].get("message", {}).get("content", "")

        if not llm_narrative:
            if verified_items:
                llm_narrative = (
                    f"بر اساس داده‌های نسخه {version_id} (تاریخ برش {cutoff_date_jalali})، "
                    f"تعداد {len(verified_items)} زنجیره تأمین با مدرک و فعالیت متناظر تأیید شد."
                )
            else:
                llm_narrative = "تحلیل بر اساس داده‌های پایه و شواهد سندی موجود انجام شد."

        if unverified_items:
            llm_narrative += "\n\nموارد تأیید نشده (فاقد نگاشت یا مدرک رسمی):\n- " + "\n- ".join(unverified_items)

        return {
            "intent_class": decision.intent_class,
            "model_tier": decision.model_tier,
            "calculated_numbers": {
                "version_id": version_id,
                "cutoff_date_jalali": cutoff_date_jalali,
                "delayed_4d_activities": delayed_4d,
                "procurement_chain": proc_chain,
                "cost_5d_summary": cost_5d[:12],
                "cashflow_str_summary": cashflow_str[:12],
            },
            "document_evidence": [
                {
                    "file_name": h["file_name"],
                    "doc_version_label": h["doc_version_label"],
                    "page_number": h["page_number"],
                    "clause_or_section_ref": h["clause_or_section_ref"],
                    "has_version_conflict": h["has_version_conflict"],
                    "snippet": h["chunk_text_clean"],
                }
                for h in rag_hits
            ],
            "analytical_summary_or_draft": {
                "summary_fa": llm_narrative,
                "unverified_items": unverified_items,
            },
        }
