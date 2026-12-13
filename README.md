# AI Research Observatory

A reproducible, evidence-first platform for exploring AI datasets and their relationships to
economic, social, institutional, environmental, and technical measures. It ingests declared local
or public CSV sources, validates provenance and joins, runs transparent statistical analyses, and
generates a research report and static publication site.

> **Important:** The included data is fictional and exists only to verify the pipeline. It makes no
> empirical claim about AI or society. Correlation is not causation; the causal module is an
> assumption-bound observational estimator, not an identification oracle.

## What ships in this repository

- A license- and citation-aware multi-source CSV catalog, with strict one-to-one joins.
- A versioned analysis plan for exploratory correlations and predeclared hypotheses.
- Pearson and Spearman coefficients, uncertainty intervals, and Benjamini-Hochberg correction.
- Binary-treatment linear standardization with HC3 standard errors, bootstrap intervals, and
  marginal overlap diagnostics.
- JSON and human-readable Markdown outputs, provenance hashes, and a MkDocs publication site.
- A browser-based research studio with an adjustable multidimensional scatterplot, filtered data
  table, association matrix, download button, and a guided, keyboard-accessible slide story.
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

The report appears in `docs/reports/latest.md` and `docs/reports/latest.json`. Recreate the
deterministic, fictional cross-section with:

```bash
python scripts/generate_demo_data.py
```

The [research studio](docs/studio.md) reads the report and a deliberately restricted data export.
Only columns named in `viewer.variables` are published, and every selected source must explicitly
declare `public_data: true` after redistribution rights are checked. The plan applies a row cap.
If any source is not approved for public redistribution, the pipeline fails rather than publishing
its rows. The synthetic fixture is approved for the demo.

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

The correlation family includes all configured variable pairs and both methods; its adjusted
p-values use Benjamini-Hochberg. Each causal hypothesis must declare its adjustment set and a
causal-assumptions statement. Estimates use a linear additive model; robust and bootstrap intervals
do not repair unmeasured confounding, selection, poor overlap, or misspecification. Review the
causal graph, define the estimand and target population, and test sensitivity before causal claims.
Current inferential procedures assume independent observations; repeated-measure, clustered, and
survey samples need design-aware methods. The automated report is an exploratory aid, not a
manuscript or policy recommendation.

## Publish at `aviperera.com`

The static site and weekly GitHub Actions workflow are configured for
[aviperera.com](https://aviperera.com/) and are ready for a public
`a-vip/ai-research-observatory` repository. If it does not exist yet, create it and push this
branch:

```bash
gh repo create a-vip/ai-research-observatory --public --source=. --remote=observatory --push
```

Then select **GitHub Actions** under repository **Settings → Pages** and configure the custom
domain's DNS using GitHub Pages' current instructions. Once HTTPS is available, enable HTTPS
enforcement. The **Publish research site** workflow runs on pushes to `main`, weekly, or by manual
dispatch.

The workflow builds the website; DNS and domain ownership remain separate domain-provider settings.
Review the [publication workflow](docs/publication-workflow.md) before citing or submitting any
generated analysis.

## License and citations

The software is MIT-licensed. Dataset licenses remain separate and are attributed per source.
For citation metadata, see [`CITATION.cff`](CITATION.cff).
