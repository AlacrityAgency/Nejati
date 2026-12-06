"""
Redis Session & Instant Revocation Store (T2.1, T2.2)
Supports both live Redis and an in-memory backend for isolated unit/integration tests.
"""
from __future__ import annotations

import json
import time
from typing import Any

SESSION_PREFIX = "bim:sess:"
USER_SESSIONS_PREFIX = "bim:user_sess:"
DEFAULT_TTL_SEC = 8 * 3600


class InMemorySessionStore:
    def __init__(self) -> None:
        self._kv: dict[str, tuple[str, float | None]] = {}
        self._sets: dict[str, set[str]] = {}

    def _prune(self, key: str) -> None:
        if key in self._kv:
            _, exp = self._kv[key]
            if exp is not None and time.time() > exp:
                del self._kv[key]

    def set_json(self, key: str, value: dict[str, Any], ttl_sec: int = DEFAULT_TTL_SEC) -> None:
        exp = time.time() + ttl_sec if ttl_sec else None
        self._kv[key] = (json.dumps(value), exp)

    def get_json(self, key: str) -> dict[str, Any] | None:
        self._prune(key)
        item = self._kv.get(key)
        if not item:
            return None
        return json.loads(item[0])

    def delete(self, *keys: str) -> None:
        for k in keys:
            self._kv.pop(k, None)
            self._sets.pop(k, None)

    def sadd(self, set_key: str, member: str) -> None:
        self._sets.setdefault(set_key, set()).add(member)

    def smembers(self, set_key: str) -> set[str]:
        return set(self._sets.get(set_key, set()))


class RedisSessionStore:
    def __init__(self, redis_url: str) -> None:
        import redis  # type: ignore

        self._client = redis.Redis.from_url(redis_url, decode_responses=True)

    def set_json(self, key: str, value: dict[str, Any], ttl_sec: int = DEFAULT_TTL_SEC) -> None:
        self._client.setex(key, ttl_sec, json.dumps(value))

    def get_json(self, key: str) -> dict[str, Any] | None:
        raw = self._client.get(key)
        return json.loads(raw) if raw else None

    def delete(self, *keys: str) -> None:
        if keys:
            self._client.delete(*keys)

    def sadd(self, set_key: str, member: str) -> None:
        self._client.sadd(set_key, member)

    def smembers(self, set_key: str) -> set[str]:
        return set(self._client.smembers(set_key))


_store: InMemorySessionStore | RedisSessionStore | None = None


def get_session_store(redis_url: str | None = None) -> InMemorySessionStore | RedisSessionStore:
    global _store
    if _store is not None:
        return _store
    if redis_url and redis_url.startswith("memory://"):
        _store = InMemorySessionStore()
    elif redis_url:
        _store = RedisSessionStore(redis_url)
    else:
        _store = InMemorySessionStore()
    return _store


def set_session_store(store: InMemorySessionStore | RedisSessionStore | None) -> None:
    global _store
    _store = store


def save_user_session(sid: str, payload: dict[str, Any], ttl_sec: int = DEFAULT_TTL_SEC) -> None:
    store = get_session_store()
    store.set_json(f"{SESSION_PREFIX}{sid}", payload, ttl_sec=ttl_sec)
    store.sadd(f"{USER_SESSIONS_PREFIX}{payload['user_id']}", sid)


def get_user_session(sid: str) -> dict[str, Any] | None:
    if not sid:
        return None
    return get_session_store().get_json(f"{SESSION_PREFIX}{sid}")


def revoke_session(sid: str) -> None:
    get_session_store().delete(f"{SESSION_PREFIX}{sid}")


def revoke_all_user_sessions(user_id: str) -> int:
    store = get_session_store()
    set_key = f"{USER_SESSIONS_PREFIX}{user_id}"
    sids = store.smembers(set_key)
    if sids:
        store.delete(*[f"{SESSION_PREFIX}{s}" for s in sids])
    store.delete(set_key)
    return len(sids)
