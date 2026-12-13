import json
from pathlib import Path

import pandas as pd
import pytest

from ai_research_observatory.errors import AnalysisError
from ai_research_observatory.pipeline import _viewer_config, run_pipeline


def test_default_pipeline_emits_auditable_publication_outputs(tmp_path):
    root = Path(__file__).resolve().parents[1]

    result = run_pipeline(
        root / "config/sources.yml",
        root / "config/research-plan.yml",
        root,
        tmp_path,
    )

    assert result["data_quality"]["row_count"] == 600
    assert result["data_quality"]["rows_by_source"] == {"fictional-ai-adoption-cross-section": 600}
    assert result["data_quality"]["unmatched_rows_by_source"] == {
        "fictional-ai-adoption-cross-section": 0
    }
    assert result["provenance"]["plan_sha256"]
    assert result["provenance"]["dependencies"]["scipy"]
    assert len(result["correlations"]) == 12
    assert result["causal_estimates"][0]["estimate"] > 0
    assert result["viewer"]["available"]
    assert result["viewer"]["columns"] == [
        "year",
        "digital_access",
        "ai_adoption",
        "productivity_index",
    ]
    assert json.loads((tmp_path / "latest.json").read_text(encoding="utf-8")) == result
    assert "observation_id" not in (tmp_path / "latest-data.csv").read_text(encoding="utf-8")
    assert "Synthetic demonstration; not empirical evidence" in (tmp_path / "latest.md").read_text(
        encoding="utf-8"
    )


def test_viewer_refuses_to_publish_unapproved_source_rows():
    with pytest.raises(AnalysisError, match="public_data: true"):
        _viewer_config(
            {"viewer": {"publish_data": True, "variables": ["measure"], "max_rows": 10}},
            pd.DataFrame({"measure": [1, 2]}),
            [{"id": "restricted", "public_data": False}],
        )


def test_viewer_enforces_explicit_row_cap():
    with pytest.raises(AnalysisError, match="above viewer.max_rows"):
        _viewer_config(
            {"viewer": {"publish_data": True, "variables": ["measure"], "max_rows": 1}},
            pd.DataFrame({"measure": [1, 2]}),
            [{"id": "public", "public_data": True}],
        )
