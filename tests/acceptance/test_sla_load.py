import concurrent.futures
import time
from datetime import date

from backend.app.analytics.sql_tools import ProjectAnalyticsDataset, ReadOnlySqlTools
from backend.app.llm.intent_router import route_intent


def test_sla_concurrent_fresh_queries_latency():
    ds = ProjectAnalyticsDataset(
        version_id="v1",
        cutoff_date_miladi=date(2026, 3, 25),
        cutoff_date_jalali="1405-01-05",
        default_euro_rate_ktmn=65.0,
        bim_elements={"E1": {"discipline_group": "STR"}},
        element_daily_cashflow=[{"date_miladi": date(2026, 3, 21), "revit_element_id": "E1", "periodic_cashflow_mrls": 100.0}],
    )
    tools = ReadOnlySqlTools(ds)

    def run_fresh_query(idx: int) -> float:
        t0 = time.perf_counter()
        q = f"تحلیل نقدینگی CASH FLOW-STR با نرخ یورو {60 + idx} هزار تومان"
        _ = route_intent(q)
        res = tools.get_cashflow_str_summary(euro_rate_ktmn=float(60 + idx), discipline="STR")
        assert len(res) == 1
        return (time.perf_counter() - t0) * 1000.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        latencies_ms = list(pool.map(run_fresh_query, range(20)))

    p95 = sorted(latencies_ms)[int(0.95 * len(latencies_ms)) - 1]
    assert p95 < 1000.0  # Local SQL+Routing stage well under 1s SLA budget
