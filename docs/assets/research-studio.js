(() => {
  "use strict";

  const PAGE_SIZE = 20;
  const COLORS = ["#276b78", "#c56b42", "#628455", "#885b8c", "#b28a2e", "#4d6fa5"];
  const state = {
    report: null,
    rows: [],
    fields: [],
    numericFields: [],
    page: 0,
    slide: 0,
    filtered: [],
    numericRange: null,
  };
  const byId = (id) => document.getElementById(id);
  const escapeHtml = (value) =>
    String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);
  const formatNumber = (value, digits = 3) =>
    Number.isFinite(Number(value)) ? Number(value).toLocaleString(undefined, {
      maximumFractionDigits: digits,
    }) : "not available";
  const numeric = (value) => value !== "" && value !== null && Number.isFinite(Number(value));

  function parseCsv(text) {
    if (text.startsWith("\uFEFF")) text = text.slice(1);
    const records = [];
    let record = [];
    let field = "";
    let quoted = false;
    for (let index = 0; index < text.length; index += 1) {
      const character = text[index];
      if (quoted) {
        if (character === '"' && text[index + 1] === '"') {
          field += '"';
          index += 1;
        } else if (character === '"') {
          quoted = false;
        } else {
          field += character;
        }
      } else if (character === '"' && field === "") {
        quoted = true;
      } else if (character === ",") {
        record.push(field);
        field = "";
      } else if (character === "\n" || character === "\r") {
        if (character === "\r" && text[index + 1] === "\n") index += 1;
        record.push(field);
        if (record.some((value) => value !== "")) records.push(record);
        record = [];
        field = "";
      } else {
        field += character;
      }
    }
    if (quoted) throw new Error("The published data file contains an unfinished quoted field.");
    if (field !== "" || record.length) {
      record.push(field);
      if (record.some((value) => value !== "")) records.push(record);
    }
    if (records.length < 2) throw new Error("The published data file has no observation rows.");
    const headers = records[0];
    if (new Set(headers).size !== headers.length || headers.some((header) => !header)) {
      throw new Error("The published data file must have unique, non-empty column names.");
    }
    return records.slice(1).map((values, rowIndex) => {
      if (values.length !== headers.length) {
        throw new Error(`Data row ${rowIndex + 2} has the wrong number of columns.`);
      }
      return Object.fromEntries(headers.map((header, index) => [header, values[index]]));
    });
  }

  async function fetchJson(url) {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) throw new Error(`Report request failed (${response.status}).`);
    return response.json();
  }

  async function fetchText(url) {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) throw new Error(`Data request failed (${response.status}).`);
    return response.text();
  }

  function setStatus(message, stateName = "ready") {
    const status = byId("studio-status");
    status.textContent = message;
    status.dataset.state = stateName;
  }

  function initializeSelect(id, options, defaultValue) {
    const select = byId(id);
    select.replaceChildren();
    for (const option of options) {
      const element = document.createElement("option");
      element.value = option.value;
      element.textContent = option.label;
      select.append(element);
    }
    if (defaultValue) select.value = defaultValue;
  }

  function initializeSummary() {
    const quality = state.report.data_quality;
    byId("summary-rows").textContent = Number(quality.row_count).toLocaleString();
    byId("summary-fields").textContent = state.fields.length.toLocaleString();
    byId("summary-missing").textContent =
      `${Number(quality.missing_value_count || 0).toLocaleString()} missing joined values`;
    const date = new Date(state.report.generated_at);
    byId("summary-date").textContent = Number.isNaN(date.valueOf())
      ? "date unavailable"
      : new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
    byId("studio-summary").hidden = false;
  }

  function initializeControls() {
    const variableOptions = state.numericFields.map((field) => ({ value: field, label: field }));
    for (const [id, defaultField] of [
      ["x-variable", state.numericFields[0]],
      ["y-variable", state.numericFields[1] || state.numericFields[0]],
    ]) initializeSelect(id, variableOptions, defaultField);
    initializeSelect("colour-variable", [
      { value: "", label: "No colour grouping" },
      ...state.fields.map((field) => ({ value: field, label: field })),
    ], "");
    initializeSelect("size-variable", [{ value: "", label: "Same-size points" }, ...variableOptions], "");

    const rangeField = state.numericFields.find((field) => field.toLowerCase() === "year")
      || state.numericFields[0];
    const values = state.rows.map((row) => Number(row[rangeField])).filter(Number.isFinite);
    if (values.length) {
      state.numericRange = { field: rangeField, min: Math.min(...values), max: Math.max(...values) };
      for (const [id, value] of [["range-min", state.numericRange.min], ["range-max", state.numericRange.max]]) {
        const slider = byId(id);
        slider.min = String(state.numericRange.min);
        slider.max = String(state.numericRange.max);
        slider.step = "any";
        slider.value = String(value);
        slider.setAttribute("aria-label", `${id === "range-min" ? "Minimum" : "Maximum"} ${rangeField}`);
      }
      updateRangeLabel();
    } else {
      byId("range-min").disabled = true;
      byId("range-max").disabled = true;
      byId("range-label").textContent = "no numeric range available";
    }
    byId("explorer").hidden = false;
    byId("matrix-panel").hidden = false;
    byId("presentation").hidden = false;
    byId("results-panel").hidden = false;
  }

  function updateRangeLabel() {
    if (!state.numericRange) return;
    const minimum = Number(byId("range-min").value);
    const maximum = Number(byId("range-max").value);
    byId("range-min-value").textContent = formatNumber(minimum, 1);
    byId("range-max-value").textContent = formatNumber(maximum, 1);
    byId("range-label").textContent = `${state.numericRange.field} from ${formatNumber(minimum, 1)} to ${formatNumber(maximum, 1)}`;
  }

  function visibleRows() {
    const minimum = state.numericRange ? Number(byId("range-min").value) : -Infinity;
    const maximum = state.numericRange ? Number(byId("range-max").value) : Infinity;
    const search = byId("row-search").value.trim().toLowerCase();
    const rangeField = state.numericRange?.field;
    return state.rows.filter((row) => {
      if (rangeField && (!numeric(row[rangeField]) || Number(row[rangeField]) < minimum || Number(row[rangeField]) > maximum)) {
        return false;
      }
      return !search || Object.values(row).some((value) => String(value).toLowerCase().includes(search));
    });
  }

  function scale(value, minimum, maximum, start, end) {
    if (minimum === maximum) return (start + end) / 2;
    return start + ((value - minimum) / (maximum - minimum)) * (end - start);
  }

  function colourFor(value, variable, categories, numericColour, minimum, maximum) {
    if (!variable) return COLORS[0];
    if (value === "") return "#879397";
    if (!numericColour) return COLORS[categories.indexOf(value) % COLORS.length];
    const ratio = maximum === minimum ? 0.5 : (Number(value) - minimum) / (maximum - minimum);
    const red = Math.round(40 + ratio * 170);
    const green = Math.round(113 - ratio * 32);
    const blue = Math.round(129 - ratio * 72);
    return `rgb(${red},${green},${blue})`;
  }

  function renderChart(rows) {
    const xField = byId("x-variable").value;
    const yField = byId("y-variable").value;
    const colourField = byId("colour-variable").value;
    const sizeField = byId("size-variable").value;
    const valid = rows.filter((row) => numeric(row[xField]) && numeric(row[yField]));
    const svgWidth = 840;
    const svgHeight = 500;
    const margin = { top: 28, right: 34, bottom: 76, left: 82 };
    const chartWidth = svgWidth - margin.left - margin.right;
    const chartHeight = svgHeight - margin.top - margin.bottom;
    const xValues = valid.map((row) => Number(row[xField]));
    const yValues = valid.map((row) => Number(row[yField]));
    const xMin = xValues.length ? Math.min(...xValues) : 0;
    const xMax = xValues.length ? Math.max(...xValues) : 1;
    const yMin = yValues.length ? Math.min(...yValues) : 0;
    const yMax = yValues.length ? Math.max(...yValues) : 1;
    const xPad = (xMax - xMin || 1) * 0.04;
    const yPad = (yMax - yMin || 1) * 0.04;
    const plotXMin = xMin - xPad;
    const plotXMax = xMax + xPad;
    const plotYMin = yMin - yPad;
    const plotYMax = yMax + yPad;
    const xTicks = Array.from({ length: 5 }, (_, index) => plotXMin + ((plotXMax - plotXMin) * index) / 4);
    const yTicks = Array.from({ length: 5 }, (_, index) => plotYMin + ((plotYMax - plotYMin) * index) / 4);
    const averageX = xValues.length ? xValues.reduce((sum, value) => sum + value, 0) / xValues.length : 0;
    const averageY = yValues.length ? yValues.reduce((sum, value) => sum + value, 0) / yValues.length : 0;
    const colorValues = colourField ? valid.map((row) => row[colourField]) : [];
    const colorCategories = [...new Set(colorValues)].sort((left, right) => String(left).localeCompare(String(right), undefined, { numeric: true }));
    const colorNumbers = colorValues.map(Number).filter(Number.isFinite);
    const numericColour = Boolean(colourField)
      && colorValues.length > 0
      && colorValues.every((value) => numeric(value))
      && colorCategories.length > 8;
    const categoricalColour = colourField && !numericColour;
    const colorMinimum = colorNumbers.length ? Math.min(...colorNumbers) : 0;
    const colorMaximum = colorNumbers.length ? Math.max(...colorNumbers) : 0;
    const sizeValues = sizeField
      ? valid.map((row) => Number(row[sizeField])).filter(Number.isFinite)
      : [];
    const sizeMinimum = sizeValues.length ? Math.min(...sizeValues) : 0;
    const sizeMaximum = sizeValues.length ? Math.max(...sizeValues) : 0;
    const circles = valid.map((row) => {
      const x = scale(Number(row[xField]), plotXMin, plotXMax, margin.left, margin.left + chartWidth);
      const y = scale(Number(row[yField]), plotYMin, plotYMax, margin.top + chartHeight, margin.top);
      let radius = 5;
      if (sizeField && numeric(row[sizeField]) && sizeValues.length) {
        radius = scale(Number(row[sizeField]), sizeMinimum, sizeMaximum, 3.5, 9);
      }
      return `<circle class="studio-dot" cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="${radius.toFixed(2)}" fill="${colourFor(row[colourField], colourField, colorCategories, numericColour, colorMinimum, colorMaximum)}" fill-opacity="0.76"><title>${escapeHtml(`${xField}: ${row[xField]}; ${yField}: ${row[yField]}${colourField ? `; ${colourField}: ${row[colourField]}` : ""}${sizeField ? `; ${sizeField}: ${row[sizeField]}` : ""}`)}</title></circle>`;
    }).join("");
    const horizontalGrid = yTicks.map((tick) => {
      const y = scale(tick, plotYMin, plotYMax, margin.top + chartHeight, margin.top);
      return `<line class="studio-grid" x1="${margin.left}" x2="${margin.left + chartWidth}" y1="${y}" y2="${y}"/><text class="studio-tick" x="${margin.left - 10}" y="${y + 4}" text-anchor="end">${escapeHtml(formatNumber(tick, 2))}</text>`;
    }).join("");
    const verticalGrid = xTicks.map((tick) => {
      const x = scale(tick, plotXMin, plotXMax, margin.left, margin.left + chartWidth);
      return `<line class="studio-grid" x1="${x}" x2="${x}" y1="${margin.top}" y2="${margin.top + chartHeight}"/><text class="studio-tick" x="${x}" y="${margin.top + chartHeight + 22}" text-anchor="middle">${escapeHtml(formatNumber(tick, 2))}</text>`;
    }).join("");
    const averageVertical = scale(averageX, plotXMin, plotXMax, margin.left, margin.left + chartWidth);
    const averageHorizontal = scale(averageY, plotYMin, plotYMax, margin.top + chartHeight, margin.top);
    const svg = `<svg viewBox="0 0 ${svgWidth} ${svgHeight}" role="img" aria-labelledby="plot-title plot-description"><title id="plot-title">Scatterplot of ${escapeHtml(xField)} by ${escapeHtml(yField)}</title><desc id="plot-description">${valid.length} observations shown. Horizontal axis ${escapeHtml(xField)}, vertical axis ${escapeHtml(yField)}.${colourField ? ` Colour represents ${escapeHtml(colourField)}.` : ""}${sizeField ? ` Point size represents ${escapeHtml(sizeField)}.` : ""} The table below lists the underlying values.</desc>${horizontalGrid}${verticalGrid}<line class="studio-average" x1="${averageVertical}" x2="${averageVertical}" y1="${margin.top}" y2="${margin.top + chartHeight}"/><line class="studio-average" x1="${margin.left}" x2="${margin.left + chartWidth}" y1="${averageHorizontal}" y2="${averageHorizontal}"/><line class="studio-axis" x1="${margin.left}" x2="${margin.left + chartWidth}" y1="${margin.top + chartHeight}" y2="${margin.top + chartHeight}"/><line class="studio-axis" x1="${margin.left}" x2="${margin.left}" y1="${margin.top}" y2="${margin.top + chartHeight}"/>${circles}<text class="studio-axis-label" x="${margin.left + chartWidth / 2}" y="${svgHeight - 18}" text-anchor="middle">${escapeHtml(xField)}</text><text class="studio-axis-label" transform="translate(22 ${margin.top + chartHeight / 2}) rotate(-90)" text-anchor="middle">${escapeHtml(yField)}</text></svg>`;
    byId("scatterplot").innerHTML = svg;
    byId("chart-caption").textContent = `${valid.length.toLocaleString()} of ${rows.length.toLocaleString()} visible rows have numeric values for both axes.`;

    const legend = byId("chart-legend");
    legend.replaceChildren();
    if (colourField) {
      if (categoricalColour) {
        colorCategories.forEach((value, index) => {
          const item = document.createElement("span");
          item.className = "studio-legend-item";
          item.innerHTML = `<span class="studio-swatch" style="background:${COLORS[index % COLORS.length]}"></span>${escapeHtml(value)}`;
          legend.append(item);
        });
      } else if (numericColour && colorNumbers.length) {
        const item = document.createElement("span");
        item.className = "studio-legend-item";
        item.textContent = `${colourField}: ${formatNumber(Math.min(...colorNumbers), 2)} (blue) → ${formatNumber(Math.max(...colorNumbers), 2)} (orange)`;
        legend.append(item);
      } else if (colorCategories.length > 8) {
        const item = document.createElement("span");
        item.className = "studio-legend-item";
        item.textContent = `${colourField}: many groups; colours repeat`;
        legend.append(item);
      }
    }
    if (sizeField) {
      const item = document.createElement("span");
      item.className = "studio-legend-item";
      item.textContent = `Point size represents ${sizeField}`;
      legend.append(item);
    }
  }

  function renderTable(rows) {
    state.filtered = rows;
    const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
    state.page = Math.min(state.page, pages - 1);
    const start = state.page * PAGE_SIZE;
    const pageRows = rows.slice(start, start + PAGE_SIZE);
    const table = byId("data-table");
    const header = table.querySelector("thead");
    const body = table.querySelector("tbody");
    header.innerHTML = `<tr>${state.fields.map((field) => `<th scope="col">${escapeHtml(field)}</th>`).join("")}</tr>`;
    body.innerHTML = pageRows.map((row) =>
      `<tr>${state.fields.map((field) => `<td>${escapeHtml(row[field])}</td>`).join("")}</tr>`,
    ).join("");
    byId("table-count").textContent = `${rows.length.toLocaleString()} matching observations; showing ${rows.length ? (start + 1).toLocaleString() : 0}–${Math.min(start + PAGE_SIZE, rows.length).toLocaleString()}.`;
    byId("page-label").textContent = `Page ${state.page + 1} of ${pages}`;
    byId("page-previous").disabled = state.page === 0;
    byId("page-next").disabled = state.page >= pages - 1;
  }

  function renderMatrix() {
    const availableCorrelations = state.report.correlations.filter((item) =>
      item.method === "pearson"
        && state.numericFields.includes(item.x)
        && state.numericFields.includes(item.y));
    const years = [...new Set(availableCorrelations.map((item) => item.group))]
      .filter((year) => year !== undefined)
      .sort((left, right) => Number(left) - Number(right));
    if (years.length) {
      const currentYear = byId("correlation-year").value;
      initializeSelect(
        "correlation-year",
        years.map((year) => ({ value: year, label: year })),
        years.includes(currentYear) ? currentYear : years[years.length - 1],
      );
      byId("correlation-year").onchange = () => {
        renderMatrix();
        renderResults();
        renderSlides();
      };
    } else {
      byId("correlation-year").replaceChildren();
    }
    const selectedYear = years.length ? byId("correlation-year").value : null;
    const selectedCorrelations = availableCorrelations.filter((item) =>
      selectedYear === null || item.group === selectedYear);
    const variables = [...new Set(
      selectedCorrelations.flatMap((item) => [item.x, item.y]),
    )];
    if (!variables.length) {
      byId("correlation-matrix").textContent = "No Pearson correlations are available in this report.";
      return;
    }
    const matrix = new Map();
    for (const item of selectedCorrelations) {
      matrix.set(`${item.x}\u0000${item.y}`, item.estimate);
      matrix.set(`${item.y}\u0000${item.x}`, item.estimate);
    }
    const header = `<tr><th scope="col">Variable</th>${variables.map((name) => `<th scope="col">${escapeHtml(name)}</th>`).join("")}</tr>`;
    const body = variables.map((row) => `<tr><th scope="row">${escapeHtml(row)}</th>${variables.map((column) => {
      if (row === column) return "<td><span aria-label=\"same variable\">—</span></td>";
      const value = matrix.get(`${row}\u0000${column}`);
      if (!Number.isFinite(value)) return "<td class=\"studio-matrix-empty\" aria-label=\"not tested\">·</td>";
      const magnitude = Math.abs(value);
      const color = value >= 0 ? `rgba(39,107,120,${0.12 + magnitude * 0.53})` : `rgba(197,107,66,${0.12 + magnitude * 0.53})`;
      return `<td><button class="studio-matrix-button" type="button" style="background:${color}" data-x="${escapeHtml(row)}" data-y="${escapeHtml(column)}" aria-label="${escapeHtml(row)} and ${escapeHtml(column)}: Pearson correlation ${formatNumber(value, 3)}; select to plot these variables">${formatNumber(value, 2)}</button></td>`;
    }).join("")}</tr>`).join("");
    byId("correlation-matrix").innerHTML = `<table><caption>Pearson correlation matrix${selectedYear ? ` for ${escapeHtml(selectedYear)}` : ""}; select a value to plot the pair.</caption><thead>${header}</thead><tbody>${body}</tbody></table>`;
    byId("correlation-matrix").querySelectorAll(".studio-matrix-button").forEach((button) => {
      button.addEventListener("click", () => {
        byId("x-variable").value = button.dataset.x;
        byId("y-variable").value = button.dataset.y;
        render();
        byId("explorer-heading").scrollIntoView({ behavior: "auto", block: "start" });
      });
    });
  }

  function makeSlides() {
    const selectedYear = byId("correlation-year").value;
    const yearCorrelations = state.report.correlations.filter((item) =>
      !item.group_by || item.group === selectedYear);
    const strongest = [...yearCorrelations]
      .filter((item) => item.method === "pearson")
      .sort((left, right) => Math.abs(right.estimate) - Math.abs(left.estimate))[0];
    const estimate = state.report.causal_estimates[0];
    const topPair = strongest
      ? `${strongest.x} and ${strongest.y}`
      : "the selected measures";
    const slides = [
      {
        title: "Begin with a small, honest map.",
        body: `This report joins ${Number(state.report.data_quality.row_count).toLocaleString()} country-year observations from ${state.report.sources.length} official Eurostat and World Bank sources. It also carries a warning worth keeping in view: ${state.report.project.status}. These are aggregated national statistics, not individual company records.`,
        highlight: "A useful story starts by saying what the data are.",
      },
      {
        title: "Choose two things to look at.",
        body: `The explorer lets you put one measurement on each axis, colour by a third, and size points by a fourth. A line through the averages helps orient the eye. Every mark is a row in the table; filters change the view, not the underlying research report.`,
        highlight: `${state.fields.length} published fields · ${Number(state.report.data_quality.row_count).toLocaleString()} rows`,
      },
      {
        title: "A relationship is an invitation, not an ending.",
        body: strongest
          ? `For ${strongest.group_by ? ` ${strongest.group_by}=${strongest.group}` : "the analyzed observations"}, the largest absolute Pearson association shown is between ${topPair}: r = ${formatNumber(strongest.estimate)} (${strongest.p_adjusted < state.report.settings.fdr_alpha ? "passes" : "does not pass"} the configured false-discovery threshold after correction). This is a country-level exploratory pattern, not evidence about individual firms or a causal discovery.`
          : `The report has no Pearson associations to summarize. That absence tells us about this configured analysis, not every possible relationship.`,
        highlight: "Correlation cannot tell us why two measurements move together.",
      },
      {
        title: "Adjustment adds structure, not certainty.",
        body: estimate
          ? `The predeclared model adjusts ${estimate.treatment} → ${estimate.outcome} for ${estimate.covariates.join(", ") || "no covariates"}. Its estimate is ${formatNumber(estimate.estimate)} (${Math.round(state.report.settings.confidence * 100)}% HC3 interval ${formatNumber(estimate.ci_low_hc3)} to ${formatNumber(estimate.ci_high_hc3)}). That number becomes causal only if the stated design assumptions hold; regression cannot verify them for us.`
          : "No predeclared observational estimate is configured. That is a sensible choice when a defensible design has not yet been specified.",
        highlight: "A model can adjust for measured variables—not for what was never measured.",
      },
      {
        title: "The next chapter belongs to replication.",
        body: `Before a result becomes a claim, check how the data were collected, whether the measures mean what we think they mean, and whether the pattern survives independent data and alternative choices. Null results belong in the story too. The full report preserves uncertainty, source citations, assumptions, and the analysis fingerprint.`,
        highlight: "Curiosity opens the door. Reproducibility keeps it open.",
      },
    ];
    return slides;
  }

  function renderSlides() {
    const slides = makeSlides();
    state.slide = Math.max(0, Math.min(state.slide, slides.length - 1));
    const slide = slides[state.slide];
    byId("slide-kicker").textContent = `FIELD NOTES / ${String(state.slide + 1).padStart(2, "0")}`;
    byId("slide-counter").textContent = `${state.slide + 1} / ${slides.length}`;
    byId("slide-content").innerHTML = `<h3 id="active-slide-title" tabindex="-1">${escapeHtml(slide.title)}</h3><p>${escapeHtml(slide.body)}</p><span class="studio-slide-highlight">${escapeHtml(slide.highlight)}</span>`;
    byId("slide-previous").disabled = state.slide === 0;
    byId("slide-next").disabled = state.slide === slides.length - 1;
    const dots = byId("slide-dots");
    dots.replaceChildren();
    slides.forEach((item, index) => {
      const dot = document.createElement("button");
      dot.type = "button";
      dot.setAttribute("aria-label", `Go to slide ${index + 1}: ${item.title}`);
      dot.setAttribute("aria-current", index === state.slide ? "step" : "false");
      dot.addEventListener("click", () => {
        state.slide = index;
        renderSlides();
      });
      dots.append(dot);
    });
  }

  function renderResults() {
    const cards = [];
    for (const result of state.report.causal_estimates) {
      cards.push(`<article class="studio-result-card"><h4>${escapeHtml(result.id)}</h4><p><strong>${escapeHtml(result.treatment)} → ${escapeHtml(result.outcome)}</strong></p><span class="studio-result-estimate">${formatNumber(result.estimate)} <span class="studio-caption">(${Math.round(state.report.settings.confidence * 100)}% interval ${formatNumber(result.ci_low_hc3)}–${formatNumber(result.ci_high_hc3)})</span></span><p>${Number(result.n).toLocaleString()} complete rows; BH-adjusted p = ${Number(result.p_adjusted).toExponential(2)}.</p><p>${escapeHtml(result.interpretation)}</p><p>Adjustment set: ${escapeHtml(result.covariates.join(", ") || "none declared")}.</p></article>`);
    }
    for (const result of [...state.report.correlations]
      .filter((item) => !item.group_by || item.group === byId("correlation-year").value)
      .filter((item) => state.numericFields.includes(item.x) && state.numericFields.includes(item.y))
      .sort((a, b) => a.p_adjusted - b.p_adjusted)
      .slice(0, 4)) {
      cards.push(`<article class="studio-result-card"><h4>Exploratory ${escapeHtml(result.method)} association</h4><p><strong>${escapeHtml(result.x)} ↔ ${escapeHtml(result.y)}</strong></p><span class="studio-result-estimate">r = ${formatNumber(result.estimate)} <span class="studio-caption">(${Math.round(state.report.settings.confidence * 100)}% interval ${formatNumber(result.ci_low)}–${formatNumber(result.ci_high)})</span></span><p>${Number(result.n).toLocaleString()} complete rows; BH-adjusted p = ${Number(result.p_adjusted).toExponential(2)}.</p><button class="studio-button studio-association" type="button" data-x="${escapeHtml(result.x)}" data-y="${escapeHtml(result.y)}">Plot this pair</button><p>Co-movement is not evidence that either measurement causes the other.</p></article>`);
    }
    byId("result-cards").innerHTML = cards.length ? cards.join("") : "<p>No estimates are available in this report.</p>";
    byId("result-cards").querySelectorAll(".studio-association").forEach((button) => {
      button.addEventListener("click", () => {
        byId("x-variable").value = button.dataset.x;
        byId("y-variable").value = button.dataset.y;
        render();
        byId("explorer-heading").scrollIntoView({ behavior: "auto", block: "start" });
      });
    });
  }

  function renderProvenance() {
    const sources = state.report.sources;
    byId("source-list").innerHTML = `<div class="studio-table-wrap"><table><caption>Sources used in this run</caption><thead><tr><th scope="col">Source</th><th scope="col">Rows supplied</th><th scope="col">Unmatched by join</th><th scope="col">License</th><th scope="col">Citation</th></tr></thead><tbody>${sources.map((source) => `<tr><th scope="row">${escapeHtml(source.id)}</th><td>${Number(source.row_count).toLocaleString()}</td><td>${Number(state.report.data_quality.unmatched_rows_by_source[source.id] || 0).toLocaleString()}</td><td>${escapeHtml(source.license)}</td><td>${escapeHtml(source.citation)}</td></tr>`).join("")}</tbody></table></div>`;
    const snapshot = state.report.source_snapshot;
    const freshness = snapshot?.refresh_state === "stale_verified_snapshot"
      ? `STALE DATA WARNING: the API refresh failed. This report uses the last hash-verified official snapshot from ${snapshot.retrieved_at_utc}. `
      : `Official data snapshot refreshed ${snapshot?.retrieved_at_utc || "date unavailable"} (${snapshot?.refresh_state || "status unavailable"}). `;
    byId("provenance-summary").textContent = `${freshness}Plan SHA-256: ${state.report.provenance.plan_sha256}. Joined-data SHA-256: ${state.report.provenance.joined_data_sha256}. Software ${state.report.provenance.software_version}; Python ${state.report.provenance.python_version}; random seed ${state.report.settings.random_seed}.`;
  }

  function render() {
    updateRangeLabel();
    const rows = visibleRows();
    renderChart(rows);
    renderTable(rows);
  }

  function downloadFilteredCsv() {
    const escapeCsv = (value) => `"${String(value).replace(/"/g, '""')}"`;
    const content = [
      state.fields.map(escapeCsv).join(","),
      ...state.filtered.map((row) => state.fields.map((field) => escapeCsv(row[field])).join(",")),
    ].join("\r\n");
    const url = URL.createObjectURL(new Blob([content], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "research-studio-filtered-view.csv";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function bindEvents() {
    for (const id of ["x-variable", "y-variable", "colour-variable", "size-variable"]) {
      byId(id).addEventListener("change", render);
    }
    byId("range-min").addEventListener("input", () => {
      if (Number(byId("range-min").value) > Number(byId("range-max").value)) {
        byId("range-max").value = byId("range-min").value;
      }
      state.page = 0;
      render();
    });
    byId("range-max").addEventListener("input", () => {
      if (Number(byId("range-max").value) < Number(byId("range-min").value)) {
        byId("range-min").value = byId("range-max").value;
      }
      state.page = 0;
      render();
    });
    byId("row-search").addEventListener("input", () => {
      state.page = 0;
      render();
    });
    byId("page-previous").addEventListener("click", () => {
      state.page = Math.max(0, state.page - 1);
      render();
    });
    byId("page-next").addEventListener("click", () => {
      state.page += 1;
      render();
    });
    byId("download-view").addEventListener("click", downloadFilteredCsv);
    byId("slide-previous").addEventListener("click", () => {
      state.slide -= 1;
      renderSlides();
      byId("active-slide-title").focus();
    });
    byId("slide-next").addEventListener("click", () => {
      state.slide += 1;
      renderSlides();
      byId("active-slide-title").focus();
    });
    byId("presentation").addEventListener("keydown", (event) => {
      if (event.target !== byId("presentation") || !["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      state.slide += event.key === "ArrowRight" ? 1 : -1;
      renderSlides();
      byId("active-slide-title").focus();
    });
  }

  async function start() {
    const reportUrl = document.currentScript?.dataset.report || "../reports/latest.json";
    const report = await fetchJson(reportUrl);
    if (!report.viewer?.available || !Array.isArray(report.viewer.columns)) {
      throw new Error("The report has no public data export enabled. Review source redistribution rights and the viewer settings in the research plan.");
    }
    if (!Array.isArray(report.correlations) || !Array.isArray(report.causal_estimates)) {
      throw new Error("The analysis report is missing its expected results.");
    }
    const dataUrl = document.currentScript?.dataset.data || "../reports/latest-data.csv";
    const rawRows = parseCsv(await fetchText(dataUrl));
    const declaredColumns = report.viewer.columns;
    if (declaredColumns.some((column) => !Object.hasOwn(rawRows[0], column))) {
      throw new Error("The public data export does not match the report's declared viewer fields.");
    }
    state.report = report;
    state.rows = rawRows;
    state.fields = declaredColumns;
    if (state.fields.length < 2 || state.rows.some((row) => state.fields.some((field) => !(field in row)))) {
      throw new Error("The viewer needs at least two consistent fields in every observation.");
    }
    state.numericFields = state.fields.filter((field) =>
      state.rows.every((row) => row[field] === "" || numeric(row[field])));
    if (state.numericFields.length < 2) {
      throw new Error("The viewer needs at least two numeric fields for its scatterplot.");
    }
    initializeSummary();
    initializeControls();
    renderMatrix();
    renderSlides();
    renderResults();
    renderProvenance();
    bindEvents();
    render();
    setStatus(
      `${report.source_snapshot?.refresh_state === "stale_verified_snapshot" ? "STALE DATA WARNING: API refresh failed; showing the last hash-verified official data snapshot. " : ""}Research studio ready. ${state.rows.length.toLocaleString()} public rows loaded from the report's approved data export. ${report.project.status}`,
    );
  }

  start().catch((error) => {
    setStatus(`The interactive view could not be loaded: ${error.message}`, "error");
  });
})();
