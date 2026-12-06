from backend.app.finops.calibration import calibrate_local_tokens
from backend.app.llm.intent_router import route_intent


def test_intent_router_and_calibration():
    # Multi-domain acceptance question -> primary directly
    d_hyb = route_intent("آیا تاخیر در زمان‌بندی ناشی از تاخیر خرید میلگرد است و در قرارداد چه بندی دارد؟")
    assert d_hyb.intent_class == "HYBRID_ACCEPTANCE"
    assert d_hyb.model_tier == "primary"

    # Pure numeric 4D/5D -> fast
    d_num = route_intent("خلاصه نقدینگی CASH FLOW-STR با نرخ یورو ۶۵ هزار تومان")
    assert d_num.intent_class == "NUMERIC_4D_5D"
    assert d_num.model_tier == "fast"

    # Surgical draft edit -> fast
    d_surg = route_intent("فقط تاریخ تحویل را به ۳۰ آذر تغییر بده", is_surgical_edit=True)
    assert d_surg.intent_class == "SURGICAL_DRAFT"
    assert d_surg.model_tier == "fast"

    # Calibration
    cal = calibrate_local_tokens("متن نمونه فارسی برای کالیبراسیون توکن", tokenizer_calibration=1.25)
    assert cal["estimated_local_tiktoken"] > 0
    assert cal["calibrated_local_tokens"] >= cal["estimated_local_tiktoken"]
    assert "برآوردی" in str(cal["label"])
