#!/usr/bin/env python3
"""
PoC Iranian LLM Provider Benchmark (T0.1)
Runs 5 Persian 4D/5D & Tool-Calling prompts against configured OpenAI-compatible
providers (or an offline mock mode) and reports TTFT, total latency, tool-call
support, official usage fields, and o200k_base calibration ratio.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

PROMPTS_FA = [
    {
        "id": "p1_4d_delay",
        "prompt": "فعالیت‌های بحرانی دارای تاخیر در جبهه کار سازه را با استناد به تاریخ برش لیست کن.",
        "expect_tool": True,
    },
    {
        "id": "p2_5d_cashflow",
        "prompt": "خلاصه CASH FLOW-STR را با نرخ یورو 65 هزار تومان و تفکیک پنج لایه حساب کن.",
        "expect_tool": True,
    },
    {
        "id": "p3_procurement_chain",
        "prompt": "زنجیره تامین میلگرد A3 از فعالیت برنامه تا صورت‌وضعیت و مدرک پرداخت را بررسی کن.",
        "expect_tool": True,
    },
    {
        "id": "p4_rag_contract",
        "prompt": "شرایط تعدیل قیمت و جریمه تاخیر در قرارداد اصلی پروژه را با ذکر شماره بند و صفحه استخراج کن.",
        "expect_tool": False,
    },
    {
        "id": "p5_surgical_draft",
        "prompt": "پیش‌نویس درخواست خرید میلگرد را بر اساس کمبود موجودی و کد فعالیت مرتبط تنظیم کن.",
        "expect_tool": True,
    },
]

SAMPLE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_4d_delayed_activities",
            "description": "Retrieve delayed schedule activities from PostgreSQL",
            "parameters": {
                "type": "object",
                "properties": {
                    "discipline": {"type": "string"},
                    "critical_only": {"type": "boolean"},
                },
                "required": ["discipline"],
            },
        },
    }
]


def approx_o200k_tokens(text: str) -> int:
    try:
        import tiktoken  # type: ignore

        enc = tiktoken.get_encoding("o200k_base")
        return len(enc.encode(text))
    except Exception:
        # Offline fallback heuristic when tiktoken cache is not yet initialized
        return max(1, len(text) // 3)


def benchmark_provider(provider: dict[str, Any], mock: bool = False) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    name = provider.get("name", "unknown")
    base_url = provider.get("base_url", "").rstrip("/")
    api_key = provider.get("api_key", "")
    model = provider.get("model", "default")

    for item in PROMPTS_FA:
        prompt_text = item["prompt"]
        local_est = approx_o200k_tokens(prompt_text)

        if mock:
            t0 = time.perf_counter()
            time.sleep(0.01)
            ttft_ms = round((time.perf_counter() - t0) * 1000, 2)
            total_ms = round(ttft_ms + 15.0, 2)
            provider_prompt_tokens = local_est
            provider_completion_tokens = 42
            tool_call_ok = item["expect_tool"]
            has_usage = True
            error = None
        else:
            payload: dict[str, Any] = {
                "model": model,
                "messages": [{"role": "user", "content": prompt_text}],
                "temperature": 0.1,
            }
            if item["expect_tool"]:
                payload["tools"] = SAMPLE_TOOLS
            req = urllib.request.Request(
                f"{base_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
                method="POST",
            )
            t0 = time.perf_counter()
            error = None
            has_usage = False
            tool_call_ok = False
            provider_prompt_tokens = 0
            provider_completion_tokens = 0
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    raw = resp.read().decode("utf-8")
                    total_ms = round((time.perf_counter() - t0) * 1000, 2)
                    ttft_ms = total_ms
                    data = json.loads(raw)
                    usage = data.get("usage") or {}
                    has_usage = "prompt_tokens" in usage and "completion_tokens" in usage
                    provider_prompt_tokens = int(usage.get("prompt_tokens", 0))
                    provider_completion_tokens = int(usage.get("completion_tokens", 0))
                    choices = data.get("choices") or []
                    if choices:
                        msg = choices[0].get("message", {})
                        tool_call_ok = bool(msg.get("tool_calls"))
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                total_ms = round((time.perf_counter() - t0) * 1000, 2)
                ttft_ms = total_ms
                error = str(exc)

        ratio = (
            round(provider_prompt_tokens / local_est, 3)
            if has_usage and local_est > 0 and provider_prompt_tokens > 0
            else None
        )
        results.append(
            {
                "provider": name,
                "model": model,
                "prompt_id": item["id"],
                "ttft_ms": ttft_ms,
                "total_latency_ms": total_ms,
                "tool_call_supported": tool_call_ok,
                "has_official_usage": has_usage,
                "usage_prompt_tokens": provider_prompt_tokens if has_usage else None,
                "usage_completion_tokens": provider_completion_tokens if has_usage else None,
                "o200k_local_est": local_est,
                "calibration_ratio": ratio,
                "error": error,
            }
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark Iranian OpenAI-compatible LLM providers.")
    parser.add_argument("--config", help="Path to providers JSON config")
    parser.add_argument("--mock", action="store_true", help="Run offline mock benchmark")
    parser.add_argument("--format", choices=["json", "md"], default="md")
    args = parser.parse_args()

    if args.config and Path(args.config).exists():
        providers = json.loads(Path(args.config).read_text(encoding="utf-8"))
    else:
        providers = [{"name": "mock-iran-llm", "base_url": "http://localhost:9999/v1", "model": "qwen-72b"}]

    all_results: list[dict[str, Any]] = []
    for p in providers:
        all_results.extend(benchmark_provider(p, mock=args.mock or not args.config))

    if args.format == "json":
        print(json.dumps(all_results, ensure_ascii=False, indent=2))
    else:
        print("| Provider | Prompt | TTFT (ms) | Total (ms) | Tool Call | Official Usage | Calib Ratio |")
        print("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |")
        for r in all_results:
            print(
                f"| `{r['provider']}` | `{r['prompt_id']}` | {r['ttft_ms']} | {r['total_latency_ms']} | "
                f"{r['tool_call_supported']} | {r['has_official_usage']} | {r['calibration_ratio']} |"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
