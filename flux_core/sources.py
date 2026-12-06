"""
Flux SourceIndex (T5.1)
Content-addressed SHA-256 index that rejects files containing raw secrets.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from flux_core.workspace import clean_text


@dataclass
class SourceEntry:
    path: str
    sha256_hash: str
    size_bytes: int


class SourceIndex:
    def __init__(self) -> None:
        self.entries: dict[str, SourceEntry] = {}

    def register_file(self, path: Path) -> SourceEntry:
        raw = path.read_bytes()
        text_preview = raw[:65536].decode("utf-8", errors="ignore")
        if clean_text(text_preview) != text_preview:
            raise ValueError(f"Secret detected in source file: {path.name}")
        sha = hashlib.sha256(raw).hexdigest()
        entry = SourceEntry(path=str(path), sha256_hash=sha, size_bytes=len(raw))
        self.entries[sha] = entry
        return entry
