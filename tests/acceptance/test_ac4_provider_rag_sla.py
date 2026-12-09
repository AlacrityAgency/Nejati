from pathlib import Path

import httpx
import pytest

from backend.app.core.config import get_settings
from backend.app.finops.budget_ledger import reset_budget_ledger
from backend.app.llm.adapter import (
    IranianLLMClient,
    LLMProviderUnavailableError,
    ProviderConfig,
    encrypt_api_key,
)
from workers.tasks_ocr_rag import InMemoryRagStore, index_document_incremental


def test_ac4_incremental_rag_zero_token_and_provider_resilience(tmp_path: Path):
    rag = InMemoryRagStore()
    f1 = tmp_path / "doc1.pdf"
    f1.write_text("doc1-content", encoding="utf-8")
    index_document_incremental(rag, "v1", f1, "doc1", native_pages_override=["متن سند اول پروژه برای تست نمایه‌سازی افزایشی"])
    runs_v1 = rag.ocr_run_count

    # Same file in v2 -> zero re-OCR / re-embedding
    res_v2 = index_document_incremental(rag, "v2", f1, "doc1", native_pages_override=["متن سند اول پروژه برای تست نمایه‌سازی افزایشی"])
    assert res_v2["reused_blob"] is True
    assert rag.ocr_run_count == runs_v1

    # Zero-token artifact open
    ledger = reset_budget_ledger()
    z = ledger.record_zero_call("proj_01", "1405-09", "u1", saved_artifact_tokens=900)
    assert z.settlement_status == "ZERO_CALL"

    # Provider outage resilience
    cfg = ProviderConfig(
        provider_code="iran_p1",
        display_name_fa="ارائه‌دهنده",
        base_url="https://offline.local/v1",
        encrypted_api_key=encrypt_api_key("sk-test", get_settings().provider_key_enc_secret),
        fast_model_name="fast",
        primary_model_name="primary",
        tokenizer_calibration=1.0,
        rate_in_micros_per_1k=1000,
        rate_out_micros_per_1k=2000,
        is_active=True,
    )
    client = IranianLLMClient(
        cfg,
        get_settings().provider_key_enc_secret,
        transport=httpx.MockTransport(lambda req: (_ for _ in ()).throw(httpx.ConnectError("down"))),
    )
    with pytest.raises(LLMProviderUnavailableError):
        client.chat_completion([{"role": "user", "content": "سلام"}])
