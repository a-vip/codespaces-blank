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


def _markdown_report(result: dict[str, Any]) -> str:
    config = result["settings"]
    lines = [
        f"# {result['project']['name']}",
        "",
        f"> **Evidence status:** "
        f"{result['project'].get('status', 'Exploratory; not peer reviewed')}.",
        "> This automated report is a research aid, not a causal verdict or "
        "publication-ready claim.",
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
        "| Source | Rows in | Unmatched | Citation | License |",
        "| --- | ---: | ---: | --- | --- |",
    ]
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
                "Intervals for Pearson coefficients use Fisher's z transform; Spearman intervals "
                "use percentile bootstrap resampling. Adjusted p-values use Benjamini-Hochberg "
                "across the complete association-test family.",
                "",
                f"| Variables | Method | n | Estimate | {config['confidence']:.0%} CI | "
                "Raw p | BH-adjusted p |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in sorted(result["correlations"], key=lambda item: item["p_adjusted"]):
            lines.append(
                f"| {row['x']} / {row['y']} | {row['method']} | {row['n']} | "
                f"{row['estimate']:.3f} | [{row['ci_low']:.3f}, {row['ci_high']:.3f}] | "
                f"{row['p_value']:.3g} | {row['p_adjusted']:.3g} |"
            )
    lines.extend(["", "## Research leads", ""])
    if result["research_leads"]:
        lines.append(
            "The following are candidate questions selected by predeclared statistical thresholds; "
            "they are not explanations or evidence of causation."
        )
        for lead in result["research_leads"]:
            lines.append(
                f"- **{lead['variables']}** ({lead['method']}, r={lead['estimate']:.2f}): "
                f"{lead['suggestion']}"
            )
    else:
        lines.append(
            "No association passed both the configured effect-size threshold and the "
            "Benjamini-Hochberg threshold. This is not evidence that no relationship exists."
        )
    lines.extend(["", "## Predeclared observational estimates", ""])
    if not result["causal_estimates"]:
        lines.append("No causal hypotheses were configured for this run.")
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
            "- The causal analysis is a linear adjustment estimate, not proof of identification. "
            "Unmeasured confounding, measurement error, selection, misspecification, and poor "
            "overlap can invalidate causal interpretation.",
            "- The reported marginal ranges are diagnostics, not a joint positivity test. "
            "A domain expert must evaluate the causal graph and design.",
            "- Pairwise deletion can make sample sizes differ across results; missing-data "
            "mechanisms have not been modeled.",
            "- Confidence intervals and p-values assume independent observations; repeated, "
            "clustered, panel, and survey designs need design-aware inference.",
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
    correlations = correlation_analysis(
        frame,
        selected,
        settings["minimum_n"],
        settings["confidence"],
        settings["random_seed"],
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
                    "estimate": row["estimate"],
                    "suggestion": (
                        f"Investigate whether the {direction} association replicates across "
                        "independent datasets, populations, and defensible measurement choices."
                    ),
                }
            )
    data_hash = hashlib.sha256(
        pd.util.hash_pandas_object(frame, index=False).to_numpy().tobytes()
        + "\0".join(map(str, frame.columns)).encode()
    ).hexdigest()
    plan_hash = hashlib.sha256(plan_path.read_bytes()).hexdigest()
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
        "viewer": viewer,
        "causal_assumptions": plan.get("causal_assumptions", []),
        "research_leads": leads,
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
