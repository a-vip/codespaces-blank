"""Refresh official Eurostat and World Bank indicator snapshots for the research laboratory."""

from __future__ import annotations

import argparse
import csv
import hashlib
import ipaddress
import json
import logging
import math
import os
import socket
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

LOGGER = logging.getLogger("ai_research_observatory.refresh")
USER_AGENT = "AI-Research-Observatory/0.2 (open reproducible research)"
API_TIMEOUT_SECONDS = 45
MAX_RESPONSE_BYTES = 50 * 1024 * 1024
MAX_ATTEMPTS = 4
EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
WORLD_BANK_BASE = "https://api.worldbank.org/v2"
EUROSTAT_TO_WORLD_BANK_ISO2 = {"EL": "GR", "UK": "GB"}
DATASET_SPECS = {
    "eurostat_ai_adoption.csv": {
        "id": "eurostat-ai-enterprise-use",
        "column": "ai_enterprises_pct",
        "kind": "eurostat",
        "dataset": "isoc_eb_ai",
        "indicator": "E_AI_TANY",
        "unit": "PC_ENT",
    },
    "eurostat_digital_intensity.csv": {
        "id": "eurostat-basic-digital-intensity",
        "column": "basic_digital_intensity_pct",
        "kind": "eurostat",
        "dataset": "isoc_e_dii",
        "indicator": "E_DI3_GELO",
        "unit": "PC_ENT",
    },
    "world_bank_gdp.csv": {
        "id": "world-bank-gdp-per-capita",
        "column": "gdp_per_capita_usd",
        "kind": "world_bank",
        "indicator": "NY.GDP.PCAP.PP.KD",
        "title": "GDP per capita, PPP (constant 2021 international $)",
    },
    "world_bank_rd.csv": {
        "id": "world-bank-research-development",
        "column": "rd_expenditure_pct_gdp",
        "kind": "world_bank",
        "indicator": "GB.XPD.RSDV.GD.ZS",
        "title": "Research and development expenditure (% of GDP)",
    },
    "world_bank_internet.csv": {
        "id": "world-bank-internet-use",
        "column": "internet_users_pct",
        "kind": "world_bank",
        "indicator": "IT.NET.USER.ZS",
        "title": "Individuals using the Internet (% of population)",
    },
}


class RefreshError(Exception):
    """A public source failed its transport, schema, or plausibility checks."""


def _validate_https_host(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise RefreshError("Official data API endpoints must use public HTTPS URLs.")
    try:
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM)
    except (OSError, ValueError) as exc:
        raise RefreshError(f"Could not resolve official API host {parsed.hostname}: {exc}") from exc
    if not addresses:
        raise RefreshError(f"Official API host {parsed.hostname} did not resolve.")
    if any(not ipaddress.ip_address(address[4][0]).is_global for address in addresses):
        raise RefreshError(f"Refusing non-public official API host {parsed.hostname}.")


def _fetch_json(url: str) -> Any:
    _validate_https_host(url)
    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        request = Request(
            url,
            headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        )
        try:
            with urlopen(request, timeout=API_TIMEOUT_SECONDS) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise RefreshError(f"Official API response exceeds {MAX_RESPONSE_BYTES} bytes.")
            try:
                return json.loads(body)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise RefreshError(f"Official API returned invalid JSON: {exc}") from exc
        except HTTPError as exc:
            if exc.code not in {408, 425, 429, 500, 502, 503, 504}:
                raise RefreshError(f"Official API rejected request ({exc.code}): {url}") from exc
            last_error = exc
            retry_after = exc.headers.get("Retry-After")
            delay = (
                min(float(retry_after), 30.0)
                if retry_after and retry_after.isdigit()
                else 2**attempt
            )
        except (URLError, TimeoutError, OSError) as exc:
            last_error = exc
            delay = 2**attempt
        if attempt + 1 < MAX_ATTEMPTS:
            LOGGER.warning(
                "Official API request failed (%s/%s); retrying in %s seconds.",
                attempt + 1,
                MAX_ATTEMPTS,
                delay,
            )
            time.sleep(delay)
    raise RefreshError(f"Official API request failed after {MAX_ATTEMPTS} attempts: {last_error}")


def _eurostat_url(dataset: str, params: dict[str, str]) -> str:
    return f"{EUROSTAT_BASE}/{dataset}?{urlencode(params)}"


def _eurostat_dataset(dataset: str, indicator: str) -> dict[str, Any]:
    params = {
        "freq": "A",
        "size_emp": "GE10",
        "nace_r2": "C10-S951_X_K",
        "indic_is": indicator,
        "lang": "en",
    }
    url = _eurostat_url(dataset, params)
    content = _fetch_json(url)
    if (
        not isinstance(content, dict)
        or content.get("class") != "dataset"
        or not isinstance(content.get("id"), list)
        or not isinstance(content.get("size"), list)
        or not isinstance(content.get("dimension"), dict)
        or not isinstance(content.get("value"), dict)
    ):
        raise RefreshError(f"Unexpected Eurostat JSON-stat response schema for {dataset}.")
    if len(content["id"]) != len(content["size"]):
        raise RefreshError(f"Eurostat dimension count mismatch for {dataset}.")
    if not content["value"]:
        raise RefreshError(f"Eurostat returned no data for {dataset} indicator {indicator}.")
    return {"content": content, "url": url}


def _dimension_codes(content: dict[str, Any], dimension: str) -> dict[int, str]:
    try:
        index = content["dimension"][dimension]["category"]["index"]
    except (KeyError, TypeError) as exc:
        raise RefreshError(f"Eurostat response is missing dimension {dimension}.") from exc
    if not isinstance(index, dict):
        raise RefreshError(f"Eurostat dimension {dimension} has an unsupported index.")
    return {int(position): code for code, position in index.items()}


def _decode_eurostat(
    content: dict[str, Any],
    required: dict[str, str],
    valid_geos: set[str] | None = None,
) -> dict[tuple[str, int], float]:
    ids = content["id"]
    sizes = content["size"]
    dimension_indices = {name: _dimension_codes(content, name) for name in ids}
    for name, value in required.items():
        if name not in dimension_indices or value not in dimension_indices[name].values():
            raise RefreshError(f"Eurostat dimension {name} has no requested category {value}.")
    output: dict[tuple[str, int], float] = {}
    for flat_index, raw_value in content["value"].items():
        try:
            numeric_value = float(raw_value)
        except (TypeError, ValueError) as exc:
            raise RefreshError(f"Eurostat returned a non-numeric observation: {raw_value}") from exc
        if not math.isfinite(numeric_value):
            continue
        if numeric_value < 0 or numeric_value > 100:
            raise RefreshError(f"Eurostat percentage is outside 0–100: {numeric_value}.")
        remainder = int(flat_index)
        coordinates = []
        for size in reversed(sizes):
            if size < 1:
                raise RefreshError("Eurostat returned an empty dimension.")
            coordinates.append(remainder % size)
            remainder //= size
        coordinates.reverse()
        if remainder:
            raise RefreshError("Eurostat observation index is outside the declared dimensions.")
        values = {
            dimension: dimension_indices[dimension][position]
            for dimension, position in zip(ids, coordinates, strict=True)
        }
        if any(values[dimension] != category for dimension, category in required.items()):
            continue
        geo = values["geo"]
        if valid_geos is not None and geo not in valid_geos:
            continue
        try:
            year = int(values["time"])
        except (ValueError, KeyError) as exc:
            raise RefreshError("Eurostat returned an invalid annual time dimension.") from exc
        key = (geo, year)
        if key in output:
            raise RefreshError(f"Eurostat returned duplicate country-year observations: {key}.")
        output[key] = numeric_value
    if not output:
        raise RefreshError("No compatible country-year observations found in Eurostat data.")
    return output


def _world_bank_countries() -> tuple[dict[str, str], dict[str, Any]]:
    url = f"{WORLD_BANK_BASE}/country/all?{urlencode({'format': 'json', 'per_page': 1000})}"
    content = _fetch_json(url)
    if (
        not isinstance(content, list)
        or len(content) != 2
        or not isinstance(content[1], list)
        or not content[1]
    ):
        raise RefreshError("Unexpected World Bank country response schema.")
    mapping = {}
    for country in content[1]:
        if not isinstance(country, dict):
            continue
        alpha2 = country.get("iso2Code")
        alpha3 = country.get("id")
        if isinstance(alpha2, str) and len(alpha2) == 2 and isinstance(alpha3, str):
            mapping[alpha2] = alpha3
    if not mapping:
        raise RefreshError("The World Bank country response contains no usable ISO codes.")
    return mapping, {"url": url, "total": content[0].get("total")}


def _world_bank_indicator(indicator: str, start_year: int, end_year: int) -> dict[str, Any]:
    query = {
        "format": "json",
        "date": f"{start_year}:{end_year}",
        "per_page": 20000,
    }
    url = f"{WORLD_BANK_BASE}/country/all/indicator/{indicator}?{urlencode(query)}"
    content = _fetch_json(url)
    if (
        not isinstance(content, list)
        or len(content) != 2
        or not isinstance(content[0], dict)
        or not isinstance(content[1], list)
    ):
        raise RefreshError(f"Unexpected World Bank response schema for {indicator}.")
    meta = content[0]
    if int(meta.get("total", 0)) != len(content[1]):
        raise RefreshError(f"World Bank response was truncated for indicator {indicator}.")
    values = {}
    for row in content[1]:
        if not isinstance(row, dict):
            continue
        iso3 = row.get("countryiso3code")
        raw_year = row.get("date")
        value = row.get("value")
        if not isinstance(iso3, str) or value is None:
            continue
        try:
            year = int(raw_year)
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise RefreshError(f"Invalid World Bank observation for {indicator}: {row}") from exc
        if not start_year <= year <= end_year or not math.isfinite(number):
            raise RefreshError(f"Out-of-range World Bank observation for {indicator}: {row}")
        values[(iso3, year)] = number
    return {"values": values, "url": url, "last_updated": meta.get("lastupdated")}


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def refresh(output_dir: Path) -> dict[str, Any]:
    wb_iso2_to_iso3, wb_country_metadata = _world_bank_countries()
    ai_response = _eurostat_dataset("isoc_eb_ai", "E_AI_TANY")
    dii_response = _eurostat_dataset("isoc_e_dii", "E_DI3_GELO")
    ai_content = ai_response["content"]
    dii_content = dii_response["content"]

    geo_labels = ai_content["dimension"]["geo"]["category"]["label"]
    raw_geos = list(ai_content["dimension"]["geo"]["category"]["index"])
    geo_to_iso2 = {geo: EUROSTAT_TO_WORLD_BANK_ISO2.get(geo, geo) for geo in raw_geos}
    supported_geos = {
        geo for geo, iso2 in geo_to_iso2.items() if iso2 in wb_iso2_to_iso3 and len(geo) == 2
    }
    if len(supported_geos) < 20:
        raise RefreshError(
            f"Only {len(supported_geos)} Eurostat geographies match World Bank country codes."
        )
    geo_to_iso3 = {geo: wb_iso2_to_iso3[geo_to_iso2[geo]] for geo in supported_geos}

    ai_values = _decode_eurostat(
        ai_content,
        {
            "freq": "A",
            "size_emp": "GE10",
            "nace_r2": "C10-S951_X_K",
            "indic_is": "E_AI_TANY",
            "unit": "PC_ENT",
        },
        supported_geos,
    )
    dii_values = _decode_eurostat(
        dii_content,
        {
            "freq": "A",
            "size_emp": "GE10",
            "nace_r2": "C10-S951_X_K",
            "indic_is": "E_DI3_GELO",
            "unit": "PC_ENT",
        },
        supported_geos,
    )
    years = sorted({year for _, year in ai_values})
    countries = sorted({geo for geo, _ in ai_values})
    if len(years) < 3 or len(countries) < 20:
        raise RefreshError(
            f"Insufficient Eurostat coverage: {len(years)} years, {len(countries)} countries."
        )
    keys = [(geo, year) for geo in countries for year in years]
    if len(ai_values) < 40 or len(dii_values) < 40:
        raise RefreshError("Eurostat indicator coverage is unexpectedly small.")

    start_year, end_year = min(years), max(years)
    world_bank = {}
    for filename, spec in DATASET_SPECS.items():
        if spec["kind"] == "world_bank":
            world_bank[filename] = _world_bank_indicator(
                spec["indicator"], start_year, end_year
            )
    if any(not source["values"] for source in world_bank.values()):
        raise RefreshError("A requested World Bank indicator returned no observations.")

    output_dir.mkdir(parents=True, exist_ok=True)
    metadata: dict[str, Any] = {
        "project": "AI Research Observatory",
        "refresh_state": "fresh",
        "retrieved_at_utc": datetime.now(UTC).isoformat(),
        "coverage": {
            "country_count": len(countries),
            "years": years,
            "expected_country_years": len(keys),
        },
        "country_code_crosswalk": {
            "description": (
                "Eurostat two-letter geo codes map to World Bank ISO-3 codes through the "
                "World Bank country API; EL maps to GR."
            ),
            "world_bank_countries_api": wb_country_metadata,
            "countries": {
                geo: {
                    "name": geo_labels.get(geo, geo),
                    "world_bank_iso3": geo_to_iso3[geo],
                }
                for geo in countries
            },
        },
        "sources": {},
        "files": {},
    }
    stamp = datetime.now(UTC).isoformat()
    ai_rows = [
        {
            "country_code": geo,
            "country_name": geo_labels.get(geo, geo),
            "year": year,
            "ai_enterprises_pct": ai_values.get((geo, year)),
        }
        for geo, year in keys
    ]
    dii_rows = [
        {
            "country_code": geo,
            "year": year,
            "basic_digital_intensity_pct": dii_values.get((geo, year)),
        }
        for geo, year in keys
    ]
    output_rows = {
        "eurostat_ai_adoption.csv": (
            ["country_code", "country_name", "year", "ai_enterprises_pct"],
            ai_rows,
        ),
        "eurostat_digital_intensity.csv": (
            ["country_code", "year", "basic_digital_intensity_pct"],
            dii_rows,
        ),
    }
    for filename, spec in DATASET_SPECS.items():
        if spec["kind"] != "world_bank":
            continue
        response = world_bank[filename]
        wb_values = response["values"]
        output_rows[filename] = (
            ["country_code", "year", spec["column"]],
            [
                {
                    "country_code": geo,
                    "year": year,
                    spec["column"]: wb_values.get((geo_to_iso3[geo], year)),
                }
                for geo, year in keys
            ],
        )

    staging = Path(tempfile.mkdtemp(prefix=".refresh-", dir=output_dir))
    try:
        for filename, (fieldnames, rows) in output_rows.items():
            path = staging / filename
            _write_csv(path, fieldnames, rows)
            spec = DATASET_SPECS[filename]
            if len(rows) != len(keys):
                raise RefreshError(f"Refusing inconsistent row count in {filename}.")
            non_missing = sum(row[fieldnames[-1]] is not None for row in rows)
            if non_missing < 30:
                raise RefreshError(
                    f"Refusing sparse or empty dataset {filename}: {non_missing} values."
                )
            metadata["files"][filename] = {
                "row_count": len(rows),
                "non_missing_count": non_missing,
                "sha256": _sha256(path),
            }
            if spec["kind"] == "eurostat":
                response = ai_response if spec["dataset"] == "isoc_eb_ai" else dii_response
                metadata["sources"][spec["id"]] = {
                    "agency": "Eurostat",
                    "dataset_code": spec["dataset"],
                    "dataset_label": response["content"].get("label"),
                    "indicator_code": spec["indicator"],
                    "unit": spec["unit"],
                    "last_updated": response["content"].get("updated"),
                    "api_url": response["url"],
                    "citation": (
                        f"Eurostat, {response['content'].get('label')} "
                        f"({spec['dataset']}, {spec['indicator']}), accessed {stamp}."
                    ),
                    "license": (
                        "Commission Decision 2011/833/EU on reuse of Commission documents; "
                        "Eurostat dissemination guidance."
                    ),
                }
            else:
                response = world_bank[filename]
                metadata["sources"][spec["id"]] = {
                    "agency": "World Bank",
                    "indicator_code": spec["indicator"],
                    "indicator_name": spec["title"],
                    "last_updated": response["last_updated"],
                    "api_url": response["url"],
                    "citation": (
                        f"World Bank, World Development Indicators, {spec['indicator']} "
                        f"({spec['title']}), accessed {stamp}."
                    ),
                    "license": (
                        "CC BY 4.0, subject to World Bank dataset metadata and third-party "
                        "data notices."
                    ),
                }

        metadata_path = staging / "source_snapshot.json"
        metadata_path.write_text(
            json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        for filename in output_rows:
            os.replace(staging / filename, output_dir / filename)
        os.replace(metadata_path, output_dir / "source_snapshot.json")
    except OSError as exc:
        raise RefreshError(f"Could not persist the verified source snapshot: {exc}") from exc
    finally:
        for path in staging.iterdir():
            path.unlink(missing_ok=True)
        staging.rmdir()
    return metadata


def _existing_snapshot_is_valid(output_dir: Path) -> bool:
    metadata_path = output_dir / "source_snapshot.json"
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(metadata, dict) or not isinstance(metadata.get("files"), dict):
        return False
    for filename in DATASET_SPECS:
        path = output_dir / filename
        expected = metadata["files"].get(filename, {}).get("sha256")
        if not path.is_file() or not isinstance(expected, str) or _sha256(path) != expected:
            return False
    return True


def refresh_with_fallback(output_dir: Path) -> tuple[dict[str, Any], bool]:
    try:
        return refresh(output_dir), True
    except RefreshError as exc:
        if not _existing_snapshot_is_valid(output_dir):
            raise RefreshError(
                "Official data refresh failed and no verified real-data snapshot is available: "
                f"{exc}"
            ) from exc
        metadata_path = output_dir / "source_snapshot.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["refresh_state"] = "stale_verified_snapshot"
        metadata["last_refresh_attempt_utc"] = datetime.now(UTC).isoformat()
        metadata["last_refresh_error"] = str(exc)
        metadata_path.write_text(
            json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        LOGGER.warning(
            "Using verified real-data snapshot from %s; API refresh failed: %s",
            metadata.get("retrieved_at_utc", "unknown date"),
            exc,
        )
        return metadata, False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--allow-stale-on-error",
        action="store_true",
        help="use a hash-verified previously fetched official snapshot if APIs are unavailable",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.allow_stale_on_error:
            metadata, refreshed = refresh_with_fallback(args.output_dir)
        else:
            metadata, refreshed = refresh(args.output_dir), True
    except RefreshError as exc:
        print(f"Official data refresh failed: {exc}", file=sys.stderr)
        return 2
    label = "Updated official data" if refreshed else "Using verified real-data snapshot"
    print(
        f"{label}: {metadata['coverage']['country_count']} countries; "
        f"{len(metadata['coverage']['years'])} survey years; "
        f"snapshot {metadata['retrieved_at_utc']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
