# AI Research Observatory

An open, reproducible workspace for investigating how AI is developed, evaluated, adopted, and
experienced across society. The project is designed to combine responsibly licensed datasets,
make uncertainty visible, and generate auditable research leads—not to turn correlation into a
causal story.

## What this project does

- Reads local or public CSV datasets declared in a provenance-aware catalog.
- Joins sources only on keys explicitly selected in the research plan.
- Runs preregistered binary-treatment observational estimates separately from exploratory
  correlations, with uncertainty intervals and multiple-testing correction.
- Produces structured JSON, a readable Markdown report, and this publishable static website.
- Records the plan hash, data fingerprint, citations, licenses, and analysis settings for each run.

## Latest run

[Read the latest generated report](reports/latest.md) or
[download its structured JSON](reports/latest.json). The checked-in report is a synthetic
demonstration; it is not evidence about real AI systems, workers, institutions, or countries.

Open the [interactive research studio](studio.md) to explore its explicitly published rows,
change plot dimensions, inspect the correlation map, download a filtered view, or follow a guided
story through the report.

## Start here

1. Read the [methods and evidence standards](methods.md).
2. Follow [reproduction and contribution instructions](contributing.md).
3. Use the [research agenda](research-agenda.md) for questions worth testing—not as a list of
   findings.
4. See the [publication workflow](publication-workflow.md) before citing or submitting results.

## Scope and safeguards

This is an extensible analysis framework, not an all-knowing dataset aggregator. Data stewards
must choose sources, verify their licenses and measurement quality, document joins and definitions,
and record an analysis plan before interpreting results. The automated site labels generated
reports as exploratory. It does not submit papers, make policy recommendations, or claim that an
estimate is causal merely because a regression was fit.

The site is configured for free GitHub Pages at
[`a-vip.github.io/codespaces-blank`](https://a-vip.github.io/codespaces-blank/), pending the
one-time Pages setting described in the README. It is independent and does not need to be integrated
into another website; a custom domain can be considered separately later.
