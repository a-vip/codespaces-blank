# Reproduce or contribute

## Requirements

- Python 3.11 or newer
- Git
- Network access to refresh Eurostat and World Bank sources (or an existing checked-in snapshot)

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev,site]"
ai-research run
pytest
ruff check .
mkdocs build --strict
```

The checked-in snapshot contains real country-level survey estimates from Eurostat and indicators
from the World Bank. Refresh it from the official APIs with
`python scripts/refresh_real_data.py --allow-stale-on-error`. A provider outage uses only the
hash-verified prior real-data snapshot and marks its refresh state as stale; there is no synthetic
or simulated fallback.

## Official APIs currently monitored

| Provider | Measures | Population / definition | API and provenance |
| --- | --- | --- | --- |
| [Eurostat](https://ec.europa.eu/eurostat/web/digital-economy-and-society/database) | Enterprises using at least one AI technology (`E_AI_TANY`); enterprises with at least basic digital intensity (`E_DI3_GELO`, version 3) | Enterprises with at least 10 employed persons; NACE `C10-S951_X_K` coverage. Country-level percentages, not company microdata. | [`isoc_eb_ai`](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_eb_ai); [`isoc_e_dii`](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_e_dii); [reuse policy](https://commission.europa.eu/legal-notice_en) |
| [World Bank](https://data.worldbank.org/) | GDP per capita, PPP (constant 2021 international $); R&D expenditure (% GDP); internet use (% population) | Country-level World Development Indicators; each indicator has its own coverage and update schedule. | [GDP](https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.PP.KD); [R&D](https://api.worldbank.org/v2/country/all/indicator/GB.XPD.RSDV.GD.ZS); [internet](https://api.worldbank.org/v2/country/all/indicator/IT.NET.USER.ZS); [CC BY 4.0](https://datacatalog.worldbank.org/public-licenses) |

Eurostat two-letter geography codes are joined to World Bank ISO-3 codes through the World Bank's
country API; Greece's Eurostat `EL` code is explicitly mapped to World Bank `GR`. The precise
crosswalk, API request URLs, provider update dates, retrieval time, row coverage, and snapshot hashes
are recorded in `data/source_snapshot.json` and the generated report. The API refresh is weekly.

## Add a dataset

1. Review the provider's source documentation, terms, license, citation, update cadence, and
   collection process. Do not commit credentials, gated data, personal data, or data you cannot
   redistribute.
2. Save a documented CSV snapshot in `data/`, or add a public HTTPS CSV URL. The generic ingestor
   rejects non-HTTPS and non-public network addresses, limits remote downloads to 100 MiB, and
   validates redirects. Add exact attribution and license details.
3. Add a source entry to `config/sources.yml` and select it in `config/research-plan.yml`.
4. Declare the actual entity/time `join_keys`; check duplicate keys, units, matched coverage, and
   missingness. The current pipeline uses strict one-to-one inner joins.
5. Add candidate relationships to the versioned plan. Treat any automated lead as exploratory;
   never add causal language without a defensible causal design.
6. Run tests and inspect data coverage, pattern results, the browser export, and source metadata.

## Publish data to the browser studio

The [interactive research studio](studio.md) reads a static CSV export. For safety, that export is
disabled by default for new source catalogs. Every selected catalog entry must explicitly set
`public_data: true`; first confirm that the dataset license and source terms permit the specific
public redistribution. This flag records a human review; it does not interpret a license.

The analysis plan's `viewer` section must list the exact public columns and a positive `max_rows`
cap. Join keys and all other unlisted columns are omitted from the site export. Never include
personal, confidential, gated, or otherwise sensitive information. If any selected source has not
been approved, the pipeline stops instead of quietly publishing its data. Run a fresh pipeline
after changing these settings and review both the JSON report and exported CSV before deployment.

Example source entry:

```yaml
- id: documented-public-indicator
  format: csv
  url: https://data.example.org/indicator.csv
  license: CC-BY-4.0
  public_data: false
  citation: "Provider, Indicator title, release date, URL"
```

Public Hugging Face repositories can be used when the provider exposes a directly downloadable
CSV file and the dataset license permits the intended use. The project does not scrape websites,
download arbitrary archives, access gated data, or bypass provider terms. Convert other public
formats to a documented CSV snapshot with a reviewed, reproducible adapter rather than silently
flattening incompatible data.

## Quality and review

All contributions should preserve auditable settings, cite data and methods, add focused tests
for new behavior, disclose limitations, and avoid causal language beyond the design. Reports are
generated output and should be reviewed before being cited. Keep source licenses separate from
the software license.

## Free GitHub Pages hosting

The site is configured as an independent, free GitHub Pages site at
[`a-vip.github.io/codespaces-blank`](https://a-vip.github.io/codespaces-blank/); no custom domain or
integration with another website is required.

For the first deployment, choose **Settings → Pages → Build and deployment → Source → GitHub
Actions** once. The workflow tests, analyzes, and builds for pushes to `main`, pull requests, weekly
runs, and manual dispatch. Before Pages is enabled, checks still finish successfully with a visible
warning and deployment is skipped. After enabling Pages, rerun **Research site: validate and deploy**
from the Actions tab. Its status badge is shown at the top of the README.
