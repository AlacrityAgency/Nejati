"""
Structured Logging Redaction Filter (T2.5)
Automatically redacts API keys, Bearer tokens, session cookies, and passwords
in all FastAPI/Celery logs and exception tracebacks.
"""
from __future__ import annotations

import logging
import re

PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]{8,}", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{10,}\b"), "[REDACTED]"),
    (
        re.compile(
            r'((?:password|passwd|pwd|api_key|apikey|secret|token|cookie|session_id|bim_sid)\s*[=:]\s*["\']?)([^\s"\',;}{]+)',
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}\b"), "[REDACTED]"),
]


def redact_sensitive_text(text: str) -> str:
    if not text:
        return text
    out = text
    for pattern, repl in PATTERNS:
        out = pattern.sub(repl, out)
    return out


class RedactingLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_sensitive_text(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_sensitive_text(a) if isinstance(a, str) else a
                    for a in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_sensitive_text(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        if record.exc_info and record.exc_info[1] is not None:
            exc = record.exc_info[1]
            if exc.args:
                exc.args = tuple(
                    redact_sensitive_text(a) if isinstance(a, str) else a
                    for a in exc.args
                )
        return True


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return redact_sensitive_text(super().format(record))


def install_redacting_filter(logger_name: str | None = None) -> None:
    logger = logging.getLogger(logger_name)
    for f in logger.filters:
        if isinstance(f, RedactingLogFilter):
            return
    logger.addFilter(RedactingLogFilter())
    for h in logger.handlers:
        h.setFormatter(RedactingFormatter())
