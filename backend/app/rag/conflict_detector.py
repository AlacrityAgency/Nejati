"""
Document Version Conflict Detector (T4.4)
Groups version_documents by normalized doc_canonical_key (stripping Rev1/Rev2/اصلاحیه).
If >= 2 distinct doc_blob_id or doc_version_label exist in the same version,
marks has_version_conflict = TRUE and populates conflict_summary_fa WITHOUT silently
deleting or resolving either revision.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

REV_SUFFIX_RE = re.compile(
    r"(?:[_\-\s]*(?:rev|ver|v|اصلاحیه|پیوست|نسخه)\s*[0-9۰-۹]*)+$",
    re.IGNORECASE,
)


def compute_canonical_key(file_name: str) -> str:
    stem = file_name.rsplit(".", 1)[0]
    cleaned = REV_SUFFIX_RE.sub("", stem).strip("_- ")
    return cleaned.lower()


def detect_version_conflicts(version_docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    active_docs = [d for d in version_docs if not d.get("is_deleted_in_version", False)]
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for doc in active_docs:
        key = doc.get("doc_canonical_key") or compute_canonical_key(doc["file_name"])
        doc["doc_canonical_key"] = key
        groups[(doc["version_id"], key)].append(doc)

    conflicted: list[dict[str, Any]] = []
    for (_, key), docs in groups.items():
        distinct_blobs = {d["doc_blob_id"] for d in docs}
        distinct_labels = {d.get("doc_version_label") for d in docs}
        if len(docs) > 1 and (len(distinct_blobs) > 1 or len(distinct_labels) > 1):
            names_desc = " ، ".join(
                f"{d['file_name']} ({d.get('doc_version_label') or 'بدون برچسب'})"
                for d in docs
            )
            summary_fa = f"تعارض نسخه در خانواده سند «{key}»: نسخه‌های همزمان شامل {names_desc}."
            for d in docs:
                d["has_version_conflict"] = True
                d["conflict_summary_fa"] = summary_fa
            conflicted.extend(docs)
    return conflicted
