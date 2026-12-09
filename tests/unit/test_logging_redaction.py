import logging
from io import StringIO

from backend.app.core.logging_redact import (
    RedactingFormatter,
    RedactingLogFilter,
    redact_sensitive_text,
)


def test_redact_sensitive_text_removes_secrets():
    sample = (
        "Authorization: Bearer super_secret_bearer_token_12345 "
        "api_key=sk-proj-abcdefghij123456 "
        "password='MySecretPassword!' "
        "token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjMifQ.signature123"
    )
    redacted = redact_sensitive_text(sample)
    assert "super_secret_bearer_token_12345" not in redacted
    assert "sk-proj-abcdefghij123456" not in redacted
    assert "MySecretPassword!" not in redacted
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in redacted
    assert redacted.count("[REDACTED]") >= 4


def test_logging_filter_redacts_tracebacks():
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(RedactingFormatter())
    logger = logging.getLogger("test_redact_logger")
    logger.setLevel(logging.ERROR)
    logger.handlers = [handler]
    logger.addFilter(RedactingLogFilter())

    try:
        raise RuntimeError("Failed call with api_key=sk-test-secret-999999999999")
    except RuntimeError:
        logger.exception("Request failed with Bearer abcdefghij1234567890")

    output = stream.getvalue()
    assert "sk-test-secret-999999999999" not in output
    assert "abcdefghij1234567890" not in output
    assert "[REDACTED]" in output
