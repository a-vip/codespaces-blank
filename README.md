# AI Research Observatory

[![Research site workflow](https://github.com/a-vip/codespaces-blank/actions/workflows/site.yml/badge.svg)](https://github.com/a-vip/codespaces-blank/actions/workflows/site.yml)

A reproducible, evidence-first platform for exploring AI datasets and their relationships to
economic, social, institutional, environmental, and technical measures. It ingests declared local
or public CSV sources, validates provenance and joins, runs transparent statistical analyses, and
generates a research report and static publication site.

## View the free GitHub Pages site

The standalone site will be available at **[a-vip.github.io/codespaces-blank](https://a-vip.github.io/codespaces-blank/)** after the one-time Pages setting below. It is independent; it does not need to be embedded in or built into another website.

> **Evidence boundary:** The laboratory now uses real observations from official Eurostat and
> World Bank APIs. Its automatic scan proposes follow-up questions; it cannot establish a cause,
> validate a measure, or certify a “new discovery.” The included official country statistics are
> aggregated, sparse in some years, and not measurements of individual firms or people.

## What ships in this repository

- A license- and citation-aware multi-source CSV catalog, with strict one-to-one joins.
- A versioned plan for year-stratified exploratory correlations; causal hypotheses remain empty
  unless a defensible design is specified in a future study.
- Pearson and Spearman coefficients, uncertainty intervals, and Benjamini-Hochberg correction.
- An optional observational-estimation module, deliberately unused for the current country-level
  descriptive study.
- JSON and human-readable Markdown outputs, provenance hashes, and a MkDocs publication site.
- A browser-based research studio with an adjustable multidimensional scatterplot, filtered data
  table, association matrix, download button, and a guided, keyboard-accessible slide story.
- A scheduled open-data refresh, hash-verified fallback snapshot, country-year analysis, and
  predeclared pattern scan with adjusted p-values and matched-country descriptive comparisons.
- Tests, linting, weekly GitHub Actions, GitHub Pages deployment, contribution and submission
  guidance, and research-question prompts.

## Run locally

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev,site]"
ai-research run
pytest
ruff check .
mkdocs serve
```

The report appears in `docs/reports/latest.md` and `docs/reports/latest.json`. Refresh the live
official APIs and run the laboratory with:

```bash
python scripts/refresh_real_data.py --allow-stale-on-error
ai-research run
```

The [research studio](docs/studio.md) reads the report and a deliberately restricted data export.
Only columns named in `viewer.variables` are published, and every selected source must explicitly
declare `public_data: true` after redistribution rights are checked. The plan applies a row cap.
If any source is not approved for public redistribution, the pipeline fails rather than publishing
its rows. The source refresh keeps an official last-known snapshot if an API is unavailable, marks
the report `stale_verified_snapshot`, and never substitutes invented observations.

The command accepts `--catalog`, `--plan`, `--output`, and `--project-root` for custom projects.

## Add and combine datasets

Add a source to `config/sources.yml` with an ID, `format: csv`, exactly one of `path` or public
`https://` `url`, a license, and a citation. List the source ID in `config/research-plan.yml`.
Every selected source must contain the same declared, unique, non-null `join_keys`. The pipeline
uses strict one-to-one inner joins and reports missing values and the joined-data fingerprint.
Conflicting non-key column names are prefixed with their source ID.
To publish a source's rows in the browser, explicitly set `public_data: true` only after confirming
that public redistribution is permitted. Then configure `viewer.variables` and `viewer.max_rows` in
the plan; export only non-sensitive fields required for exploration. This flag is a deliberate
human authorization, not an automated license interpretation.

Public HTTPS CSV URLs are limited to 100 MiB per download. Private/gated datasets, secrets, and
arbitrary archive extraction are intentionally unsupported. Check redistribution rights and
measurement definitions before adding data. See [contributing](docs/contributing.md) and
[methods](docs/methods.md).

## Scientific safeguards

Each year is analyzed as a country cross-section; all eligible pair/method/year tests share one
Benjamini-Hochberg correction. Repeated years from the same country are not pooled into one
independence-assuming test. Same-country changes are descriptive only. Country-level patterns can
reflect measurement changes, missing coverage, economic structure, common shocks, or ecological
confounding. No causal effect is estimated. Read the [methods and data definitions](docs/methods.md)
before interpreting a result; the automated report is a research lead, not a manuscript or policy
recommendation.

## GitHub Pages workflow

The workflow tests the analysis, generates the report, and builds the site on pushes, pull requests,
weekly runs, and manual dispatch. Scheduled runs fetch current Eurostat and World Bank data; if a
provider has a temporary outage, the workflow uses the hash-verified real snapshot already in the
repository and prominently marks it stale. For free GitHub Pages hosting on this public repository,
make this one-time setting: **Settings → Pages → Build and deployment → Source → GitHub Actions**.
Until that setting is enabled, builds/tests still run successfully and the workflow displays a
warning; the deployment job is skipped. Afterward, pushes to `main` and weekly/manual runs deploy
the site and current analysis.

See the [publication workflow](docs/publication-workflow.md) before citing or submitting generated
analysis.

## License and citations

The software is MIT-licensed. Dataset licenses remain separate and are attributed per source.
For citation metadata, see [`CITATION.cff`](CITATION.cff).
