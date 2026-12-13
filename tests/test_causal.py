import numpy as np
import pandas as pd
import pytest

from ai_research_observatory.causal import causal_analysis
from ai_research_observatory.errors import AnalysisError


def test_adjusted_observational_estimate_recovers_simulated_linear_signal():
    rng = np.random.default_rng(42)
    n = 1200
    confounder = rng.normal(size=n)
    treatment = rng.binomial(1, 1 / (1 + np.exp(-confounder)))
    outcome = 2.5 * treatment + 1.8 * confounder + rng.normal(0, 1, n)
    frame = pd.DataFrame({"treated": treatment, "outcome": outcome, "confounder": confounder})

    result = causal_analysis(
        frame,
        [
            {
                "id": "known-simulation",
                "treatment": "treated",
                "outcome": "outcome",
                "covariates": ["confounder"],
            }
        ],
        minimum_n=30,
        seed=17,
        bootstrap_replicates=250,
    )[0]

    assert result["estimate"] == pytest.approx(2.5, abs=0.15)
    assert result["ci_low_hc3"] < 2.5 < result["ci_high_hc3"]
    assert result["ci_low_bootstrap"] < 2.5 < result["ci_high_bootstrap"]
    assert result["treated_n"] + result["control_n"] == n
    assert "causal interpretation requires" in result["interpretation"]


def test_treatment_values_are_not_silently_truncated():
    frame = pd.DataFrame(
        {"treated": [0, 1, 0.5, 1, 0, 1], "outcome": [1, 2, 1, 3, 0, 4], "x": range(6)}
    )
    with pytest.raises(AnalysisError, match="coded as 0/1"):
        causal_analysis(
            frame,
            [
                {
                    "id": "bad-coding",
                    "treatment": "treated",
                    "outcome": "outcome",
                    "covariates": ["x"],
                }
            ],
            minimum_n=4,
            seed=1,
            bootstrap_replicates=200,
        )
