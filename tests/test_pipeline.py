import json
from pathlib import Path

from ai_research_observatory.pipeline import run_pipeline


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
    assert json.loads((tmp_path / "latest.json").read_text(encoding="utf-8")) == result
    assert "Synthetic demonstration; not empirical evidence" in (tmp_path / "latest.md").read_text(
        encoding="utf-8"
    )
