"""An explicitly assumption-bound linear g-computation estimator for binary treatments."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from ai_research_observatory.errors import AnalysisError
from ai_research_observatory.statistics import benjamini_hochberg


def _design_matrix(frame: pd.DataFrame, treatment: str, covariates: list[str]) -> np.ndarray:
    columns = [np.ones(len(frame)), frame[treatment].to_numpy(dtype=float)]
    columns.extend(frame[column].to_numpy(dtype=float) for column in covariates)
    return np.column_stack(columns)


def _estimate(
    frame: pd.DataFrame,
    treatment: str,
    outcome: str,
    covariates: list[str],
    confidence: float,
) -> dict:
    design = _design_matrix(frame, treatment, covariates)
    values = frame[outcome].to_numpy(dtype=float)
    n, parameter_count = design.shape
    if n <= parameter_count:
        raise AnalysisError(
            f"Not enough complete observations for {parameter_count} model parameters."
        )
    if np.linalg.matrix_rank(design) < parameter_count:
        raise AnalysisError("Adjustment model is rank deficient; remove redundant covariates.")
    if np.linalg.cond(design) > 1e10:
        raise AnalysisError("Adjustment model is ill-conditioned; rescale or revise covariates.")
    inverse = np.linalg.inv(design.T @ design)
    coefficients = inverse @ design.T @ values
    residuals = values - design @ coefficients
    leverage = np.einsum("ij,jk,ik->i", design, inverse, design)
    corrected = residuals / np.maximum(1 - leverage, 1e-8)
    meat = (design * corrected[:, None]).T @ (design * corrected[:, None])
    robust_covariance = inverse @ meat @ inverse
    standard_error = float(np.sqrt(max(robust_covariance[1, 1], 0)))
    degrees_of_freedom = n - parameter_count
    statistic = (
        float(coefficients[1] / standard_error)
        if standard_error
        else (0.0 if coefficients[1] == 0 else np.inf)
    )
    p_value = float(2 * stats.t.sf(abs(statistic), degrees_of_freedom))
    critical_value = float(stats.t.ppf(0.5 + confidence / 2, degrees_of_freedom))
    return {
        "estimate": float(coefficients[1]),
        "standard_error_hc3": standard_error,
        "ci_low_hc3": float(coefficients[1] - critical_value * standard_error),
        "ci_high_hc3": float(coefficients[1] + critical_value * standard_error),
        "p_value": p_value,
        "n": int(n),
        "treated_n": int((frame[treatment] == 1).sum()),
        "control_n": int((frame[treatment] == 0).sum()),
    }


def _overlap_diagnostics(frame: pd.DataFrame, treatment: str, covariates: list[str]) -> dict:
    treated = frame[frame[treatment] == 1]
    controls = frame[frame[treatment] == 0]
    diagnostics = {}
    for covariate in covariates:
        lower = max(float(treated[covariate].min()), float(controls[covariate].min()))
        upper = min(float(treated[covariate].max()), float(controls[covariate].max()))
        if lower > upper:
            diagnostics[covariate] = {
                "common_range": None,
                "treated_in_range": 0.0,
                "control_in_range": 0.0,
            }
            continue
        diagnostics[covariate] = {
            "common_range": [lower, upper],
            "treated_in_range": float(treated[covariate].between(lower, upper).mean()),
            "control_in_range": float(controls[covariate].between(lower, upper).mean()),
        }
    return diagnostics


def causal_analysis(
    frame: pd.DataFrame,
    hypotheses: list[dict],
    minimum_n: int,
    seed: int,
    bootstrap_replicates: int,
    confidence: float = 0.95,
) -> list[dict]:
    results = []
    for hypothesis in hypotheses:
        if not isinstance(hypothesis, dict):
            raise AnalysisError("Each causal hypothesis must be a mapping.")
        name = hypothesis.get("id")
        treatment = hypothesis.get("treatment")
        outcome = hypothesis.get("outcome")
        covariates = hypothesis.get("covariates", [])
        if not all(isinstance(value, str) and value for value in (name, treatment, outcome)):
            raise AnalysisError("Each hypothesis needs string 'id', 'treatment', and 'outcome'.")
        if not isinstance(covariates, list) or any(
            not isinstance(item, str) for item in covariates
        ):
            raise AnalysisError(f"Hypothesis '{name}' covariates must be a list of column names.")
        if len(covariates) != len(set(covariates)) or treatment in covariates:
            raise AnalysisError(f"Hypothesis '{name}' has duplicate or invalid covariates.")
        columns = [treatment, outcome, *covariates]
        missing = [column for column in columns if column not in frame.columns]
        if missing:
            raise AnalysisError(
                f"Hypothesis '{name}' references missing columns: {', '.join(missing)}."
            )
        complete = (
            frame[columns]
            .apply(pd.to_numeric, errors="coerce")
            .replace([np.inf, -np.inf], np.nan)
            .dropna()
            .copy()
        )
        treatment_values = set(complete[treatment].unique())
        if not treatment_values.issubset({0, 1}):
            raise AnalysisError(f"Hypothesis '{name}' treatment must be coded as 0/1.")
        complete[treatment] = complete[treatment].astype(int)
        if set(complete[treatment].unique()) != {0, 1}:
            raise AnalysisError(
                f"Hypothesis '{name}' requires observations in both treatment groups."
            )
        if len(complete) < minimum_n:
            raise AnalysisError(
                f"Hypothesis '{name}' has {len(complete)} complete rows; "
                f"the minimum is {minimum_n}."
            )
        estimate = _estimate(complete, treatment, outcome, covariates, confidence)
        rng = np.random.default_rng(seed + len(results))
        bootstrap_estimates = []
        for _ in range(bootstrap_replicates):
            indices = rng.integers(0, len(complete), size=len(complete))
            sample = complete.iloc[indices]
            if set(sample[treatment].unique()) != {0, 1}:
                continue
            try:
                bootstrap_estimates.append(
                    _estimate(sample, treatment, outcome, covariates, confidence)["estimate"]
                )
            except AnalysisError:
                continue
        if len(bootstrap_estimates) < max(100, bootstrap_replicates // 2):
            raise AnalysisError(
                f"Hypothesis '{name}' had too few valid bootstrap replicates; "
                "increase the sample size or revise the model."
            )
        estimate["ci_low_bootstrap"], estimate["ci_high_bootstrap"] = map(
            float,
            np.quantile(bootstrap_estimates, [(1 - confidence) / 2, 1 - (1 - confidence) / 2]),
        )
        estimate["id"] = name
        estimate["treatment"] = treatment
        estimate["outcome"] = outcome
        estimate["covariates"] = covariates
        estimate["rationale"] = hypothesis.get("rationale", "")
        estimate["primary"] = bool(hypothesis.get("primary", False))
        estimate["overlap"] = _overlap_diagnostics(complete, treatment, covariates)
        estimate["interpretation"] = (
            "Adjusted observational association; causal interpretation requires the declared "
            "exchangeability, consistency, positivity, and model assumptions."
        )
        results.append(estimate)
    adjusted = benjamini_hochberg([row["p_value"] for row in results])
    for row, p_adjusted in zip(results, adjusted, strict=True):
        row["p_adjusted"] = p_adjusted
    return results
