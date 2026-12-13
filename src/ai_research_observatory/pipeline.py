"""Orchestrate the source, analysis, provenance, and publication layers."""

from __future__ import annotations

import hashlib
import json
import platform
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import scipy

from ai_research_observatory import __version__
from ai_research_observatory.catalog import load_catalog
from ai_research_observatory.causal import causal_analysis
from ai_research_observatory.config import load_plan
from ai_research_observatory.errors import AnalysisError
from ai_research_observatory.ingest import load_joined_sources
from ai_research_observatory.statistics import correlation_analysis


def _validate_analysis_config(plan: dict[str, Any]) -> dict[str, Any]:
    config = plan["analysis"]
    if not isinstance(config, dict):
        raise AnalysisError("'analysis' must be a mapping.")
    settings = {
        "minimum_n": config.get("minimum_n", 30),
        "confidence": config.get("confidence", 0.95),
        "random_seed": config.get("random_seed", 2026),
        "bootstrap_replicates": config.get("bootstrap_replicates", 1000),
        "fdr_alpha": config.get("fdr_alpha", 0.05),
        "minimum_interesting_correlation": config.get("minimum_interesting_correlation", 0.3),
    }
    if not isinstance(settings["minimum_n"], int) or settings["minimum_n"] < 4:
        raise AnalysisError("'analysis.minimum_n' must be an integer of at least four.")
    if (
        not isinstance(settings["bootstrap_replicates"], int)
        or settings["bootstrap_replicates"] < 200
    ):
        raise AnalysisError("'analysis.bootstrap_replicates' must be an integer of at least 200.")
    if not isinstance(settings["random_seed"], int):
        raise AnalysisError("'analysis.random_seed' must be an integer.")
    for key in ("confidence", "fdr_alpha", "minimum_interesting_correlation"):
        value = settings[key]
        if not isinstance(value, (int, float)) or not 0 < value < 1:
            raise AnalysisError(f"'analysis.{key}' must be a number strictly between zero and one.")
    if "discovery" in config:
        discovery = config["discovery"]
        if not isinstance(discovery, dict):
            raise AnalysisError("'analysis.discovery' must be a mapping.")
        for key in ("time_column", "entity_column"):
            if key in discovery and (not isinstance(discovery[key], str) or not discovery[key]):
                raise AnalysisError(f"'analysis.discovery.{key}' must be a non-empty column name.")
        minimum_entities = discovery.get("minimum_matched_entities", settings["minimum_n"])
        if (
            not isinstance(minimum_entities, int)
            or isinstance(minimum_entities, bool)
            or minimum_entities < settings["minimum_n"]
        ):
            raise AnalysisError(
                "'analysis.discovery.minimum_matched_entities' must be an integer "
                "at least as large as 'minimum_n'."
            )
    return settings


def _viewer_config(plan: dict[str, Any], frame: pd.DataFrame, sources: list[dict]) -> dict:
    config = plan.get("viewer", {})
    if not isinstance(config, dict):
        raise AnalysisError("'viewer' must be a mapping.")
    enabled = config.get("publish_data", False)
    if not isinstance(enabled, bool):
        raise AnalysisError("'viewer.publish_data' must be true or false.")
    if not enabled:
        return {"available": False, "reason": "Data export is disabled in the research plan."}
    if any(not source["public_data"] for source in sources):
        raise AnalysisError(
            "The interactive data viewer requires every selected source to declare "
            "'public_data: true' after license and redistribution review."
        )
    columns = config.get("variables")
    if (
        not isinstance(columns, list)
        or not columns
        or any(not isinstance(column, str) or not column for column in columns)
    ):
        raise AnalysisError("'viewer.variables' must be a non-empty list of column names.")
    if len(columns) != len(set(columns)):
        raise AnalysisError("'viewer.variables' must not contain duplicate columns.")
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise AnalysisError(f"Unknown viewer variables: {', '.join(missing)}.")
    max_rows = config.get("max_rows", 10_000)
    if not isinstance(max_rows, int) or isinstance(max_rows, bool) or max_rows < 1:
        raise AnalysisError("'viewer.max_rows' must be a positive integer.")
    if len(frame) > max_rows:
        raise AnalysisError(
            f"Joined data has {len(frame)} rows, above viewer.max_rows ({max_rows}); "
            "raise the explicit cap or reduce the public export."
        )
    return {"available": True, "columns": columns, "row_count": int(len(frame))}


def _time_series_summaries(
    frame: pd.DataFrame,
    variables: list[str],
    time_column: str,
    entity_column: str,
    minimum_entities: int,
) -> tuple[list[dict], list[dict]]:
    for column in (time_column, entity_column):
        if column not in frame.columns:
            raise AnalysisError(f"Research discovery settings reference missing column '{column}'.")
    annual = []
    numeric = frame[[time_column, entity_column, *variables]].copy()
    for variable in variables:
        numeric[variable] = pd.to_numeric(numeric[variable], errors="coerce")
    numeric = numeric.replace([np.inf, -np.inf], np.nan)
    for period, group in numeric.groupby(time_column, sort=True, dropna=True):
        for variable in variables:
            values = group[variable].dropna()
            annual.append(
                {
                    "period": str(period),
                    "variable": variable,
                    "n": int(len(values)),
                    "mean": float(values.mean()) if len(values) else None,
                    "median": float(values.median()) if len(values) else None,
                }
            )

    changes = []
    for variable in variables:
        panel = numeric[[entity_column, time_column, variable]].dropna()
        pivot = panel.pivot(index=entity_column, columns=time_column, values=variable)
        periods = sorted(pivot.columns.tolist())
        comparison = None
        for first_index, first_period in enumerate(periods[:-1]):
            for last_period in reversed(periods[first_index + 1 :]):
                paired = pivot[[first_period, last_period]].dropna()
                if len(paired) >= minimum_entities:
                    differences = paired[last_period] - paired[first_period]
                    comparison = {
                        "variable": variable,
                        "start_period": str(first_period),
                        "end_period": str(last_period),
                        "matched_entities": int(len(paired)),
                        "mean_change": float(differences.mean()),
                        "median_change": float(differences.median()),
                        "interpretation": (
                            "Descriptive change for the same reporting entities only; "
                            "no significance or causal effect is inferred."
                        ),
                    }
                    break
            if comparison is not None:
                break
        if comparison is not None:
            changes.append(comparison)
    return annual, changes


def _load_source_snapshot(project_root: Path) -> dict | None:
    path = project_root / "data" / "source_snapshot.json"
    if not path.exists():
        return None
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AnalysisError(f"Cannot read official source snapshot metadata {path}: {exc}") from exc
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("sources"), dict):
        raise AnalysisError(f"Official source snapshot metadata {path} is malformed.")
    return snapshot


def _markdown_report(result: dict[str, Any]) -> str:
    config = result["settings"]
    snapshot = result.get("source_snapshot")
    lines = [
        f"# {result['project']['name']}",
        "",
        f"> **Evidence status:** "
        f"{result['project'].get('status', 'Exploratory; not peer reviewed')}.",
        "> This automated report is a research aid, not a causal verdict or "
        "publication-ready claim.",
    ]
    if snapshot and snapshot.get("refresh_state") == "stale_verified_snapshot":
        lines.extend(
            [
                "",
                "> **STALE DATA WARNING:** The scheduled official API refresh failed. "
                "This report uses the last hash-verified real-data snapshot from "
                f"`{snapshot.get('retrieved_at_utc', 'unknown date')}`. "
                "See `source_snapshot.json` for the failed refresh details.",
            ]
        )
    lines.extend(
        [
            "",
            f"- Generated: {result['generated_at']}",
            f"- Plan SHA-256: `{result['provenance']['plan_sha256']}`",
            f"Joined-data fingerprint: `{result['provenance']['joined_data_sha256']}`",
            "",
            "## At a glance",
            "",
            f"- Joined observations: {result['data_quality']['row_count']}",
            f"- Missing values in joined data: {result['data_quality']['missing_value_count']}",
            f"- Source datasets: {len(result['sources'])}",
            f"- Exploratory association tests: {len(result['correlations'])}",
            f"- Predeclared adjusted hypotheses: {len(result['causal_estimates'])}",
            f"- Interactive data viewer: "
            f"{'available' if result['viewer']['available'] else 'disabled'}",
            f"- Confidence level: {config['confidence']:.0%}",
            f"- False-discovery rate target: {config['fdr_alpha']:.0%}",
            "",
            "## Data sources and provenance",
            "",
            (
                f"Official data snapshot: `{snapshot.get('refresh_state', 'unknown')}`; "
                f"retrieved `{snapshot.get('retrieved_at_utc', 'unknown')}`. "
                "The exact API requests, provider update dates, country crosswalk, and file hashes "
                "are recorded in the [machine-readable report](latest.json)."
                if snapshot
                else "No official API snapshot metadata was available for this run."
            ),
            "",
            "| Source | Rows in | Unmatched | Citation | License |",
            "| --- | ---: | ---: | --- | --- |",
        ]
    )
    for source in result["sources"]:
        citation = str(source["citation"]).replace("|", "\\|").replace("\n", " ")
        license_name = str(source["license"]).replace("|", "\\|").replace("\n", " ")
        unmatched = result["data_quality"]["unmatched_rows_by_source"][source["id"]]
        lines.append(
            f"| `{source['id']}` | {source['row_count']} | {unmatched} | "
            f"{citation} | {license_name} |"
        )
    lines.extend(["", "## Exploratory associations", ""])
    if not result["correlations"]:
        lines.append("No variable pairs met the minimum sample-size and variability requirements.")
    else:
        lines.extend(
            [
                "Each association is estimated within its survey-year stratum. Intervals for "
                "Pearson coefficients use Fisher's z transform; Spearman intervals use percentile "
                "bootstrap resampling. Adjusted p-values use Benjamini-Hochberg across the "
                "complete pair/method/year test family.",
                "",
                f"| Variables | Stratum | Method | n | Estimate | {config['confidence']:.0%} CI | "
                "Raw p | BH-adjusted p |",
                "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in sorted(result["correlations"], key=lambda item: item["p_adjusted"]):
            lines.append(
                f"| {row['x']} / {row['y']} | "
                f"{row.get('group', 'all observations')} | {row['method']} | {row['n']} | "
                f"{row['estimate']:.3f} | [{row['ci_low']:.3f}, {row['ci_high']:.3f}] | "
                f"{row['p_value']:.3g} | {row['p_adjusted']:.3g} |"
            )
    lines.extend(
        [
            "",
            "## Year-by-year landscape",
            "",
            "These are descriptive country medians and means. Country coverage changes by "
            "indicator and year; see the non-missing sample count for each row.",
            "",
            "| Year | Measure | Countries with data | Mean | Median |",
            "| --- | --- | ---: | ---: | ---: |",
        ]
    )
    for row in result["annual_summaries"]:
        mean = "—" if row["mean"] is None else f"{row['mean']:.2f}"
        median = "—" if row["median"] is None else f"{row['median']:.2f}"
        lines.append(
            f"| {row['period']} | {row['variable']} | {row['n']} | {mean} | {median} |"
        )
    lines.extend(["", "## Matched-country changes", ""])
    if result["temporal_comparisons"]:
        lines.extend(
            [
                "For a less misleading comparison, the automated scan pairs the same countries "
                "at two reported time points. Values remain descriptive: surveys, coverage, "
                "definitions and other conditions can change.",
                "",
                "| Measure | Start → end | Matched countries | Mean change | Median change |",
                "| --- | --- | ---: | ---: | ---: |",
            ]
        )
        for row in result["temporal_comparisons"]:
            lines.append(
                f"| {row['variable']} | {row['start_period']} → {row['end_period']} | "
                f"{row['matched_entities']} | {row['mean_change']:+.2f} | "
                f"{row['median_change']:+.2f} |"
            )
    else:
        lines.append(
            "No same-country comparison met the configured minimum matched-entity threshold."
        )
    lines.extend(["", "## Automated pattern scan: leads, not verdicts", ""])
    if result["research_leads"]:
        lines.append(
            "These are candidate follow-up questions selected by the versioned analysis plan. "
            "The false-discovery correction covers all eligible pair/method/year tests together. "
            "The computer can point to a pattern; it cannot establish a mechanism or announce "
            "new knowledge without independent evidence and human review."
        )
        for lead in result["research_leads"]:
            lines.append(
                f"- **{lead['variables']}** ({lead['method']}, {lead['stratum']}, "
                f"n={lead['n']}, r={lead['estimate']:.2f}, "
                f"BH-adjusted p={lead['p_adjusted']:.3g}): {lead['suggestion']}"
            )
    else:
        lines.append(
            "No association passed both the configured effect-size threshold and the "
            "Benjamini-Hochberg threshold. This is not evidence that no relationship exists."
        )
    lines.extend(["", "## Causal effects", ""])
    if not result["causal_estimates"]:
        lines.append(
            "No causal effect is estimated. This lab screens for descriptive patterns only; "
            "regression adjustment and correlation do not establish causal effects."
        )
    else:
        lines.extend(
            [
                "These are adjusted estimates from a linear model with HC3 robust standard errors "
                "and percentile bootstrap intervals. Statistical adjustment alone does not "
                "identify a causal effect.",
                "",
                f"| Hypothesis | Treatment → outcome | n | Estimate | "
                f"HC3 {config['confidence']:.0%} interval | "
                "Bootstrap interval | BH-adjusted p |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in result["causal_estimates"]:
            lines.append(
                f"| {row['id']} | {row['treatment']} → {row['outcome']} | {row['n']} | "
                f"{row['estimate']:.3f} | [{row['ci_low_hc3']:.3f}, {row['ci_high_hc3']:.3f}] | "
                f"[{row['ci_low_bootstrap']:.3f}, {row['ci_high_bootstrap']:.3f}] | "
                f"{row['p_adjusted']:.3g} |"
            )
        lines.extend(["", "### Identification assumptions and diagnostics", ""])
        for assumption in result["causal_assumptions"]:
            lines.append(f"- {assumption}")
        for row in result["causal_estimates"]:
            lines.extend(
                [
                    "",
                    f"**{row['id']}** — adjustment set: "
                    f"{', '.join(row['covariates']) if row['covariates'] else 'none declared'}. "
                    f"Marginal covariate support diagnostics: "
                    f"`{json.dumps(row['overlap'], sort_keys=True)}`",
                ]
            )
    lines.extend(
        [
            "",
            "## Limitations and interpretation",
            "",
            "- Associations are descriptive; no direction, mechanism, or causal effect is implied.",
            "- These are country-level ecological estimates. Relationships between national "
            "statistics do not establish relationships among individual firms or people.",
            "- Pairwise deletion can make sample sizes differ across results; missing-data "
            "mechanisms have not been modeled.",
            "- Within each year, confidence intervals and p-values assume independent country "
            "observations. Shared shocks, regional dependence, survey design, and cross-country "
            "measurement differences are not modeled.",
            "- Same-country changes are descriptive only; changes in coverage, survey methods, "
            "definitions, and unmeasured conditions may explain apparent trends.",
            "- Replication, source-specific measurement review, robustness analyses, and "
            "independent peer review are required before drawing policy or scientific conclusions.",
            "",
            "## Reproducibility",
            "",
            f"Software version: `{result['provenance']['software_version']}`. "
            f"Runtime: Python {result['provenance']['python_version']}, "
            f"NumPy {result['provenance']['dependencies']['numpy']}, "
            f"pandas {result['provenance']['dependencies']['pandas']}, "
            f"SciPy {result['provenance']['dependencies']['scipy']}. "
            f"Random seed: `{config['random_seed']}`. Bootstrap replicates: "
            f"{config['bootstrap_replicates']}.",
            "See [`methods.md`](../methods.md), [`research-agenda.md`](../research-agenda.md), "
            "and the version-controlled plan for analysis details.",
            "",
        ]
    )
    if result["causal_estimates"]:
        lines.extend(
            [
                "- The adjusted estimates use a linear model and are not proof of identification. "
                "Unmeasured confounding, measurement error, selection, misspecification, and poor "
                "overlap can invalidate causal interpretation.",
                "- The reported marginal ranges are diagnostics, not a joint positivity test. "
                "A domain expert must evaluate the causal graph and design.",
            ]
        )
    return "\n".join(lines)


def run_pipeline(catalog_path: Path, plan_path: Path, project_root: Path, output_dir: Path) -> dict:
    catalog = load_catalog(catalog_path)
    plan = load_plan(plan_path)
    settings = _validate_analysis_config(plan)
    source_ids = plan["sources"]
    if any(not isinstance(source_id, str) for source_id in source_ids):
        raise AnalysisError("Research plan source ids must be strings.")
    frame, provenance = load_joined_sources(catalog, source_ids, plan["join_keys"], project_root)
    if frame.duplicated(plan["join_keys"]).any():
        raise AnalysisError("Joined data contain duplicate observation keys.")
    selected = plan["correlations"].get("variables")
    if not isinstance(selected, list) or any(not isinstance(item, str) for item in selected):
        raise AnalysisError("'correlations.variables' must be a list of column names.")
    group_by = plan["correlations"].get("group_by")
    if group_by is not None and (not isinstance(group_by, str) or not group_by):
        raise AnalysisError("'correlations.group_by' must be a non-empty column name.")
    correlations = correlation_analysis(
        frame,
        selected,
        settings["minimum_n"],
        settings["confidence"],
        settings["random_seed"],
        group_by,
    )
    hypotheses = plan["hypotheses"]
    if not isinstance(hypotheses, list):
        raise AnalysisError("'hypotheses' must be a list.")
    causal_estimates = causal_analysis(
        frame,
        hypotheses,
        settings["minimum_n"],
        settings["random_seed"],
        settings["bootstrap_replicates"],
        settings["confidence"],
    )
    viewer = _viewer_config(plan, frame, provenance)
    discovery_config = plan.get("analysis", {}).get("discovery", {})
    if not isinstance(discovery_config, dict):
        raise AnalysisError("'analysis.discovery' must be a mapping.")
    annual_summaries, temporal_comparisons = _time_series_summaries(
        frame,
        selected,
        discovery_config.get("time_column", group_by or "year"),
        discovery_config.get("entity_column", "country_code"),
        discovery_config.get("minimum_matched_entities", settings["minimum_n"]),
    )
    leads = []
    for row in correlations:
        if (
            abs(row["estimate"]) >= settings["minimum_interesting_correlation"]
            and row["p_adjusted"] < settings["fdr_alpha"]
        ):
            direction = "positive" if row["estimate"] > 0 else "negative"
            leads.append(
                {
                    "variables": f"{row['x']} and {row['y']}",
                    "method": row["method"],
                    "stratum": (
                        f"{row.get('group_by')}={row.get('group')}"
                        if row.get("group_by")
                        else "all observations"
                    ),
                    "n": row["n"],
                    "estimate": row["estimate"],
                    "p_adjusted": row["p_adjusted"],
                    "suggestion": (
                        f"Check whether this {direction} within-year association survives "
                        "independent data, source-definition review, and defensible sensitivity "
                        "analyses. It is not causal evidence."
                    ),
                }
            )
    data_hash = hashlib.sha256(
        pd.util.hash_pandas_object(frame, index=False).to_numpy().tobytes()
        + "\0".join(map(str, frame.columns)).encode()
    ).hexdigest()
    plan_hash = hashlib.sha256(plan_path.read_bytes()).hexdigest()
    source_snapshot = _load_source_snapshot(project_root)
    quality = {
        "row_count": int(len(frame)),
        "column_count": int(len(frame.columns)),
        "join_keys": plan["join_keys"],
        "rows_by_source": {source["id"]: source["row_count"] for source in provenance},
        "unmatched_rows_by_source": {
            source["id"]: source["row_count"] - len(frame) for source in provenance
        },
        "missing_values": {key: int(value) for key, value in frame.isna().sum().items()},
        "missing_value_count": int(frame.isna().sum().sum()),
    }
    result = {
        "project": plan["project"],
        "generated_at": datetime.now(UTC).isoformat(),
        "settings": settings,
        "sources": provenance,
        "data_quality": quality,
        "correlations": correlations,
        "causal_estimates": causal_estimates,
        "annual_summaries": annual_summaries,
        "temporal_comparisons": temporal_comparisons,
        "viewer": viewer,
        "causal_assumptions": plan.get("causal_assumptions", []),
        "research_leads": leads,
        "source_snapshot": source_snapshot,
        "provenance": {
            "plan_sha256": plan_hash,
            "joined_data_sha256": data_hash,
            "software_version": __version__,
            "python_version": platform.python_version(),
            "dependencies": {
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "scipy": scipy.__version__,
            },
        },
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    viewer_path = output_dir / "latest-data.csv"
    if viewer["available"]:
        frame[viewer["columns"]].to_csv(viewer_path, index=False)
    else:
        viewer_path.unlink(missing_ok=True)
    (output_dir / "latest.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    (output_dir / "latest.md").write_text(_markdown_report(result), encoding="utf-8")
    return result
