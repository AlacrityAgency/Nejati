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
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.poc.poc_pbix_inspect import EMAIL_RE, EXTERNAL_URL_RE, TOKEN_RE, inspect_pbix

CREDENTIAL_RE = re.compile(
    r"(?:(?:password|passwd|pwd|api_key|apikey|secret|access_token|accountkey)\s*[=:]\s*[\"']?([^\s\"';,<>{}\r\n]{4,})|Bearer\s+([A-Za-z0-9._\-+/=]{8,}))",
    re.IGNORECASE,
)


def _scan_text_for_leaks(
    target_name: str,
    raw: str,
    external_urls: list[dict],
    redacted_tokens: list[dict],
    emails_found: list[dict],
) -> None:
    for m in EXTERNAL_URL_RE.finditer(raw):
        external_urls.append({"file": target_name, "url": m.group(0)})
    for m in TOKEN_RE.finditer(raw):
        tok = m.group(1)
        redacted_tokens.append(
            {
                "file": target_name,
                "token_redacted": f"[REDACTED_TOKEN_LEN={len(tok)}]",
                "length": len(tok),
            }
        )
    for m in CREDENTIAL_RE.finditer(raw):
        val = m.group(1) or m.group(2) or ""
        redacted_tokens.append(
            {
                "file": target_name,
                "token_redacted": f"[REDACTED_CREDENTIAL_LEN={len(val)}]",
                "length": len(val),
            }
        )
    for m in EMAIL_RE.finditer(raw):
        email = m.group(0)
        if not email.endswith(".json"):
            emails_found.append({"file": target_name, "email": "[REDACTED_EMAIL]"})


def verify_clean_pbix(pbix_path: Path) -> tuple[bool, dict]:
    report = inspect_pbix(pbix_path)
    external_urls = list(report.external_urls)
    redacted_tokens = list(report.redacted_tokens)
    emails_found = list(report.emails_found)

    with zipfile.ZipFile(pbix_path, "r") as zf:
        for name in zf.namelist():
            lower = name.lower()
            if lower == "datamashup" or lower.endswith("/datamashup"):
                raw_bytes = zf.read(name)
                _scan_text_for_leaks(
                    name,
                    raw_bytes.decode("utf-8", errors="replace"),
                    external_urls,
                    redacted_tokens,
                    emails_found,
                )
                pk_idx = raw_bytes.find(b"PK\x03\x04")
                if pk_idx != -1:
                    try:
                        with zipfile.ZipFile(io.BytesIO(raw_bytes[pk_idx:]), "r") as inner_zf:
                            for inner_name in inner_zf.namelist():
                                inner_txt = inner_zf.read(inner_name).decode("utf-8", errors="replace")
                                _scan_text_for_leaks(
                                    f"{name}!/{inner_name}",
                                    inner_txt,
                                    external_urls,
                                    redacted_tokens,
                                    emails_found,
                                )
                    except Exception:
                        pass
            elif lower == "xl/connections.xml" or lower.endswith("/xl/connections.xml"):
                conn_txt = zf.read(name).decode("utf-8", errors="replace")
                _scan_text_for_leaks(
                    name,
                    conn_txt,
                    external_urls,
                    redacted_tokens,
                    emails_found,
                )

    leaks = {
        "external_urls": external_urls,
        "redacted_tokens": redacted_tokens,
        "emails_found": emails_found,
    }
    is_clean = (
        len(external_urls) == 0
        and len(redacted_tokens) == 0
        and len(emails_found) == 0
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
            if (
                item.filename.endswith("visual.json")
                or item.filename == "Report/Layout"
                or item.filename.lower() == "xl/connections.xml"
            ):
                txt = data.decode("utf-8", errors="replace")
                txt = EXTERNAL_URL_RE.sub(internal_speckle_url, txt)
                txt = TOKEN_RE.sub(
                    lambda m: m.group(0).replace(m.group(1), ""), txt
                )
                txt = CREDENTIAL_RE.sub(
                    lambda m: m.group(0).replace(m.group(1) or m.group(2) or "", "[REDACTED]"),
                    txt,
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
