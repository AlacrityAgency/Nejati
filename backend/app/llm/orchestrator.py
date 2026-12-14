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

from backend.app.llm.adapter import LLMProviderUnavailableError
from backend.app.llm.draft_service import build_purchase_request_draft
from backend.app.llm.intent_router import route_intent
from backend.app.llm.tool_runner import ToolRunner
from backend.app.rag.normalizer_fa import normalize_persian
from flux_core.context import admit_context
from flux_core.retrieval import build_pack
from flux_core.sentinel import ContextSentinel
from flux_core.workspace import clean_text

PR_REQUEST_MARKERS = ("درخواست خرید", "تدارکات", "خرید")


def _build_pr_draft_for_query(
    query_fa: str,
    proc_chain: list[dict[str, Any]],
    delayed_4d: list[dict[str, Any]],
    rag_hits: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[str]]:
    q_tokens = {t for t in normalize_persian(query_fa).split() if len(t) >= 2}
    chosen: dict[str, Any] | None = None
    best_score = -1
    for item in proc_chain:
        title_tokens = set(normalize_persian(str(item.get("item_title_fa") or "")).split())
        score = len(q_tokens & title_tokens)
        if score > best_score:
            best_score = score
            chosen = item

    if chosen is not None:
        item_title_fa = str(chosen.get("item_title_fa") or "قلم تدارکاتی پروژه")
        activity_uid = str(chosen.get("activity_uid") or "تأیید نشده")
        required_qty = float(chosen.get("required_qty") or 0.0)
        unit_name = str(chosen.get("unit_name") or "واحد")
        ev_list = chosen.get("evidence") or []
        if ev_list and ev_list[0].get("file_name"):
            ev0 = ev_list[0]
            clause = ev0.get("clause_ref") or ev0.get("evidence_clause") or "-"
            pg = ev0.get("page_number") or ev0.get("evidence_page") or "?"
            evidence_ref = f"{ev0['file_name']} (ص.{pg} | {clause})"
        elif rag_hits:
            h0 = rag_hits[0]
            evidence_ref = f"{h0['file_name']} (ص.{h0['page_number']})"
        else:
            evidence_ref = "فاقد مدرک رسمی"

        missing_fields = list(chosen.get("missing_pr_fields") or [])
        if not chosen.get("activity_uid") and "کد فعالیت برنامه زمان‌بندی" not in missing_fields:
            missing_fields.append("کد فعالیت برنامه زمان‌بندی")
        if required_qty <= 0 and "مقدار مورد نیاز" not in missing_fields:
            missing_fields.append("مقدار مورد نیاز")
        if not ev_list and "مدرک پشتیبان رسمی" not in missing_fields:
            missing_fields.append("مدرک پشتیبان رسمی")
    else:
        item_title_fa = "قلم تدارکاتی درخواستی"
        activity_uid = str(delayed_4d[0]["activity_uid"]) if delayed_4d else "نامشخص"
        required_qty = 0.0
        unit_name = "واحد"
        if rag_hits:
            h0 = rag_hits[0]
            evidence_ref = f"{h0['file_name']} (ص.{h0['page_number']})"
        else:
            evidence_ref = "فاقد مدرک رسمی"
        missing_fields = [
            "کد قلم تدارکات (PR ID)",
            "مقدار مورد نیاز و واحد سنجش",
            "تاریخ تحویل درخواستی در سایت",
            "مشخصات فنی مصوب",
        ]

    markdown_body = build_purchase_request_draft(
        item_title_fa=item_title_fa,
        activity_uid=activity_uid,
        required_qty=required_qty,
        unit_name=unit_name,
        evidence_ref=evidence_ref,
        missing_pr_fields=missing_fields,
    )
    return (
        {
            "item_title_fa": item_title_fa,
            "activity_uid": activity_uid,
            "required_qty": required_qty,
            "unit_name": unit_name,
            "evidence_ref": evidence_ref,
            "missing_pr_fields": missing_fields,
            "markdown_body": markdown_body,
        },
        missing_fields,
    )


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
        full_evidence, _ = build_pack(rag_hits, max_tokens=10**9) if rag_hits else ("", 0)
        chunks_truncated = bool(rag_hits and len(packed_evidence) < len(full_evidence))

        import json

        grounded_digest = {
            "delayed_activities": [
                {
                    "uid": r.get("activity_uid"),
                    "task": r.get("task_name"),
                    "planned_pct": r.get("planned_pct_at_cutoff"),
                    "actual_pct": r.get("actual_pct_at_cutoff"),
                    "float_days": r.get("total_float_days"),
                    "critical": r.get("is_critical_verified"),
                }
                for r in delayed_4d[:6]
            ],
            "procurement_chain": [
                {
                    "pr_id": r.get("procurement_item_id"),
                    "title": r.get("item_title_fa"),
                    "qty": r.get("required_qty"),
                    "unit": r.get("unit_name"),
                    "activity": r.get("activity_uid"),
                    "verified": r.get("is_chain_verified"),
                    "boq": [b.get("boq_row_code") for b in (r.get("boq_items") or [])],
                    "docs": [e.get("file_name") for e in (r.get("evidence") or [])],
                }
                for r in proc_chain[:6]
            ],
            "cost_ledger": [
                {
                    "boq": r.get("boq_row_code"),
                    "desc": r.get("item_description_fa"),
                    "approved_mrls": r.get("approved_amount_mrls"),
                    "paid_mrls": r.get("paid_amount_mrls"),
                    "unit": r.get("unit_name"),
                }
                for r in cost_5d[:6]
            ],
            "cashflow_weeks": [
                {
                    "week": r.get("week_saturday_jalali"),
                    "periodic_mrls": r.get("periodic_cashflow_adj_mrls"),
                    "cumulative_mrls": r.get("cumulative_cashflow_adj_mrls"),
                    "eur": r.get("periodic_cost_dynamic_eur"),
                }
                for r in cashflow_str[:5]
            ],
        }
        digest_json = json.dumps(grounded_digest, ensure_ascii=False)
        system_instruction = (
            f"{sentinel.render_header()}\n"
            "قواعد پاسخ: فقط به فارسی روان و حرفه‌ای با قالب‌بندی تمیز Markdown (تیتر کوتاه با ###، بولت لیست، و کدهای `backtick` برای شناسه‌ها) بنویس. "
            "فقط از اعداد قطعی و شواهد سندی ارائه‌شده استفاده کن؛ هرگز عدد یا مدرک جدید نساز. "
            "هر موردی که نگاشت یا مدرک کافی ندارد را صریحاً «تأیید نشده» اعلام کن و از اصطلاحات 4D/5D در متن فارسی استفاده نکن."
        )
        prompt_text = clean_text(
            f"[داده‌های قطعی و تاییدشده نسخه {version_id} | برش {cutoff_date_jalali}]:\n{digest_json}\n\n"
            f"[شواهد سندی بازیابی‌شده]:\n{packed_evidence or 'شاهد سندی ثبت نشد.'}\n\n"
            f"سؤال کاربر: {query_fa}"
        )
        admitted, prompt_tokens_est = admit_context(prompt_text, max_input_tokens=6000)

        llm_narrative = ""
        usage_info: dict[str, int] | None = None
        telemetry_info: dict[str, int] = {"ttft_ms": 0, "total_latency_ms": 0}
        offline_resilience = False
        llm_status = "OFFLINE_NO_PROVIDER"

        if llm_client is not None:
            if not admitted:
                offline_resilience = True
                llm_status = "CONTEXT_BUDGET_EXCEEDED"
            else:
                call_kwargs: dict[str, Any] = {
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt_text},
                    ]
                }
                if hasattr(llm_client, "provider"):
                    call_kwargs["model_name"] = (
                        llm_client.provider.fast_model_name
                        if decision.model_tier == "fast"
                        else llm_client.provider.primary_model_name
                    )
                try:
                    resp = llm_client.chat_completion(**call_kwargs)
                    choices = resp.get("choices") or []
                    if choices:
                        llm_narrative = choices[0].get("message", {}).get("content", "")
                    raw_usage = resp.get("usage")
                    if isinstance(raw_usage, dict):
                        p_tok = raw_usage.get("prompt_tokens", raw_usage.get("input_tokens"))
                        c_tok = raw_usage.get("completion_tokens", raw_usage.get("output_tokens"))
                        if p_tok is not None or c_tok is not None:
                            usage_info = {
                                "prompt_tokens": int(p_tok or 0),
                                "completion_tokens": int(c_tok or 0),
                            }
                    raw_tel = resp.get("_telemetry")
                    if isinstance(raw_tel, dict):
                        telemetry_info = {
                            "ttft_ms": int(raw_tel.get("ttft_ms", 0)),
                            "total_latency_ms": int(raw_tel.get("total_latency_ms", 0)),
                        }
                    llm_status = "LIVE_OK" if usage_info is not None else "LIVE_NO_USAGE"
                except LLMProviderUnavailableError:
                    offline_resilience = True
                    llm_status = "OFFLINE_RESILIENCE"

        if not llm_narrative:
            if verified_items:
                llm_narrative = (
                    f"بر اساس داده‌های نسخه {version_id} (تاریخ برش {cutoff_date_jalali})، "
                    f"تعداد {len(verified_items)} زنجیره تأمین با مدرک و فعالیت متناظر تأیید شد."
                )
            else:
                llm_narrative = "تحلیل بر اساس داده‌های پایه و شواهد سندی موجود انجام شد."

        if offline_resilience:
            note = (
                "سرویس مدل زبانی در دسترس نیست یا سقف بودجه متن پُر شده است؛ "
                "پاسخ در حالت تاب‌آوری آفلاین با حفظ کامل اعداد قطعی SQL و شواهد سندی ارائه شد."
            )
            llm_narrative += f"\n\n[حالت تاب‌آوری آفلاین]: {note}"
            unverified_items.append(f"حالت تاب‌آوری آفلاین: {note}")

        if chunks_truncated:
            trunc_note = "بخشی از قطعات سندی به دلیل محدودیت سقف توکن ورودی در پرامپت مدل کوتاه‌سازی شد."
            llm_narrative += f"\n\n[محدودیت بودجه متن]: {trunc_note}"
            unverified_items.append(f"کوتاه‌سازی شواهد سندی: {trunc_note}")

        if unverified_items:
            llm_narrative += "\n\nموارد تأیید نشده (فاقد نگاشت یا مدرک رسمی):\n- " + "\n- ".join(unverified_items)

        purchase_req_draft: dict[str, Any] | None = None
        missing_pr_fields: list[str] = []
        if any(m in (query_fa or "") for m in PR_REQUEST_MARKERS):
            purchase_req_draft, missing_pr_fields = _build_pr_draft_for_query(
                query_fa=query_fa,
                proc_chain=proc_chain,
                delayed_4d=delayed_4d,
                rag_hits=rag_hits,
            )

        return {
            "intent_class": decision.intent_class,
            "model_tier": decision.model_tier,
            "usage": usage_info,
            "_telemetry": telemetry_info,
            "offline_resilience": offline_resilience,
            "llm_status": llm_status,
            "context_truncated": chunks_truncated,
            "prompt_tokens_est": prompt_tokens_est,
            "purchase_req_draft": purchase_req_draft,
            "missing_pr_fields": missing_pr_fields,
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
