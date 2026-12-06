from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.pbix_sanitizer import sanitize_pbix_metadata, verify_clean_pbix

REAL_PBIX = ROOT / "-3338294583669416189_153348618016370.pbix"


def test_real_pbix_detects_leaks_and_pbir():
    assert REAL_PBIX.exists(), f"Missing real PBIX at {REAL_PBIX}"
    is_clean, report = verify_clean_pbix(REAL_PBIX)
    assert is_clean is False
    assert report["status"] == "FAIL/DETECTED"
    assert report["structure_format"] == "PBIR v2.0"
    assert report["pbirs_compatible"] is False
    assert len(report["leaks"]["external_urls"]) >= 4
    assert len(report["leaks"]["redacted_tokens"]) >= 3
    assert len(report["cross_page_anomalies"]) >= 1


def test_sanitized_pbix_is_clean(tmp_path: Path):
    cleaned = tmp_path / "cleaned_report.pbix"
    sanitize_pbix_metadata(REAL_PBIX, cleaned)
    is_clean, report = verify_clean_pbix(cleaned)
    assert report["status"] == "CLEAN", f"Unexpected leaks: {report['leaks']}"
    assert is_clean is True
