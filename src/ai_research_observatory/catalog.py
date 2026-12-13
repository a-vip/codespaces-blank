"""Source catalog loading with provenance and license requirements."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ai_research_observatory.config import load_yaml
from ai_research_observatory.errors import CatalogError


def load_catalog(path: Path) -> dict[str, dict[str, Any]]:
    content = load_yaml(path)
    sources = content.get("sources")
    if not isinstance(sources, list) or not sources:
        raise CatalogError(f"{path} must define a non-empty 'sources' list.")
    catalog: dict[str, dict[str, Any]] = {}
    for source in sources:
        if not isinstance(source, dict):
            raise CatalogError("Every source catalog entry must be a mapping.")
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.strip():
            raise CatalogError("Each source must have a non-empty string 'id'.")
        if source_id in catalog:
            raise CatalogError(f"Duplicate source id: {source_id}.")
        for field in ("format", "license", "citation"):
            if not isinstance(source.get(field), str) or not source[field].strip():
                raise CatalogError(f"Source '{source_id}' needs a non-empty '{field}'.")
        if source["format"] != "csv":
            raise CatalogError(
                f"Source '{source_id}' uses unsupported format '{source['format']}'; "
                "supported formats: csv."
            )
        path = source.get("path")
        url = source.get("url")
        if bool(path) == bool(url):
            raise CatalogError(f"Source '{source_id}' must define exactly one of 'path' or 'url'.")
        if path is not None and (not isinstance(path, str) or not path.strip()):
            raise CatalogError(f"Source '{source_id}' path must be a non-empty string.")
        if url is not None and (not isinstance(url, str) or not url.strip()):
            raise CatalogError(f"Source '{source_id}' URL must be a non-empty string.")
        if not isinstance(source.get("public_data", False), bool):
            raise CatalogError(f"Source '{source_id}' 'public_data' must be true or false.")
        catalog[source_id] = source
    return catalog
