# Research studio

<p class="studio-deck">A small observatory for looking at the same evidence from several angles. Change an axis, colour, point size, or time window; then inspect the records behind the picture.</p>

<div class="studio-note" role="note">
  <strong>Before you explore:</strong> these are real, published country-level statistics from
  Eurostat and the World Bank—not individual company records. A pattern in a picture is a question
  to examine, not proof of an explanation.
</div>

## Set the scene

<div id="studio-status" class="studio-status" role="status" aria-live="polite">Loading the research report and its explicitly approved viewer data…</div>

<section id="studio-summary" class="studio-summary" aria-label="Dataset summary" hidden>
  <article class="studio-stat"><span class="studio-stat-label">Rows in this view</span><strong id="summary-rows">—</strong></article>
  <article class="studio-stat"><span class="studio-stat-label">Fields available to explore</span><strong id="summary-fields">—</strong></article>
  <article class="studio-stat"><span class="studio-stat-label">Data coverage</span><strong id="summary-missing">—</strong></article>
  <article class="studio-stat"><span class="studio-stat-label">Report generated</span><strong id="summary-date">—</strong></article>
</section>

## A picture is a choice

Every scatterplot needs two axes. You decide which measurements get to stand beside one another.
Colour can add another dimension; point size can add one more. The controls change the view, not
the data or the analysis plan.

<section id="explorer" class="studio-panel" aria-labelledby="explorer-heading" hidden>
  <h3 id="explorer-heading">Explore the observations</h3>
  <div class="studio-controls">
    <label for="x-variable">Horizontal axis <select id="x-variable"></select></label>
    <label for="y-variable">Vertical axis <select id="y-variable"></select></label>
    <label for="colour-variable">Colour by <select id="colour-variable"></select></label>
    <label for="size-variable">Point size <select id="size-variable"></select></label>
  </div>
  <div class="studio-controls studio-range-controls">
    <label for="range-min">Window: <span id="range-label">all observations</span>
      <span class="studio-range-pair">
        <span>From <output id="range-min-value">—</output><input id="range-min" type="range"></span>
        <span>To <output id="range-max-value">—</output><input id="range-max" type="range"></span>
      </span>
    </label>
    <label for="row-search">Find a row <input id="row-search" type="search" placeholder="Search any visible field"></label>
    <button id="download-view" class="studio-button" type="button">Download this view as CSV</button>
  </div>
  <p id="chart-caption" class="studio-caption"></p>
  <div id="scatterplot" class="studio-chart" role="img"></div>
  <p class="studio-caption">Each dot is one row. The dashed line marks the average of each displayed axis; it is a visual guide, not a fitted trend or causal effect. For a screen-reader-friendly equivalent, use the data table below.</p>
  <div id="chart-legend" class="studio-legend" aria-label="Chart colour key"></div>

  <details class="studio-details">
    <summary>What does this picture leave out?</summary>
    <p>Changing axes can reveal or hide structure. A group can look different because of how it was measured, which rows are missing, or which observations made it into the dataset. This explorer does not             adjust for confounders or calculate a new statistical test. Use the precomputed estimates below for the declared analysis, and read the <a href="../methods/">methods and assumptions</a>.</p>
  </details>

  <div class="studio-table-heading">
    <div><h3>Rows behind the picture</h3><p id="table-count" class="studio-caption"></p></div>
    <div class="studio-pagination"><button id="page-previous" class="studio-button" type="button">Previous</button><span id="page-label" aria-live="polite"></span><button id="page-next" class="studio-button" type="button">Next</button></div>
  </div>
  <div class="studio-table-wrap">
    <table id="data-table">
      <caption>Filtered dataset observations. Table rows are the accessible alternative to the scatterplot.</caption>
      <thead></thead>
      <tbody></tbody>
    </table>
  </div>
</section>

## Look across the whole map

The correlation matrix is a map of pairwise co-movement from the declared report. Darker colour
means a larger absolute Pearson coefficient; blue and orange distinguish positive and negative
directions. The printed number is the coefficient itself. Empty cells mean the pair was not in
the report. Correlation does not establish which variable came first, what caused either one, or
whether either measurement captures what its name suggests.

<section id="matrix-panel" class="studio-panel" aria-labelledby="matrix-heading" hidden>
  <h3 id="matrix-heading">Pairwise association map</h3>
  <label for="correlation-year">Survey year
    <select id="correlation-year" aria-label="Year used in the correlation matrix"></select>
  </label>
  <p class="studio-caption">Pearson correlation coefficients for the selected year. Choose a cell to set the scatterplot axes.</p>
  <div id="correlation-matrix" class="studio-table-wrap"></div>
</section>

## Follow the evidence: a short research story

These slides are generated from the same report shown above. They are a guided tour through the
observations and their limits—not a causal story. Use the buttons, or the left and right arrow keys
when the presentation itself has focus.

<section id="presentation" class="studio-presentation" aria-label="Guided research presentation" tabindex="0" hidden>
  <div class="studio-slide-top"><span id="slide-kicker">FIELD NOTES / 01</span><span id="slide-counter">1 / 5</span></div>
  <div id="slide-content" class="studio-slide-content" aria-live="polite"></div>
  <div class="studio-slide-controls">
    <button id="slide-previous" class="studio-button" type="button">← Previous</button>
    <div id="slide-dots" class="studio-slide-dots" aria-label="Choose a slide"></div>
    <button id="slide-next" class="studio-button studio-button-primary" type="button">Next →</button>
  </div>
</section>

## What the analysis says

These summaries were computed by the reproducible analysis pipeline and are not recalculated by
the browser. The scan analyzes each survey year separately, adjusts the full family of tests for
multiple comparisons, and reports descriptive changes only for the same countries observed at both
endpoints. A table cannot repair changes in survey design, missing values, or ecological confounding.
Association cards follow the year selected above. The full report lists all eligible year-specific
tests and their family-wide adjusted p-values.

<section id="results-panel" class="studio-panel" aria-labelledby="results-heading" hidden>
  <h3 id="results-heading">Automated pattern scan</h3>
  <div id="result-cards" class="studio-results"></div>
</section>

## Keep the evidence attached to its origins

The report snapshot below names its sources and licenses so a compelling picture never has to
travel alone. Hashes let collaborators check whether the research plan or joined observations have
changed between runs. A stale-snapshot warning means a scheduled API refresh failed and the workflow
served the last hash-verified real observations instead.

<section class="studio-panel" aria-labelledby="provenance-heading">
  <h3 id="provenance-heading">Source trail and reproducibility</h3>
  <div id="source-list"></div>
  <p id="provenance-summary" class="studio-caption"></p>
  <p><a href="../reports/latest.md">Read the complete report</a> ·
    <a href="../reports/latest.json">Download machine-readable results</a></p>
</section>

## Where should the story go next?

A useful lead survives new data, new measurements, and skeptical alternative explanations. It may
also disappear—and that is a result worth reporting. The [research agenda](research-agenda.md)
offers questions, not predetermined answers. The [publication workflow](publication-workflow.md)
explains what must happen before an automated report becomes a submission.

<script src="../assets/research-studio.js" defer></script>
