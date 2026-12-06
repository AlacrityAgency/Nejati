"""
Flux Workspace & Security Guards (T5.1)
- resolve_jailed_path: strictly prevents Path Traversal (..) and symlink escapes
- clean_text: strips API keys, Bearer tokens, JWTs, and passwords before LLM egress
"""
from __future__ import annotations

import os
import re
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_\-]{10,}\b"),
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]{8,}", re.IGNORECASE),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}\b"),
    re.compile(r'((?:password|passwd|api_key|secret|token)\s*[=:]\s*["\']?)([^\s"\',;}{]+)', re.IGNORECASE),
]


class PathEscapeError(PermissionError):
    pass


def resolve_jailed_path(project_root: Path | str, target_path: Path | str) -> Path:
    root = Path(project_root).resolve()
    candidate = (root / target_path).resolve() if not Path(target_path).is_absolute() else Path(target_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise PathEscapeError(f"Path {target_path!r} escapes jailed root {root}") from exc
    return candidate


def clean_text(text: str) -> str:
    if not text:
        return text
    out = text
    out = SECRET_PATTERNS[0].sub("[REDACTED]", out)
    out = SECRET_PATTERNS[1].sub(r"\1[REDACTED]", out)
    out = SECRET_PATTERNS[2].sub("[REDACTED]", out)
    out = SECRET_PATTERNS[3].sub(r"\1[REDACTED]", out)
    return out
