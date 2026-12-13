import json
from pathlib import Path

import pandas as pd
import pytest

from ai_research_observatory.errors import AnalysisError
from ai_research_observatory.pipeline import _markdown_report, _viewer_config, run_pipeline


def test_default_pipeline_emits_auditable_publication_outputs(tmp_path):
    root = Path(__file__).resolve().parents[1]

    result = run_pipeline(
        root / "config/sources.yml",
        root / "config/research-plan.yml",
        root,
        tmp_path,
    )

    expected_rows = result["source_snapshot"]["coverage"]["expected_country_years"]
    expected_years = {str(year) for year in result["source_snapshot"]["coverage"]["years"]}
    assert result["data_quality"]["row_count"] == expected_rows
    assert set(result["data_quality"]["rows_by_source"].values()) == {expected_rows}
    assert set(result["data_quality"]["unmatched_rows_by_source"].values()) == {0}
    assert result["provenance"]["plan_sha256"]
    assert result["provenance"]["dependencies"]["scipy"]
    assert result["correlations"]
    assert all(row["p_adjusted"] <= 1 for row in result["correlations"])
    assert {row["group"] for row in result["correlations"]} <= expected_years
    assert result["causal_estimates"] == []
    assert len(result["annual_summaries"]) == 5 * len(expected_years)
    assert result["source_snapshot"]["refresh_state"] in {
        "fresh",
        "stale_verified_snapshot",
    }
    assert result["viewer"]["available"]
    assert result["viewer"]["columns"] == [
        "country_code",
        "country_name",
        "year",
        "ai_enterprises_pct",
        "basic_digital_intensity_pct",
        "gdp_per_capita_usd",
        "rd_expenditure_pct_gdp",
        "internet_users_pct",
    ]
    assert json.loads((tmp_path / "latest.json").read_text(encoding="utf-8")) == result
    assert "country_name" in (tmp_path / "latest-data.csv").read_text(encoding="utf-8")
    markdown = (tmp_path / "latest.md").read_text(encoding="utf-8")
    assert "Synthetic demonstration" not in markdown
    assert "ecological" in markdown
    assert "2024" in markdown
    stale_result = result | {
        "source_snapshot": result["source_snapshot"]
        | {"refresh_state": "stale_verified_snapshot"}
    }
    assert "**STALE DATA WARNING:**" in _markdown_report(stale_result)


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
