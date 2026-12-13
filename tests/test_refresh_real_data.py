import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

REFRESH_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "refresh_real_data.py"
SPEC = importlib.util.spec_from_file_location("refresh_real_data", REFRESH_SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load source refresh script from {REFRESH_SCRIPT}.")
refresh_real_data = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(refresh_real_data)


def _write_snapshot(tmp_path, monkeypatch):
    filename = "official.csv"
    content = b"country,measure\nA,1\n"
    (tmp_path / filename).write_bytes(content)
    metadata = {
        "retrieved_at_utc": "2026-01-01T00:00:00+00:00",
        "coverage": {"country_count": 1, "years": [2025]},
        "files": {filename: {"sha256": hashlib.sha256(content).hexdigest()}},
    }
    (tmp_path / "source_snapshot.json").write_text(json.dumps(metadata), encoding="utf-8")
    monkeypatch.setattr(refresh_real_data, "DATASET_SPECS", {filename: {}})


def test_refresh_fallback_marks_hash_verified_official_snapshot_stale(tmp_path, monkeypatch):
    _write_snapshot(tmp_path, monkeypatch)

    def fail_refresh(_output_dir):
        raise refresh_real_data.RefreshError("provider unavailable")

    monkeypatch.setattr(refresh_real_data, "refresh", fail_refresh)

    metadata, refreshed = refresh_real_data.refresh_with_fallback(tmp_path)

    assert not refreshed
    assert metadata["refresh_state"] == "stale_verified_snapshot"
    assert metadata["last_refresh_error"] == "provider unavailable"
    assert metadata["retrieved_at_utc"] == "2026-01-01T00:00:00+00:00"


def test_refresh_fallback_rejects_modified_snapshot(tmp_path, monkeypatch):
    _write_snapshot(tmp_path, monkeypatch)
    (tmp_path / "official.csv").write_text("country,measure\nA,999\n", encoding="utf-8")

    def fail_refresh(_output_dir):
        raise refresh_real_data.RefreshError("provider unavailable")

    monkeypatch.setattr(refresh_real_data, "refresh", fail_refresh)

    with pytest.raises(refresh_real_data.RefreshError, match="no verified real-data snapshot"):
        refresh_real_data.refresh_with_fallback(tmp_path)
