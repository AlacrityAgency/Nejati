from pathlib import Path

from workers.tasks_ingest import SmbPollingWatcher, compute_sha256


def test_smb_polling_skips_partial_copy_and_deduplicates_sha256(tmp_path: Path):
    inbox = tmp_path / "Inbox"
    staging = tmp_path / "Staging"
    inbox.mkdir()

    watcher = SmbPollingWatcher(stability_delay_sec=3.0)
    f = inbox / "cost_5d.xlsx"

    # T=0: file is still being written (first scan)
    f.write_bytes(b"partial-chunk-1")
    r1 = watcher.scan_inbox("proj_01", inbox, staging, now_ts=100.0)
    assert "cost_5d.xlsx" in r1.pending_copy
    assert r1.staged_files == []

    # T=2s: file grew (still copying)
    f.write_bytes(b"partial-chunk-1-and-2")
    r2 = watcher.scan_inbox("proj_01", inbox, staging, now_ts=102.0)
    assert "cost_5d.xlsx" in r2.pending_copy
    assert r2.staged_files == []

    # T=4s: stability delay not yet elapsed since T=2s (only 2s elapsed)
    r3 = watcher.scan_inbox("proj_01", inbox, staging, now_ts=104.0)
    assert "cost_5d.xlsx" in r3.pending_copy
    assert r3.staged_files == []

    # T=6s: >= 3s elapsed with unchanged size & mtime -> staged!
    r4 = watcher.scan_inbox("proj_01", inbox, staging, now_ts=106.0)
    assert len(r4.staged_files) == 1
    sha = r4.staged_files[0]["sha256_hash"]
    assert sha == compute_sha256(f)

    # Re-scan with known_hashes -> skipped as unchanged
    r5 = watcher.scan_inbox("proj_01", inbox, staging, known_hashes={"cost_5d.xlsx": sha}, now_ts=110.0)
    assert "cost_5d.xlsx" in r5.pending_copy
    r6 = watcher.scan_inbox("proj_01", inbox, staging, known_hashes={"cost_5d.xlsx": sha}, now_ts=114.0)
    assert "cost_5d.xlsx" in r6.skipped_unchanged
    assert r6.staged_files == []
