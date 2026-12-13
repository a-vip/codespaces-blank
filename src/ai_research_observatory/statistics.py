"""Association analyses with uncertainty and family-wise false-discovery control."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd
from scipy import stats

from ai_research_observatory.errors import AnalysisError


def benjamini_hochberg(p_values: Sequence[float]) -> list[float]:
    """Return monotone Benjamini-Hochberg adjusted p-values in input order."""
    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1 or np.any(~np.isfinite(values)) or np.any((values < 0) | (values > 1)):
        raise AnalysisError("P-values must be finite numbers between zero and one.")
    count = len(values)
    if count == 0:
        return []
    order = np.argsort(values)
    ranked = values[order] * count / np.arange(1, count + 1)
    adjusted_sorted = np.minimum.accumulate(ranked[::-1])[::-1].clip(max=1)
    adjusted = np.empty(count)
    adjusted[order] = adjusted_sorted
    return adjusted.tolist()


def _pearson_ci(correlation: float, n: int, confidence: float) -> tuple[float, float]:
    if n <= 3 or abs(correlation) >= 1:
        return correlation, correlation
    z = np.arctanh(correlation)
    margin = stats.norm.ppf(0.5 + confidence / 2) / np.sqrt(n - 3)
    lower, upper = np.tanh([z - margin, z + margin])
    return float(lower), float(upper)


def _spearman_ci(x: np.ndarray, y: np.ndarray, confidence: float, seed: int) -> tuple[float, float]:
    if len(x) < 4:
        coefficient = float(stats.spearmanr(x, y).statistic)
        return coefficient, coefficient
    rng = np.random.default_rng(seed)
    bootstrapped = np.empty(1000)
    for index in range(len(bootstrapped)):
        sample = rng.integers(0, len(x), size=len(x))
        value = stats.spearmanr(x[sample], y[sample]).statistic
        bootstrapped[index] = value if np.isfinite(value) else np.nan
    finite = bootstrapped[np.isfinite(bootstrapped)]
    if len(finite) < 100:
        raise AnalysisError("Too many degenerate bootstrap samples for a Spearman interval.")
    alpha = 1 - confidence
    lower, upper = np.quantile(finite, [alpha / 2, 1 - alpha / 2])
    return float(lower), float(upper)


def correlation_analysis(
    frame: pd.DataFrame,
    variables: list[str],
    minimum_n: int,
    confidence: float,
    seed: int,
    group_by: str | None = None,
) -> list[dict]:
    if len(variables) < 2:
        raise AnalysisError("At least two correlation variables must be selected.")
    if len(variables) != len(set(variables)):
        raise AnalysisError("Correlation variable names must be unique.")
    missing = [column for column in variables if column not in frame.columns]
    if missing:
        raise AnalysisError(f"Unknown correlation variables: {', '.join(missing)}.")
    if group_by is not None and group_by not in frame.columns:
        raise AnalysisError(f"Unknown correlation grouping variable: {group_by}.")
    if group_by in variables:
        raise AnalysisError(
            "The correlation grouping variable cannot also be an analysis variable."
        )
    results = []
    groups = (
        [(None, frame)]
        if group_by is None
        else frame.groupby(group_by, sort=True, dropna=True)
    )
    for group_value, group_frame in groups:
        for left_index, left in enumerate(variables):
            for right in variables[left_index + 1 :]:
                pair = (
                    group_frame[[left, right]]
                    .apply(pd.to_numeric, errors="coerce")
                    .replace([np.inf, -np.inf], np.nan)
                    .dropna()
                )
                x = pair[left].to_numpy(dtype=float)
                y = pair[right].to_numpy(dtype=float)
                if len(pair) < minimum_n or np.ptp(x) == 0 or np.ptp(y) == 0:
                    continue
                for method in ("pearson", "spearman"):
                    result = stats.pearsonr(x, y) if method == "pearson" else stats.spearmanr(x, y)
                    coefficient = float(result.statistic)
                    interval = (
                        _pearson_ci(coefficient, len(pair), confidence)
                        if method == "pearson"
                        else _spearman_ci(x, y, confidence, seed + len(results))
                    )
                    row = {
                        "x": left,
                        "y": right,
                        "method": method,
                        "n": int(len(pair)),
                        "estimate": coefficient,
                        "ci_low": interval[0],
                        "ci_high": interval[1],
                        "p_value": float(result.pvalue),
                    }
                    if group_by is not None:
                        row["group_by"] = group_by
                        row["group"] = str(group_value)
                    results.append(row)
    adjusted = benjamini_hochberg([row["p_value"] for row in results])
    for row, p_adjusted in zip(results, adjusted, strict=True):
        row["p_adjusted"] = p_adjusted
    return results
