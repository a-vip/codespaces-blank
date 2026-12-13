# European Enterprise AI Adoption: An Open-Data Laboratory

> **Evidence status:** Exploratory analysis of official Eurostat and World Bank observations; not causal evidence.
> This automated report is a research aid, not a causal verdict or publication-ready claim.

- Generated: 2026-12-13T03:54:07.116853+00:00
- Plan SHA-256: `d9ecb94e72e369ccfa4d1333b2d6264e5146d646334733f28b72f70d9d5ca179`
Joined-data fingerprint: `f651e23c9ea54cb7a708ea0ebc351f1d1192e352ad08000edee1a65ed5cf9b25`

## At a glance

- Joined observations: 132
- Missing values in joined data: 135
- Source datasets: 5
- Exploratory association tests: 52
- Predeclared adjusted hypotheses: 0
- Interactive data viewer: available
- Confidence level: 95%
- False-discovery rate target: 5%

## Data sources and provenance

Official data snapshot: `fresh`; retrieved `2026-12-13T03:53:54.435158+00:00`. The exact API requests, provider update dates, country crosswalk, and file hashes are recorded in the [machine-readable report](latest.json).

| Source | Rows in | Unmatched | Citation | License |
| --- | ---: | ---: | --- | --- |
| `eurostat-ai-enterprise-use` | 132 | 0 | Eurostat, Artificial intelligence by size class of enterprise (isoc_eb_ai; E_AI_TANY; accessed from the official Eurostat API). | European Commission reuse policy; see Eurostat dataset metadata |
| `eurostat-basic-digital-intensity` | 132 | 0 | Eurostat, Digital Intensity by size class of enterprise (isoc_e_dii; E_DI3_GELO, DII version 3; accessed from the official Eurostat API). | European Commission reuse policy; see Eurostat dataset metadata |
| `world-bank-gdp-per-capita` | 132 | 0 | World Bank, World Development Indicators, NY.GDP.PCAP.PP.KD: GDP per capita, PPP (constant 2021 international $). | CC BY 4.0; see World Bank third-party data notices |
| `world-bank-research-development` | 132 | 0 | World Bank, World Development Indicators, GB.XPD.RSDV.GD.ZS: Research and development expenditure (% of GDP). | CC BY 4.0; see World Bank third-party data notices |
| `world-bank-internet-use` | 132 | 0 | World Bank, World Development Indicators, IT.NET.USER.ZS: Individuals using the Internet (% of population). | CC BY 4.0; see World Bank third-party data notices |

## Exploratory associations

Each association is estimated within its survey-year stratum. Intervals for Pearson coefficients use Fisher's z transform; Spearman intervals use percentile bootstrap resampling. Adjusted p-values use Benjamini-Hochberg across the complete pair/method/year test family.

| Variables | Stratum | Method | n | Estimate | 95% CI | Raw p | BH-adjusted p |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| basic_digital_intensity_pct / gdp_per_capita_usd | 2021 | spearman | 31 | 0.801 | [0.624, 0.883] | 6.31e-08 | 6.56e-07 |
| gdp_per_capita_usd / internet_users_pct | 2021 | spearman | 33 | 0.786 | [0.567, 0.913] | 5.79e-08 | 6.56e-07 |
| gdp_per_capita_usd / internet_users_pct | 2023 | spearman | 33 | 0.798 | [0.595, 0.911] | 2.64e-08 | 6.56e-07 |
| gdp_per_capita_usd / internet_users_pct | 2024 | spearman | 33 | 0.800 | [0.593, 0.910] | 2.35e-08 | 6.56e-07 |
| ai_enterprises_pct / basic_digital_intensity_pct | 2025 | pearson | 32 | 0.797 | [0.622, 0.897] | 4.65e-08 | 6.56e-07 |
| ai_enterprises_pct / gdp_per_capita_usd | 2021 | spearman | 33 | 0.775 | [0.595, 0.870] | 1.16e-07 | 8.21e-07 |
| ai_enterprises_pct / basic_digital_intensity_pct | 2025 | spearman | 32 | 0.782 | [0.547, 0.915] | 1.26e-07 | 8.21e-07 |
| ai_enterprises_pct / gdp_per_capita_usd | 2025 | spearman | 33 | 0.774 | [0.622, 0.862] | 1.26e-07 | 8.21e-07 |
| ai_enterprises_pct / gdp_per_capita_usd | 2024 | spearman | 33 | 0.769 | [0.589, 0.853] | 1.67e-07 | 9.68e-07 |
| gdp_per_capita_usd / internet_users_pct | 2023 | pearson | 33 | 0.766 | [0.574, 0.878] | 2.05e-07 | 1.06e-06 |
| basic_digital_intensity_pct / gdp_per_capita_usd | 2025 | spearman | 32 | 0.769 | [0.551, 0.905] | 2.71e-07 | 1.28e-06 |
| gdp_per_capita_usd / internet_users_pct | 2024 | pearson | 33 | 0.751 | [0.549, 0.870] | 4.91e-07 | 2.13e-06 |
| ai_enterprises_pct / internet_users_pct | 2024 | pearson | 33 | 0.743 | [0.537, 0.866] | 7.15e-07 | 2.86e-06 |
| ai_enterprises_pct / gdp_per_capita_usd | 2023 | spearman | 32 | 0.749 | [0.576, 0.837] | 8.06e-07 | 2.99e-06 |
| ai_enterprises_pct / basic_digital_intensity_pct | 2021 | spearman | 31 | 0.744 | [0.489, 0.895] | 1.61e-06 | 5.59e-06 |
| ai_enterprises_pct / basic_digital_intensity_pct | 2021 | pearson | 31 | 0.737 | [0.518, 0.865] | 2.28e-06 | 7.42e-06 |
| basic_digital_intensity_pct / gdp_per_capita_usd | 2023 | spearman | 31 | 0.735 | [0.517, 0.865] | 2.48e-06 | 7.59e-06 |
| gdp_per_capita_usd / internet_users_pct | 2021 | pearson | 33 | 0.716 | [0.493, 0.850] | 2.87e-06 | 8.28e-06 |
| ai_enterprises_pct / basic_digital_intensity_pct | 2023 | pearson | 31 | 0.721 | [0.492, 0.856] | 4.82e-06 | 1.32e-05 |
| ai_enterprises_pct / internet_users_pct | 2024 | spearman | 33 | 0.692 | [0.440, 0.829] | 8.1e-06 | 2.11e-05 |
| ai_enterprises_pct / basic_digital_intensity_pct | 2023 | spearman | 31 | 0.704 | [0.452, 0.849] | 9.9e-06 | 2.34e-05 |
| basic_digital_intensity_pct / internet_users_pct | 2023 | spearman | 31 | 0.704 | [0.500, 0.846] | 9.9e-06 | 2.34e-05 |
| basic_digital_intensity_pct / internet_users_pct | 2023 | pearson | 31 | 0.695 | [0.452, 0.842] | 1.44e-05 | 3.26e-05 |
| ai_enterprises_pct / internet_users_pct | 2021 | spearman | 33 | 0.676 | [0.450, 0.816] | 1.55e-05 | 3.26e-05 |
| basic_digital_intensity_pct / internet_users_pct | 2021 | spearman | 31 | 0.693 | [0.424, 0.860] | 1.57e-05 | 3.26e-05 |
| ai_enterprises_pct / internet_users_pct | 2023 | pearson | 32 | 0.678 | [0.431, 0.830] | 2.04e-05 | 4.09e-05 |
| ai_enterprises_pct / internet_users_pct | 2021 | pearson | 33 | 0.651 | [0.396, 0.813] | 4.12e-05 | 7.93e-05 |
| basic_digital_intensity_pct / internet_users_pct | 2021 | pearson | 31 | 0.660 | [0.399, 0.822] | 5.33e-05 | 9.89e-05 |
| ai_enterprises_pct / internet_users_pct | 2023 | spearman | 32 | 0.649 | [0.393, 0.790] | 5.83e-05 | 0.000104 |
| ai_enterprises_pct / gdp_per_capita_usd | 2024 | pearson | 33 | 0.637 | [0.375, 0.804] | 6.83e-05 | 0.000118 |
| ai_enterprises_pct / rd_expenditure_pct_gdp | 2023 | pearson | 31 | 0.628 | [0.352, 0.804] | 0.000154 | 0.000259 |
| ai_enterprises_pct / rd_expenditure_pct_gdp | 2023 | spearman | 31 | 0.616 | [0.305, 0.833] | 0.000227 | 0.000369 |
| ai_enterprises_pct / gdp_per_capita_usd | 2025 | pearson | 33 | 0.595 | [0.316, 0.779] | 0.00026 | 0.00041 |
| basic_digital_intensity_pct / rd_expenditure_pct_gdp | 2021 | pearson | 30 | 0.616 | [0.328, 0.799] | 0.000292 | 0.000446 |
| ai_enterprises_pct / rd_expenditure_pct_gdp | 2021 | pearson | 32 | 0.597 | [0.313, 0.783] | 0.000311 | 0.000461 |
| ai_enterprises_pct / gdp_per_capita_usd | 2021 | pearson | 33 | 0.585 | [0.302, 0.773] | 0.000351 | 0.000487 |
| ai_enterprises_pct / gdp_per_capita_usd | 2023 | pearson | 32 | 0.592 | [0.307, 0.780] | 0.000356 | 0.000487 |
| gdp_per_capita_usd / rd_expenditure_pct_gdp | 2023 | spearman | 31 | 0.601 | [0.328, 0.804] | 0.000348 | 0.000487 |
| gdp_per_capita_usd / rd_expenditure_pct_gdp | 2021 | spearman | 32 | 0.588 | [0.250, 0.804] | 0.000398 | 0.00053 |
| ai_enterprises_pct / rd_expenditure_pct_gdp | 2021 | spearman | 32 | 0.583 | [0.304, 0.758] | 0.00046 | 0.000598 |
| basic_digital_intensity_pct / rd_expenditure_pct_gdp | 2023 | pearson | 30 | 0.578 | [0.275, 0.777] | 0.000823 | 0.00104 |
| basic_digital_intensity_pct / rd_expenditure_pct_gdp | 2021 | spearman | 30 | 0.553 | [0.172, 0.810] | 0.00152 | 0.00188 |
| basic_digital_intensity_pct / gdp_per_capita_usd | 2025 | pearson | 32 | 0.527 | [0.218, 0.740] | 0.00194 | 0.00235 |
| basic_digital_intensity_pct / gdp_per_capita_usd | 2021 | pearson | 31 | 0.531 | [0.218, 0.745] | 0.0021 | 0.00248 |
| basic_digital_intensity_pct / rd_expenditure_pct_gdp | 2023 | spearman | 30 | 0.523 | [0.152, 0.784] | 0.00302 | 0.00349 |
| rd_expenditure_pct_gdp / internet_users_pct | 2021 | pearson | 32 | 0.505 | [0.190, 0.726] | 0.00318 | 0.00359 |
| rd_expenditure_pct_gdp / internet_users_pct | 2021 | spearman | 32 | 0.488 | [0.148, 0.724] | 0.00465 | 0.00515 |
| basic_digital_intensity_pct / gdp_per_capita_usd | 2023 | pearson | 31 | 0.492 | [0.167, 0.721] | 0.00489 | 0.0053 |
| rd_expenditure_pct_gdp / internet_users_pct | 2023 | pearson | 31 | 0.488 | [0.161, 0.718] | 0.0054 | 0.00573 |
| rd_expenditure_pct_gdp / internet_users_pct | 2023 | spearman | 31 | 0.472 | [0.181, 0.683] | 0.00732 | 0.00761 |
| gdp_per_capita_usd / rd_expenditure_pct_gdp | 2021 | pearson | 32 | 0.297 | [-0.057, 0.585] | 0.0985 | 0.1 |
| gdp_per_capita_usd / rd_expenditure_pct_gdp | 2023 | pearson | 31 | 0.296 | [-0.065, 0.589] | 0.106 | 0.106 |

## Year-by-year landscape

These are descriptive country medians and means. Country coverage changes by indicator and year; see the non-missing sample count for each row.

| Year | Measure | Countries with data | Mean | Median |
| --- | --- | ---: | ---: | ---: |
| 2021 | ai_enterprises_pct | 33 | 7.01 | 6.17 |
| 2021 | basic_digital_intensity_pct | 31 | 55.49 | 55.06 |
| 2021 | gdp_per_capita_usd | 33 | 50674.14 | 45897.37 |
| 2021 | rd_expenditure_pct_gdp | 32 | 1.61 | 1.41 |
| 2021 | internet_users_pct | 33 | 87.39 | 88.64 |
| 2023 | ai_enterprises_pct | 32 | 7.81 | 6.47 |
| 2023 | basic_digital_intensity_pct | 31 | 59.38 | 59.01 |
| 2023 | gdp_per_capita_usd | 33 | 52182.99 | 47322.59 |
| 2023 | rd_expenditure_pct_gdp | 31 | 1.70 | 1.49 |
| 2023 | internet_users_pct | 33 | 90.32 | 90.38 |
| 2024 | ai_enterprises_pct | 33 | 13.36 | 10.78 |
| 2024 | basic_digital_intensity_pct | 0 | — | — |
| 2024 | gdp_per_capita_usd | 33 | 52830.06 | 47972.53 |
| 2024 | rd_expenditure_pct_gdp | 2 | 0.58 | 0.58 |
| 2024 | internet_users_pct | 33 | 91.36 | 90.76 |
| 2025 | ai_enterprises_pct | 33 | 19.27 | 18.00 |
| 2025 | basic_digital_intensity_pct | 32 | 70.35 | 73.27 |
| 2025 | gdp_per_capita_usd | 33 | 53892.91 | 49091.02 |
| 2025 | rd_expenditure_pct_gdp | 0 | — | — |
| 2025 | internet_users_pct | 4 | 94.15 | 93.85 |

## Matched-country changes

For a less misleading comparison, the automated scan pairs the same countries at two reported time points. Values remain descriptive: surveys, coverage, definitions and other conditions can change.

| Measure | Start → end | Matched countries | Mean change | Median change |
| --- | --- | ---: | ---: | ---: |
| ai_enterprises_pct | 2021 → 2025 | 33 | +12.26 | +11.35 |
| basic_digital_intensity_pct | 2021 → 2025 | 31 | +15.71 | +15.02 |
| gdp_per_capita_usd | 2021 → 2025 | 33 | +3218.77 | +3168.36 |
| rd_expenditure_pct_gdp | 2021 → 2023 | 31 | +0.04 | +0.04 |
| internet_users_pct | 2021 → 2024 | 33 | +3.97 | +2.99 |

## Automated pattern scan: leads, not verdicts

These are candidate follow-up questions selected by the versioned analysis plan. The false-discovery correction covers all eligible pair/method/year tests together. The computer can point to a pattern; it cannot establish a mechanism or announce new knowledge without independent evidence and human review.
- **ai_enterprises_pct and basic_digital_intensity_pct** (pearson, year=2021, n=31, r=0.74, BH-adjusted p=7.42e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and basic_digital_intensity_pct** (spearman, year=2021, n=31, r=0.74, BH-adjusted p=5.59e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (pearson, year=2021, n=33, r=0.58, BH-adjusted p=0.000487): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (spearman, year=2021, n=33, r=0.78, BH-adjusted p=8.21e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and rd_expenditure_pct_gdp** (pearson, year=2021, n=32, r=0.60, BH-adjusted p=0.000461): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and rd_expenditure_pct_gdp** (spearman, year=2021, n=32, r=0.58, BH-adjusted p=0.000598): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and internet_users_pct** (pearson, year=2021, n=33, r=0.65, BH-adjusted p=7.93e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and internet_users_pct** (spearman, year=2021, n=33, r=0.68, BH-adjusted p=3.26e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and gdp_per_capita_usd** (pearson, year=2021, n=31, r=0.53, BH-adjusted p=0.00248): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and gdp_per_capita_usd** (spearman, year=2021, n=31, r=0.80, BH-adjusted p=6.56e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and rd_expenditure_pct_gdp** (pearson, year=2021, n=30, r=0.62, BH-adjusted p=0.000446): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and rd_expenditure_pct_gdp** (spearman, year=2021, n=30, r=0.55, BH-adjusted p=0.00188): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and internet_users_pct** (pearson, year=2021, n=31, r=0.66, BH-adjusted p=9.89e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and internet_users_pct** (spearman, year=2021, n=31, r=0.69, BH-adjusted p=3.26e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and rd_expenditure_pct_gdp** (spearman, year=2021, n=32, r=0.59, BH-adjusted p=0.00053): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and internet_users_pct** (pearson, year=2021, n=33, r=0.72, BH-adjusted p=8.28e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and internet_users_pct** (spearman, year=2021, n=33, r=0.79, BH-adjusted p=6.56e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **rd_expenditure_pct_gdp and internet_users_pct** (pearson, year=2021, n=32, r=0.51, BH-adjusted p=0.00359): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **rd_expenditure_pct_gdp and internet_users_pct** (spearman, year=2021, n=32, r=0.49, BH-adjusted p=0.00515): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and basic_digital_intensity_pct** (pearson, year=2023, n=31, r=0.72, BH-adjusted p=1.32e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and basic_digital_intensity_pct** (spearman, year=2023, n=31, r=0.70, BH-adjusted p=2.34e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (pearson, year=2023, n=32, r=0.59, BH-adjusted p=0.000487): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (spearman, year=2023, n=32, r=0.75, BH-adjusted p=2.99e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and rd_expenditure_pct_gdp** (pearson, year=2023, n=31, r=0.63, BH-adjusted p=0.000259): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and rd_expenditure_pct_gdp** (spearman, year=2023, n=31, r=0.62, BH-adjusted p=0.000369): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and internet_users_pct** (pearson, year=2023, n=32, r=0.68, BH-adjusted p=4.09e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and internet_users_pct** (spearman, year=2023, n=32, r=0.65, BH-adjusted p=0.000104): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and gdp_per_capita_usd** (pearson, year=2023, n=31, r=0.49, BH-adjusted p=0.0053): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and gdp_per_capita_usd** (spearman, year=2023, n=31, r=0.74, BH-adjusted p=7.59e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and rd_expenditure_pct_gdp** (pearson, year=2023, n=30, r=0.58, BH-adjusted p=0.00104): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and rd_expenditure_pct_gdp** (spearman, year=2023, n=30, r=0.52, BH-adjusted p=0.00349): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and internet_users_pct** (pearson, year=2023, n=31, r=0.69, BH-adjusted p=3.26e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and internet_users_pct** (spearman, year=2023, n=31, r=0.70, BH-adjusted p=2.34e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and rd_expenditure_pct_gdp** (spearman, year=2023, n=31, r=0.60, BH-adjusted p=0.000487): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and internet_users_pct** (pearson, year=2023, n=33, r=0.77, BH-adjusted p=1.06e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and internet_users_pct** (spearman, year=2023, n=33, r=0.80, BH-adjusted p=6.56e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **rd_expenditure_pct_gdp and internet_users_pct** (pearson, year=2023, n=31, r=0.49, BH-adjusted p=0.00573): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **rd_expenditure_pct_gdp and internet_users_pct** (spearman, year=2023, n=31, r=0.47, BH-adjusted p=0.00761): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (pearson, year=2024, n=33, r=0.64, BH-adjusted p=0.000118): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (spearman, year=2024, n=33, r=0.77, BH-adjusted p=9.68e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and internet_users_pct** (pearson, year=2024, n=33, r=0.74, BH-adjusted p=2.86e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and internet_users_pct** (spearman, year=2024, n=33, r=0.69, BH-adjusted p=2.11e-05): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and internet_users_pct** (pearson, year=2024, n=33, r=0.75, BH-adjusted p=2.13e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **gdp_per_capita_usd and internet_users_pct** (spearman, year=2024, n=33, r=0.80, BH-adjusted p=6.56e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and basic_digital_intensity_pct** (pearson, year=2025, n=32, r=0.80, BH-adjusted p=6.56e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and basic_digital_intensity_pct** (spearman, year=2025, n=32, r=0.78, BH-adjusted p=8.21e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (pearson, year=2025, n=33, r=0.59, BH-adjusted p=0.00041): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **ai_enterprises_pct and gdp_per_capita_usd** (spearman, year=2025, n=33, r=0.77, BH-adjusted p=8.21e-07): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and gdp_per_capita_usd** (pearson, year=2025, n=32, r=0.53, BH-adjusted p=0.00235): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.
- **basic_digital_intensity_pct and gdp_per_capita_usd** (spearman, year=2025, n=32, r=0.77, BH-adjusted p=1.28e-06): Check whether this positive within-year association survives independent data, source-definition review, and defensible sensitivity analyses. It is not causal evidence.

## Causal effects

No causal effect is estimated. This lab screens for descriptive patterns only; regression adjustment and correlation do not establish causal effects.

## Limitations and interpretation

- Associations are descriptive; no direction, mechanism, or causal effect is implied.
- These are country-level ecological estimates. Relationships between national statistics do not establish relationships among individual firms or people.
- Pairwise deletion can make sample sizes differ across results; missing-data mechanisms have not been modeled.
- Within each year, confidence intervals and p-values assume independent country observations. Shared shocks, regional dependence, survey design, and cross-country measurement differences are not modeled.
- Same-country changes are descriptive only; changes in coverage, survey methods, definitions, and unmeasured conditions may explain apparent trends.
- Replication, source-specific measurement review, robustness analyses, and independent peer review are required before drawing policy or scientific conclusions.

## Reproducibility

Software version: `0.1.0`. Runtime: Python 3.14.2, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1. Random seed: `2026`. Bootstrap replicates: 1000.
See [`methods.md`](../methods.md), [`research-agenda.md`](../research-agenda.md), and the version-controlled plan for analysis details.
