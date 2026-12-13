import pytest

from ai_research_observatory.errors import CatalogError
from ai_research_observatory.ingest import load_joined_sources


def test_join_keeps_keys_and_prefixes_colliding_columns(tmp_path):
    (tmp_path / "left.csv").write_text("country,year,value\nA,2020,1\n", encoding="utf-8")
    (tmp_path / "right.csv").write_text("country,year,value\nA,2020,2\n", encoding="utf-8")
    catalog = {
        "left": {
            "path": "left.csv",
            "citation": "Left source",
            "license": "CC0-1.0",
        },
        "right": {
            "path": "right.csv",
            "citation": "Right source",
            "license": "CC0-1.0",
        },
    }

    joined, _ = load_joined_sources(catalog, ["left", "right"], ["country", "year"], tmp_path)

    assert joined.to_dict(orient="records") == [
        {"country": "A", "year": 2020, "value": 1, "right__value": 2}
    ]


def test_join_rejects_duplicate_observation_keys(tmp_path):
    (tmp_path / "duplicate.csv").write_text(
        "country,year,value\nA,2020,1\nA,2020,2\n", encoding="utf-8"
    )
    catalog = {
        "duplicate": {
            "path": "duplicate.csv",
            "citation": "Duplicate source",
            "license": "CC0-1.0",
        }
    }

    with pytest.raises(CatalogError, match="duplicate join keys"):
        load_joined_sources(catalog, ["duplicate"], ["country", "year"], tmp_path)


def test_joins_reject_sources_with_no_shared_observations(tmp_path):
    (tmp_path / "left.csv").write_text("country,year,value\nA,2020,1\n", encoding="utf-8")
    (tmp_path / "right.csv").write_text("country,year,value\nB,2020,2\n", encoding="utf-8")
    catalog = {
        source_id: {
            "path": f"{source_id}.csv",
            "citation": source_id,
            "license": "CC0-1.0",
        }
        for source_id in ("left", "right")
    }

    with pytest.raises(CatalogError, match="no matching observations"):
        load_joined_sources(catalog, ["left", "right"], ["country", "year"], tmp_path)
