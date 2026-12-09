from pathlib import Path

import pytest

from flux_core.context import admit_context
from flux_core.plan_act import assert_read_only_tool
from flux_core.repomap import render_bim_repomap
from flux_core.retrieval import build_pack, count_tokens_offline
from flux_core.sentinel import ContextSentinel
from flux_core.surgical import SurgicalPatchError, apply_flux_edits
from flux_core.workspace import PathEscapeError, clean_text, resolve_jailed_path


def test_resolve_jailed_path_blocks_traversal(tmp_path: Path):
    proj_dir = tmp_path / "proj_01"
    proj_dir.mkdir()
    ok = resolve_jailed_path(proj_dir, "Artifacts/chart.png")
    assert ok == (proj_dir / "Artifacts/chart.png").resolve()

    with pytest.raises(PathEscapeError):
        resolve_jailed_path(proj_dir, "../etc/passwd")


def test_clean_text_strips_secrets():
    dirty = "Key is sk-live-secret1234567890 and Bearer abcdefghijklmno"
    cleaned = clean_text(dirty)
    assert "sk-live-secret1234567890" not in cleaned
    assert "abcdefghijklmno" not in cleaned
    assert "[REDACTED]" in cleaned


def test_offline_token_count_and_build_pack():
    toks = count_tokens_offline("سلام دنیا این یک تست آفلاین است")
    assert toks > 0
    packed, used = build_pack(
        [{"file_name": "contract.pdf", "page_number": 3, "chunk_text_clean": "متن بند ۳ قرارداد"}],
        max_tokens=200,
    )
    assert "contract.pdf" in packed
    assert used <= 200


def test_repomap_and_surgical_edit():
    rmap = render_bim_repomap(
        {"A-101": "حفاری", "EL-01": "ستون بتنی", "BOQ-1": "آرماتوربندی"},
        [("A-101", "EL-01"), ("A-101", "BOQ-1")],
        max_tokens=200,
    )
    assert "A-101" in rmap

    orig = "بخش اول\nتاریخ تحویل: ۱۵ آبان ۱۴۰۵\nبخش آخر"
    patch = "<flux-edit>\n<<<<<<< SEARCH\nتاریخ تحویل: ۱۵ آبان ۱۴۰۵\n=======\nتاریخ تحویل: ۳۰ آذر ۱۴۰۵\n>>>>>>> REPLACE\n</flux-edit>"
    res = apply_flux_edits(orig, patch)
    assert "۳۰ آذر ۱۴۰۵" in res.updated_text
    assert "بخش اول" in res.updated_text

    with pytest.raises(SurgicalPatchError):
        apply_flux_edits(orig, "<flux-edit>\n<<<<<<< SEARCH\nNOT_FOUND\n=======\nX\n>>>>>>> REPLACE\n</flux-edit>")


def test_plan_act_and_sentinel():
    assert_read_only_tool("get_cashflow_str_summary")
    with pytest.raises(PermissionError):
        assert_read_only_tool("send_purchase_order")

    sent = ContextSentinel("proj_01", "v1", "1405-09-15", 65.0, ("4D_PLANNING", "5D_COST"))
    assert "NO_LLM_MATH_ONLY_SQL_TOOLS" in sent.render_header()
    ok, _ = admit_context("متن کوتاه", max_input_tokens=100)
    assert ok is True
