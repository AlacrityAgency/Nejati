"""
Security Utilities (T2.1, T2.4)
- Argon2id password hashing & verification
- Cryptographically random one-time temporary password generator
- HMAC-SHA256 signing & verification for Edge Auth -> PBIRS SSO (60s window)
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)


def hash_password(plain_password: str) -> str:
    if len(plain_password) < 8:
        raise ValueError("Password must be at least 8 characters")
    return _ph.hash(plain_password)


def verify_password(plain_password: str, argon2_hash: str) -> bool:
    try:
        return _ph.verify(argon2_hash, plain_password)
    except (VerifyMismatchError, Exception):
        return False


def generate_temp_password(length: int = 16) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def generate_session_id() -> str:
    return secrets.token_urlsafe(32)


def sign_pbirs_headers(username: str, secret: str, ts: int | None = None) -> dict[str, str]:
    now = ts if ts is not None else int(time.time())
    payload = f"{username}:{now}".encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return {
        "X-BIM-User": username,
        "X-BIM-Ts": str(now),
        "X-BIM-Sig": sig,
    }


def verify_pbirs_signature(
    username: str,
    ts_str: str,
    sig: str,
    secret: str,
    max_age_sec: int = 60,
    now_ts: int | None = None,
) -> bool:
    try:
        ts = int(ts_str)
    except (TypeError, ValueError):
        return False
    now = now_ts if now_ts is not None else int(time.time())
    if abs(now - ts) > max_age_sec:
        return False
    expected = hmac.new(
        secret.encode("utf-8"), f"{username}:{ts}".encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, sig)
