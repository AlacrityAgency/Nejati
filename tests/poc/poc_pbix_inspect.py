#!/usr/bin/env python3
"""
PoC PBIX Inspector (T0.1)
Inspects a .pbix archive (ZIP) to detect:
- PBIR v2.0 vs classic Report/Layout structure
- CustomVisuals
- Hardcoded external URLs (bim2bi.ir, speckle.systems, etc.)
- Hardcoded tokens (redacted as [REDACTED_TOKEN_LEN=N]) and emails
- Visual count and cross-page references (e.g., Window Wall on Heavy Substructure)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


EXTERNAL_URL_RE = re.compile(
    r"https?://(?:[a-zA-Z0-9-]+\.)*(?:bim2bi\.ir|speckle\.systems|releases\.speckle\.dev)(?:/[^\s\"'\\]*)?",
    re.IGNORECASE,
)
TOKEN_RE = re.compile(
    r'(?:\\?"token\\?"\s*:\s*\\?"([^"\\]{8,})\\?")',
    re.IGNORECASE,
)
EMAIL_RE = re.compile(
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
)


@dataclass
class PbixAuditReport:
    file_path: str
    structure_format: str
    total_files: int
    visual_count: int
    page_count: int
    pages: dict[str, str] = field(default_factory=dict)
    custom_visuals: list[str] = field(default_factory=list)
    external_urls: list[dict[str, str]] = field(default_factory=list)
    redacted_tokens: list[dict[str, Any]] = field(default_factory=list)
    emails_found: list[dict[str, str]] = field(default_factory=list)
    cross_page_anomalies: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "structure_format": self.structure_format,
            "total_files": self.total_files,
            "visual_count": self.visual_count,
            "page_count": self.page_count,
            "pages": self.pages,
            "custom_visuals": self.custom_visuals,
            "external_urls": self.external_urls,
            "redacted_tokens": self.redacted_tokens,
            "redacted_token_count": len(self.redacted_tokens),
            "emails_found": self.emails_found,
            "cross_page_anomalies": self.cross_page_anomalies,
        }


def inspect_pbix(pbix_path: Path) -> PbixAuditReport:
    if not pbix_path.exists():
        raise FileNotFoundError(f"PBIX file not found: {pbix_path}")

    with zipfile.ZipFile(pbix_path, "r") as zf:
        names = zf.namelist()
        is_pbir = any(n.startswith("Report/definition/") for n in names)
        has_classic_layout = "Report/Layout" in names
        if is_pbir:
            structure_format = "PBIR v2.0"
        elif has_classic_layout:
            structure_format = "Classic Report Server Layout"
        else:
            structure_format = "Unknown PBIX Structure"

        pages: dict[str, str] = {}
        visual_files: list[str] = []
        custom_visuals: set[str] = set()

        for name in names:
            if name.startswith("Report/CustomVisuals/"):
                parts = name.split("/")
                if len(parts) >= 3:
                    custom_visuals.add(parts[2])
            if name.endswith("page.json"):
                try:
                    data = json.loads(zf.read(name).decode("utf-8", errors="replace"))
                    page_id = Path(name).parent.name
                    pages[page_id] = data.get("displayName", page_id)
                except Exception:
                    pass
            elif name.endswith("visual.json"):
                visual_files.append(name)

        external_urls: list[dict[str, str]] = []
        redacted_tokens: list[dict[str, Any]] = []
        emails_found: list[dict[str, str]] = []
        cross_page_anomalies: list[str] = []

        scan_targets = visual_files + ([n for n in names if n == "Report/Layout"])
        for target in scan_targets:
            raw = zf.read(target).decode("utf-8", errors="replace")

            for m in EXTERNAL_URL_RE.finditer(raw):
                external_urls.append({"file": target, "url": m.group(0)})

            for m in TOKEN_RE.finditer(raw):
                tok = m.group(1)
                redacted_tokens.append(
                    {
                        "file": target,
                        "token_redacted": f"[REDACTED_TOKEN_LEN={len(tok)}]",
                        "length": len(tok),
                    }
                )

            for m in EMAIL_RE.finditer(raw):
                email = m.group(0)
                if not email.endswith(".json"):
                    emails_found.append({"file": target, "email": "[REDACTED_EMAIL]"})

            # Detect Window Wall reference on Heavy Substructure page
            if "/pages/" in target:
                page_id = target.split("/pages/")[1].split("/")[0]
                page_name = pages.get(page_id, page_id)
                if page_name == "Heavy Substructure" and "Window Wall" in raw:
                    cross_page_anomalies.append(
                        f"Page '{page_name}' visual '{target}' references 'Window Wall'"
                    )

        return PbixAuditReport(
            file_path=str(pbix_path),
            structure_format=structure_format,
            total_files=len(names),
            visual_count=len(visual_files),
            page_count=len(pages),
            pages=pages,
            custom_visuals=sorted(custom_visuals),
            external_urls=external_urls,
            redacted_tokens=redacted_tokens,
            emails_found=emails_found,
            cross_page_anomalies=cross_page_anomalies,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect PBIX archive for PBIR, URLs, tokens, and anomalies.")
    parser.add_argument("pbix_path", help="Path to .pbix file")
    parser.add_argument("--json", action="store_true", help="Output JSON format")
    args = parser.parse_args()

    report = inspect_pbix(Path(args.pbix_path))
    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"File: {report.file_path}")
        print(f"Format: {report.structure_format}")
        print(f"Pages ({report.page_count}): {list(report.pages.values())}")
        print(f"Visuals: {report.visual_count}")
        print(f"CustomVisuals: {report.custom_visuals}")
        print(f"External URLs ({len(report.external_urls)}):")
        for u in report.external_urls:
            print(f"  - {u['url']} ({u['file']})")
        print(f"Redacted Tokens ({len(report.redacted_tokens)}):")
        for t in report.redacted_tokens:
            print(f"  - {t['token_redacted']} ({t['file']})")
        print(f"Emails Found: {len(report.emails_found)}")
        print(f"Cross-Page Anomalies ({len(report.cross_page_anomalies)}):")
        for a in report.cross_page_anomalies:
            print(f"  - {a}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
