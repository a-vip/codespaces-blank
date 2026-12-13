# Methods and evidence standards

## Data contracts

Every source must have a stable identifier, format, path or HTTPS URL, license, and citation in
`config/sources.yml`. Every analysis run records the selected source IDs, keys, row counts, missing
values, source citations, plan SHA-256, joined-data fingerprint, software version, and random seed.
No source is silently inferred or selected by a language model.

CSV sources must be small enough for a single analysis run (remote downloads are limited to
100 MiB). Each selected source must have unique, non-null values for every declared join key.
Sources are combined with a one-to-one inner join; unmatched observations are excluded. Name
collisions are prefixed with the source ID. This is intentionally strict: the analyst should
resolve duplicate entities, time periods, units, and unmatched populations before the join.

## Current laboratory data

The current analysis joins annual Eurostat country percentages for enterprise AI use and basic
digital intensity with World Bank GDP-per-capita (PPP), R&D, and internet-use indicators. The
Eurostat enterprise population has at least 10 employed persons and uses the configured NACE
activity coverage; it is not a census of all firms. World Bank indicators have different update
cycles and country coverage. See the [contribution guide](contributing.md) and generated source
snapshot for codes, citations, terms, provider update dates, and exact API requests. Digital
intensity DII version 3 has no observations for 2024 in the current snapshot; this gap is preserved
as missing rather than imputed.

## Exploratory associations

The configured variable family is tested separately within each survey year using Pearson and
Spearman coefficients. Pearson intervals use the Fisher z transform; Spearman intervals use a
seeded percentile bootstrap. Benjamini-Hochberg adjusted p-values are computed across the entire
pair/method/year test family. Pairwise complete cases are used, so each result reports its own
sample size. Constant or undersized pairs are omitted. Correlations describe co-movement only; no
direction or mechanism is inferred.

Within-year intervals and p-values assume independent country observations. Countries may share
regional, economic, and policy shocks, so this assumption is imperfect. Repeated country-years are
not pooled into one cross-sectional test; clustered sampling, serial dependence, or survey designs
would require design-aware estimators before p-values or intervals could be interpreted. National
associations do not imply firm- or person-level associations (ecological fallacy).

## Observational estimates

Each registered hypothesis names a binary 0/1 treatment, numeric outcome, and covariate adjustment
set. The estimate standardizes predictions from an additive linear regression; under this model it
equals the treatment coefficient. HC3 heteroskedasticity-robust standard errors and percentile
bootstrap intervals are reported. P-values across registered causal hypotheses receive a separate
Benjamini-Hochberg correction.

This estimator is not a general causal-identification engine. Any causal interpretation depends
on the stated design and assumptions: consistency, conditional exchangeability, positivity,
no interference, valid measurement, and correct model specification. These assumptions are not
validated by the regression. Reported per-covariate marginal ranges do not establish joint
positivity. Pre-treatment covariates, a causal graph, target population, estimand, missingness
strategy, and sensitivity analysis must be assessed by a domain researcher. Standard errors and
bootstrap intervals assume independent observations; panel, cluster, and survey data require
design-aware inference.

## Confirmatory vs exploratory work

Freeze the hypotheses, variable definitions, primary outcome, adjustment set, population, key
selection rules, and analysis settings in `config/research-plan.yml` before inspecting results.
The repository history timestamps changes, and each report includes the plan hash; neither feature
prevents analytical flexibility or substitutes for an external preregistration. Clearly label
post-hoc analyses, report every tested hypothesis, and avoid treating the automated report as a
confirmatory paper.

## Required practice before a scientific claim

1. Verify the source's provenance, license, sampling, definitions, and update history.
2. Reconcile units, geographic and temporal coverage, deduplication, and join attrition.
3. Assess missingness, measurement validity, selection, and whether the estimand is meaningful.
4. Draw and defend a causal graph before selecting adjustment variables.
5. Test plausible alternative specifications and negative controls; disclose all variants.
6. Replicate on independent data and report uncertainty, null results, and limitations.
7. Obtain domain and independent methodological review before policy, clinical, or societal claims.

Statistical significance is not practical importance. Effect sizes and intervals should be
interpreted in the domain's units and alongside measurement and design uncertainty.
