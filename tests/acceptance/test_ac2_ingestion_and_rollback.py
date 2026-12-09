import uuid
from pathlib import Path

import pytest

from backend.app.iam.store import ProjectRecord
from backend.app.ingestion.pbirs_client import PbirsClient, PbirsRefreshError
from backend.app.ingestion.publisher import (
    VersionRecord,
    publish_version,
    reset_ingestion_store,
    rollback_version,
)
from backend.app.ingestion.validators import validate_cost_5d_file
from tests.synthetic_data_gen.generate_dataset import generate_project_dataset


def test_ac2_ingestion_validation_atomic_publish_and_rollback(tmp_path: Path):
    ds_dir = generate_project_dataset(tmp_path, 1, scale_gb=0.0)
    ok, errs, _ = validate_cost_5d_file(ds_dir / "cost_5d.xlsx")
    assert ok is True and errs == []

    store = reset_ingestion_store()
    pbirs = PbirsClient(mock_mode=True)
    proj = ProjectRecord(
        project_id=str(uuid.uuid4()),
        project_code="proj_01",
        db_schema_name="proj_01",
        project_title_fa="پروژه ۰۱",
        inbox_unc_path=str(ds_dir),
        pbirs_report_path="/reports/proj_01/Main",
    )

    v1 = VersionRecord(version_id="v1", project_code="proj_01", version_number=1, cutoff_date_jalali="1405-09-01", publish_state="VALIDATED")
    store.add_version(v1)
    publish_version(store, pbirs, "proj_01", "v1", proj.pbirs_report_path, iam_project=proj)
    assert proj.active_version_id == "v1"

    # Failed PBIRS refresh must NOT overwrite v1
    v2 = VersionRecord(version_id="v2", project_code="proj_01", version_number=2, cutoff_date_jalali="1405-09-08", publish_state="VALIDATED")
    store.add_version(v2)
    pbirs.inject_failure = True
    with pytest.raises(PbirsRefreshError):
        publish_version(store, pbirs, "proj_01", "v2", proj.pbirs_report_path, iam_project=proj)
    assert proj.active_version_id == "v1"
    pbirs.inject_failure = False

    # v3 publishes, then rollback restores v1
    v3 = VersionRecord(version_id="v3", project_code="proj_01", version_number=3, cutoff_date_jalali="1405-09-15", publish_state="VALIDATED")
    store.add_version(v3)
    publish_version(store, pbirs, "proj_01", "v3", proj.pbirs_report_path, iam_project=proj)
    assert proj.active_version_id == "v3"

    rollback_version(store, pbirs, "proj_01", report_path=proj.pbirs_report_path, iam_project=proj)
    assert proj.active_version_id == "v1"
