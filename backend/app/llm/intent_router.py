"""
Deterministic Pre-LLM Intent Router (T5.4)
Zero LLM tokens spent for routing.
Classes:
- NUMERIC_4D_5D -> fast_model_name
- SURGICAL_DRAFT -> fast_model_name
- DOC_RAG -> fast_model_name (or primary if multi-doc)
- HYBRID_ACCEPTANCE -> primary_model_name directly (preserves SLA without 2-hop escalation)
"""
from __future__ import annotations

from dataclasses import dataclass

SCHEDULE_MARKERS = ("تاخیر", "تأخیر", "زمان‌بندی", "زمانبندی", "بحرانی", "پیشرفت", "mpp", "4d")
PROCUREMENT_MARKERS = ("خرید", "تدارکات", "تحویل", "کمبود", "سفارش", "تامین")
DOC_MARKERS = ("قرارداد", "نامه", "اصلاحیه", "بند", "ماده", "مدرک", "سند", "پیوست")
SURGICAL_MARKERS = ("ویرایش", "تغییر بده", "اصلاح کن", "پیش‌نویس", "بنویس")
NUMERIC_MARKERS = ("cash flow", "نقدینگی", "هزینه", "یورو", "صورت‌وضعیت", "5d", "نمودار", "اکسل", "حجم")


@dataclass(frozen=True)
class IntentDecision:
    intent_class: str  # NUMERIC_4D_5D, DOC_RAG, HYBRID_ACCEPTANCE, SURGICAL_DRAFT
    model_tier: str    # fast | primary


def route_intent(query_fa: str, is_surgical_edit: bool = False) -> IntentDecision:
    q = (query_fa or "").lower()
    if is_surgical_edit:
        return IntentDecision(intent_class="SURGICAL_DRAFT", model_tier="fast")

    has_sched = any(m in q for m in SCHEDULE_MARKERS)
    has_proc = any(m in q for m in PROCUREMENT_MARKERS)
    has_doc = any(m in q for m in DOC_MARKERS)
    has_num = any(m in q for m in NUMERIC_MARKERS)

    # Multi-domain acceptance questions (schedule/delay + procurement + contract/doc) go straight to primary
    domain_hits = sum([has_sched, has_proc, has_doc])
    if domain_hits >= 2 or (has_sched and has_proc):
        return IntentDecision(intent_class="HYBRID_ACCEPTANCE", model_tier="primary")

    if any(m in q for m in SURGICAL_MARKERS) and not has_doc and not has_sched:
        return IntentDecision(intent_class="SURGICAL_DRAFT", model_tier="fast")

    if has_doc and not has_num and not has_sched:
        return IntentDecision(intent_class="DOC_RAG", model_tier="fast")

    return IntentDecision(intent_class="NUMERIC_4D_5D", model_tier="fast")
