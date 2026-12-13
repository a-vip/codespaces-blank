import numpy as np
import pandas as pd
import pytest

from ai_research_observatory.errors import AnalysisError
from ai_research_observatory.statistics import benjamini_hochberg, correlation_analysis


def test_benjamini_hochberg_is_monotone_and_restores_input_order():
    adjusted = benjamini_hochberg([0.04, 0.001, 0.02])

    assert adjusted == pytest.approx([0.04, 0.003, 0.03])


def test_correlation_analysis_reports_effect_interval_and_fdr():
    frame = pd.DataFrame({"x": np.arange(60), "y": np.arange(60) + np.sin(np.arange(60))})

    results = correlation_analysis(frame, ["x", "y"], minimum_n=30, confidence=0.95, seed=7)

    assert [row["method"] for row in results] == ["pearson", "spearman"]
    assert all(row["n"] == 60 and row["estimate"] > 0.99 for row in results)
    assert all(row["ci_low"] <= row["estimate"] <= row["ci_high"] for row in results)
    assert all(0 <= row["p_adjusted"] <= 1 for row in results)


def test_correlation_analysis_rejects_unknown_variables():
    with pytest.raises(AnalysisError, match="Unknown correlation variables"):
        correlation_analysis(pd.DataFrame({"x": range(40)}), ["x", "missing"], 30, 0.95, 1)


def test_correlation_analysis_stratifies_results_and_adjusts_full_family():
    frame = pd.DataFrame(
        {
            "year": [2021] * 30 + [2023] * 30,
            "x": np.arange(60),
            "y": np.arange(60) + np.sin(np.arange(60)),
        }
    )

    results = correlation_analysis(frame, ["x", "y"], 20, 0.95, 7, group_by="year")

    assert {(row["group_by"], row["group"], row["n"]) for row in results} == {
        ("year", "2021", 30),
        ("year", "2023", 30),
    }
    assert len(results) == 4
    assert all(0 <= row["p_adjusted"] <= 1 for row in results)
