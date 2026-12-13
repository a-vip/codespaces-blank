"""Reproducible, bounded ingestion and conservative dataset joining."""

from __future__ import annotations

import io
import ipaddress
import socket
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

import pandas as pd

from ai_research_observatory.errors import CatalogError

MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
DOWNLOAD_TIMEOUT_SECONDS = 30


def _validate_public_https_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise CatalogError("Remote CSV sources must use an https:// URL.")
    try:
        port = parsed.port or 443
        addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
    except (OSError, ValueError) as exc:
        raise CatalogError(f"Cannot resolve source host '{parsed.hostname}': {exc}") from exc
    if not addresses:
        raise CatalogError(f"Source host '{parsed.hostname}' did not resolve to an address.")
    for address in addresses:
        if not ipaddress.ip_address(address[4][0]).is_global:
            raise CatalogError(f"Refusing non-public source host '{parsed.hostname}'.")


class _PublicHttpsRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_public_https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _read_remote_csv(url: str) -> pd.DataFrame:
    _validate_public_https_url(url)
    request = Request(url, headers={"User-Agent": "AI-Research-Observatory/0.1"})
    try:
        response = build_opener(_PublicHttpsRedirects()).open(
            request, timeout=DOWNLOAD_TIMEOUT_SECONDS
        )
        with response:
            body = response.read(MAX_DOWNLOAD_BYTES + 1)
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise CatalogError(f"Could not download source {url}: {exc}") from exc
    if len(body) > MAX_DOWNLOAD_BYTES:
        raise CatalogError(
            f"Source {url} exceeds the {MAX_DOWNLOAD_BYTES // (1024 * 1024)} MiB download limit."
        )
    try:
        return pd.read_csv(io.BytesIO(body))
    except (UnicodeDecodeError, pd.errors.ParserError, ValueError) as exc:
        raise CatalogError(f"Source {url} is not a readable CSV: {exc}") from exc


def load_source(source: dict, project_root: Path) -> pd.DataFrame:
    if "url" in source:
        return _read_remote_csv(source["url"])
    source_path = (project_root / source["path"]).resolve()
    root = project_root.resolve()
    if not source_path.is_relative_to(root):
        raise CatalogError(f"Source path escapes the project directory: {source['path']}.")
    try:
        return pd.read_csv(source_path)
    except (OSError, pd.errors.ParserError, ValueError) as exc:
        raise CatalogError(f"Could not read CSV source {source_path}: {exc}") from exc


def load_joined_sources(
    catalog: dict[str, dict], source_ids: list[str], join_keys: list[str], project_root: Path
) -> tuple[pd.DataFrame, list[dict]]:
    if len(source_ids) != len(set(source_ids)):
        raise CatalogError("Research plan contains a source id more than once.")
    frames: list[pd.DataFrame] = []
    provenance: list[dict] = []
    for source_id in source_ids:
        if source_id not in catalog:
            raise CatalogError(f"Research plan references unknown source '{source_id}'.")
        source = catalog[source_id]
        frame = load_source(source, project_root)
        absent = [key for key in join_keys if key not in frame.columns]
        if absent:
            raise CatalogError(f"Source '{source_id}' is missing join keys: {', '.join(absent)}.")
        if frame[join_keys].isna().any().any():
            raise CatalogError(f"Source '{source_id}' has missing values in join keys.")
        duplicates = frame.duplicated(join_keys, keep=False)
        if duplicates.any():
            sample = frame.loc[duplicates, join_keys].head(3).to_dict(orient="records")
            raise CatalogError(
                f"Source '{source_id}' has duplicate join keys (examples: {sample}); "
                "aggregate or disambiguate them before joining."
            )
        selected = frame.copy()
        existing_non_keys = {
            column for existing in frames for column in existing.columns if column not in join_keys
        }
        renamed = {
            column: f"{source_id}__{column}"
            for column in selected.columns
            if column not in join_keys and column in existing_non_keys
        }
        selected = selected.rename(columns=renamed)
        if frames:
            overlap = (set(selected.columns) - set(join_keys)).intersection(existing_non_keys)
            if overlap:
                raise CatalogError(
                    f"Column collision after source-prefixing: {', '.join(sorted(overlap))}."
                )
        frames.append(selected)
        provenance.append(
            {
                "id": source_id,
                "citation": source["citation"],
                "license": source["license"],
                "public_data": source.get("public_data", False),
                "row_count": int(len(frame)),
                "url": source.get("url"),
                "path": source.get("path"),
            }
        )
    try:
        joined = frames[0]
        for frame in frames[1:]:
            joined = joined.merge(frame, on=join_keys, how="inner", validate="one_to_one")
    except (pd.errors.MergeError, ValueError) as exc:
        raise CatalogError(f"Sources could not be joined one-to-one: {exc}") from exc
    if joined.empty:
        raise CatalogError("Joining the selected sources produced no matching observations.")
    return joined, provenance
