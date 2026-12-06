from backend.app.ingestion.mapping_loader import load_crosswalk_mappings


def test_cross_domain_mapping_flags_missing_keys_and_double_counting():
    sheets = {
        "bim_4d_links": [
            {"activity_uid": "A-100", "revit_element_id": "E-1", "allocation_ratio": 1.0, "_row_number": 2},
            {"activity_uid": "A-MISSING", "revit_element_id": "E-1", "allocation_ratio": 1.0, "_row_number": 3},
        ],
        "activity_boq_links": [
            {"activity_uid": "A-100", "boq_row_code": "BOQ-01", "allocation_ratio": 0.6, "_row_number": 2},
            {"activity_uid": "A-101", "boq_row_code": "BOQ-01", "allocation_ratio": 0.6, "_row_number": 3},
        ],
        "procurement_activity_links": [
            {"procurement_item_id": "PR-01", "activity_uid": "A-100", "mapping_source": "crosswalk", "_row_number": 2},
            {"procurement_item_id": "PR-01", "activity_uid": "A-BAD", "mapping_source": "crosswalk", "_row_number": 3},
        ],
    }

    res = load_crosswalk_mappings(
        sheets=sheets,
        valid_activity_uids={"A-100", "A-101"},
        valid_revit_ids={"E-1"},
        valid_boq_codes={"BOQ-01"},
        valid_proc_ids={"PR-01"},
    )

    assert res.bim_4d_links[0]["link_verified"] is True
    assert res.bim_4d_links[1]["link_verified"] is False
    assert res.bim_4d_links[1]["mapping_is_valid"] is False

    assert res.procurement_activity_links[0]["is_verified"] is True
    assert res.procurement_activity_links[1]["is_verified"] is False

    # Double-counting warning for BOQ-01 (0.6 + 0.6 = 1.2 > 1.0001)
    assert any("BOQ-01" in w for w in res.warnings)
    assert len(res.errors) == 2
