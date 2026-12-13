"""Load and validate the small, version-controlled YAML project contracts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ai_research_observatory.errors import AnalysisError, CatalogError


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except OSError as exc:
        raise CatalogError(f"Cannot read configuration {path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise CatalogError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise CatalogError(f"Configuration {path} must contain a YAML mapping.")
    return data


def load_plan(path: Path) -> dict[str, Any]:
    plan = load_yaml(path)
    required = ("project", "sources", "join_keys", "correlations", "hypotheses", "analysis")
    missing = [key for key in required if key not in plan]
    if missing:
        raise AnalysisError(f"Research plan is missing required fields: {', '.join(missing)}.")
    if not isinstance(plan["project"], dict) or not isinstance(plan["project"].get("name"), str):
        raise AnalysisError("Research plan 'project' must define a string 'name'.")
    if not plan["project"]["name"].strip():
        raise AnalysisError("Research plan 'project.name' cannot be empty.")
    if not isinstance(plan["sources"], list) or not plan["sources"]:
        raise AnalysisError("Research plan 'sources' must be a non-empty list.")
    if any(not isinstance(source, str) or not source.strip() for source in plan["sources"]):
        raise AnalysisError("Research plan source IDs must be non-empty strings.")
    if len(plan["sources"]) != len(set(plan["sources"])):
        raise AnalysisError("Research plan source IDs must be unique.")
    if not isinstance(plan["join_keys"], list) or not plan["join_keys"]:
        raise AnalysisError("Research plan 'join_keys' must be a non-empty list.")
    if any(not isinstance(key, str) or not key.strip() for key in plan["join_keys"]):
        raise AnalysisError("Research plan join keys must be non-empty strings.")
    if len(plan["join_keys"]) != len(set(plan["join_keys"])):
        raise AnalysisError("Research plan join keys must be unique.")
    if not isinstance(plan["correlations"], dict) or not isinstance(plan["hypotheses"], list):
        raise AnalysisError("'correlations' must be a mapping and 'hypotheses' a list.")
    if plan["hypotheses"]:
        assumptions = plan.get("causal_assumptions")
        if not isinstance(assumptions, list) or not assumptions:
            raise AnalysisError(
                "Declare causal assumptions as a non-empty list before estimating effects."
            )
        if any(not isinstance(item, str) or not item.strip() for item in assumptions):
            raise AnalysisError("Every causal assumption must be a non-empty string.")
    return plan
