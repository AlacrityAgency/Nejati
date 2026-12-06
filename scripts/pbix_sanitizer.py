#!/usr/bin/env python3
"""
PBIX Sanitizer & Compliance Auditor (T0.4)
- Audits .pbix archives (via poc_pbix_inspect) or markdown/text docs for:
  * External URLs (bim2bi.ir, analytics.speckle.systems, releases.speckle.dev)
  * Hardcoded tokens and emails
  * PBIR v2.0 vs Classic Report Server Layout compatibility
- Supports --verify-clean (returns non-zero exit code if any leak is detected)
- Supports --sanitize-out <out.pbix> to strip/replace external URLs, emails, and tokens
  in visual.json metadata safely before final PBIRS Desktop save.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.poc.poc_pbix_inspect import EMAIL_RE, EXTERNAL_URL_RE, TOKEN_RE, inspect_pbix


def verify_clean_pbix(pbix_path: Path) -> tuple[bool, dict]:
    report = inspect_pbix(pbix_path)
    leaks = {
        "external_urls": report.external_urls,
        "redacted_tokens": report.redacted_tokens,
        "emails_found": report.emails_found,
    }
    is_clean = (
        len(report.external_urls) == 0
        and len(report.redacted_tokens) == 0
        and len(report.emails_found) == 0
    )
    return is_clean, {
        "status": "CLEAN" if is_clean else "FAIL/DETECTED",
        "structure_format": report.structure_format,
        "pbirs_compatible": report.structure_format == "Classic Report Server Layout",
        "cross_page_anomalies": report.cross_page_anomalies,
        "leaks": leaks,
    }


def sanitize_pbix_metadata(
    src_pbix: Path,
    dst_pbix: Path,
    internal_speckle_url: str = "https://portal.local/speckle",
) -> Path:
    """
    Creates a sanitized copy of a .pbix archive by replacing external URLs,
    hardcoded tokens, and emails inside visual.json / Report/Layout without
    corrupting the binary DataModel.
    """
    dst_pbix.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src_pbix, "r") as zin, zipfile.ZipFile(
        dst_pbix, "w", compression=zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith("visual.json") or item.filename == "Report/Layout":
                txt = data.decode("utf-8", errors="replace")
                txt = EXTERNAL_URL_RE.sub(internal_speckle_url, txt)
                txt = TOKEN_RE.sub(
                    lambda m: m.group(0).replace(m.group(1), ""), txt
                )
                txt = re.sub(
                    r'(\\?"userEmail\\?"\s*:\s*\\?")([^"\\]+)(\\?")',
                    r'\1\3',
                    txt,
                )
                # Strip any remaining raw emails except schema/json refs
                txt = EMAIL_RE.sub(
                    lambda m: m.group(0) if m.group(0).endswith(".json") else "",
                    txt,
                )
                data = txt.encode("utf-8")
            zout.writestr(item, data)
    return dst_pbix


def verify_clean_doc(doc_path: Path) -> tuple[bool, dict]:
    if not doc_path.exists() or doc_path.stat().st_size == 0:
        return False, {"status": "FAIL/EMPTY", "file": str(doc_path)}
    txt = doc_path.read_text(encoding="utf-8", errors="replace")
    tokens = TOKEN_RE.findall(txt)
    is_clean = len(tokens) == 0
    return is_clean, {"status": "CLEAN" if is_clean else "FAIL/DETECTED", "tokens": len(tokens)}


def main() -> int:
    parser = argparse.ArgumentParser(description="PBIX Sanitizer & Compliance Verifier")
    parser.add_argument("--verify-clean", dest="verify_path", help="Verify PBIX or doc is clean")
    parser.add_argument("--check-doc-only", action="store_true", help="Check a markdown/text doc instead of PBIX")
    parser.add_argument("--sanitize-out", help="Write sanitized PBIX copy to this path")
    parser.add_argument("--src", help="Source PBIX path when using --sanitize-out")
    args = parser.parse_args()

    if args.sanitize_out:
        src = Path(args.src or args.verify_path)
        out = sanitize_pbix_metadata(src, Path(args.sanitize_out))
        print(f"Sanitized PBIX written to: {out}")

    if args.verify_path:
        target = Path(args.verify_path)
        if args.check_doc_only:
            ok, result = verify_clean_doc(target)
        else:
            ok, result = verify_clean_pbix(target)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if ok else 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
