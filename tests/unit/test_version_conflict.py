from backend.app.rag.conflict_detector import (
    compute_canonical_key,
    detect_version_conflicts,
)


def test_version_conflict_detector_flags_rev1_and_rev2():
    assert compute_canonical_key("Contract_Main_Rev1.pdf") == "contract_main"
    assert compute_canonical_key("Contract_Main_Rev2.pdf") == "contract_main"

    docs = [
        {
            "version_id": "v1",
            "doc_blob_id": "blob_1",
            "file_name": "Contract_Rev1.pdf",
            "doc_version_label": "Rev1",
            "has_version_conflict": False,
            "conflict_summary_fa": None,
            "is_deleted_in_version": False,
        },
        {
            "version_id": "v1",
            "doc_blob_id": "blob_2",
            "file_name": "Contract_Rev2.pdf",
            "doc_version_label": "Rev2",
            "has_version_conflict": False,
            "conflict_summary_fa": None,
            "is_deleted_in_version": False,
        },
    ]

    conflicted = detect_version_conflicts(docs)
    assert len(conflicted) == 2
    assert all(d["has_version_conflict"] is True for d in docs)
    assert "Contract_Rev1.pdf" in docs[0]["conflict_summary_fa"]
    assert "Contract_Rev2.pdf" in docs[0]["conflict_summary_fa"]
