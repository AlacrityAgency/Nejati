import pytest

from backend.app.analytics.unit_guard import (
    HeterogeneousUnitError,
    normalize_unit,
    validate_unit_homogeneity,
)


def test_unit_guard_blocks_heterogeneous_physical_units():
    assert normalize_unit("متر مکعب") == "m3"
    assert normalize_unit("مترمکعب") == "m3"
    assert normalize_unit("تن") == "ton"

    # Homogeneous (synonyms map to m3) -> allowed
    res = validate_unit_homogeneity([{"unit_name": "متر مکعب"}, {"unit_name": "m3"}])
    assert res.is_homogeneous is True
    assert res.canonical_units == ("m3",)

    # Heterogeneous (ton + m3) -> MUST block
    with pytest.raises(HeterogeneousUnitError):
        validate_unit_homogeneity([{"unit_name": "تن"}, {"unit_name": "مترمکعب"}])

    # Monetary fallback allowed
    res_mon = validate_unit_homogeneity(
        [{"unit_name": "تن"}, {"unit_name": "مترمکعب"}],
        allow_monetary_fallback=True,
        requested_cutoff="1405-09-01",
        active_cutoff="1405-09-15",
    )
    assert res_mon.is_homogeneous is False
    assert res_mon.cutoff_warning is not None
