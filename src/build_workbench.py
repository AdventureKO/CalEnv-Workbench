"""
CalEnv Workbench — Unified Editorial / Cartographic Web Application Builder
Compiles verified outputs from all 3 Environmental Engineering modules into a
single self-contained root `index.html` (ready for offline review & GitHub Pages):
  - Overview: Executive engineering synthesis & desktop model artifact links (.inp/.gpkg/.md)
  - 01 · Drinking Water & EPANET: CA SWRCB SAFER 2026 GIS + Blueprint EPANET 2.2 Lab
  - 02 · Air Quality & Meteorology: EPA AQS 2023-2025 NAAQS GIS + Wildfire/Inversion & ERA5 Lab
  - 03 · Stormwater & SWMM: Real-Time NOAA Atlas 14 TR-55 & Modified Puls LID Simulator
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DATA = ROOT / "outputs" / "data"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CalEnv Workbench — California Environmental Engineering &amp; GIS Atlas</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&family=Source+Serif+4:ital,opsz,wght@0,8..60,600;0,8..60,700;1,8..60,500&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    :root {
      --paper: #f4f1ea;
      --sheet: #fffdf9;
      --sheet-alt: #f9f6ef;
      --ink: #1a1d19;
      --ink-2: #4a4e46;
      --muted: #6f7369;
      --rule: #d4cec0;
      --rule-strong: #2b2f28;
      --pine: #1d5234;
      --pine-bg: #e7f1ea;
      --water: #155670;
      --water-bg: #e4f0f4;
      --terra: #b03a22;
      --terra-bg: #f9e8e3;
      --ochre: #a8640e;
      --ochre-bg: #faf0df;
      --serif: "Source Serif 4", Georgia, "Times New Roman", serif;
      --sans: "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: var(--sans);
      background: var(--paper);
      color: var(--ink);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    /* Architectural Top Spec Strip */
    .spec-strip {
      background: #1b221d;
      color: #d6d3c7;
      font-family: var(--mono);
      font-size: 0.72rem;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      padding: 7px 28px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 10px;
      border-bottom: 1px solid #0e120f;
    }

    /* Editorial Masthead (Title Block) */
    header.masthead {
      background: var(--sheet);
      border-bottom: 2px solid var(--rule-strong);
      padding: 24px 28px 0;
    }
    .masthead-inner {
      max-width: 1420px;
      margin: 0 auto;
    }
    .masthead-top {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      padding-bottom: 18px;
    }
    .masthead h1 {
      font-family: var(--serif);
      font-size: 2.15rem;
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.1;
      color: var(--ink);
    }
    .masthead .deck {
      font-size: 0.94rem;
      color: var(--ink-2);
      max-width: 780px;
      margin-top: 6px;
    }
    .author-stamp {
      font-family: var(--mono);
      font-size: 0.75rem;
      text-align: right;
      color: var(--ink-2);
      border-left: 2px solid var(--rule);
      padding-left: 14px;
      line-height: 1.55;
    }
    .author-stamp strong { color: var(--ink); display: block; }

    /* Minimal Architectural Tab Rail */
    nav.nav-rail {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      border-top: 1px solid var(--rule);
      margin-top: 4px;
    }
    .nav-tab {
      background: transparent;
      border: none;
      border-bottom: 3px solid transparent;
      padding: 12px 18px 10px;
      font-family: var(--sans);
      font-size: 0.88rem;
      font-weight: 600;
      color: var(--ink-2);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      transition: color 0.15s, border-color 0.15s, background 0.15s;
    }
    .nav-tab .num {
      font-family: var(--mono);
      font-size: 0.74rem;
      color: var(--muted);
    }
    .nav-tab:hover { color: var(--ink); background: var(--sheet-alt); }
    .nav-tab.active {
      color: var(--ink);
      border-bottom-color: var(--pine);
      background: var(--sheet-alt);
    }
    .nav-tab.active .num { color: var(--pine); font-weight: 600; }

    main {
      max-width: 1420px;
      margin: 0 auto;
      padding: 24px 28px 56px;
    }
    .view { display: none; }
    .view.active { display: block; }

    /* Editorial Metric Ledger Strip (No generic neon KPI boxes!) */
    .ledger {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      background: var(--sheet);
      border: 1px solid var(--rule);
      border-top: 2px solid var(--rule-strong);
      margin-bottom: 20px;
    }
    .ledger-cell {
      padding: 15px 18px;
      border-right: 1px solid var(--rule);
      border-bottom: 1px solid var(--rule);
    }
    .ledger-cell:last-child { border-right: none; }
    .ledger-k {
      font-family: var(--mono);
      font-size: 0.71rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted);
    }
    .ledger-v {
      font-family: var(--serif);
      font-size: 1.72rem;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      color: var(--ink);
      margin: 2px 0;
      line-height: 1.15;
    }
    .ledger-v.terra { color: var(--terra); }
    .ledger-v.water { color: var(--water); }
    .ledger-v.pine { color: var(--pine); }
    .ledger-v.ochre { color: var(--ochre); }
    .ledger-s { font-size: 0.79rem; color: var(--ink-2); }

    /* Paper Sheets */
    .sheet {
      background: var(--sheet);
      border: 1px solid var(--rule);
      padding: 18px 20px;
      margin-bottom: 20px;
    }
    .sheet-head {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 10px;
      padding-bottom: 10px;
      margin-bottom: 14px;
      border-bottom: 1px solid var(--rule);
    }
    .sheet-head h2 {
      font-family: var(--serif);
      font-size: 1.24rem;
      font-weight: 700;
      color: var(--ink);
    }
    .sheet-head .meta {
      font-family: var(--mono);
      font-size: 0.73rem;
      color: var(--muted);
      text-transform: uppercase;
    }
    .caption {
      font-size: 0.84rem;
      color: var(--ink-2);
      margin-bottom: 12px;
    }

    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin-bottom: 20px; }
    .grid-2 { display: grid; grid-template-columns: 1.4fr 1fr; gap: 20px; margin-bottom: 20px; }
    .grid-eq { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }
    .grid-sim { display: grid; grid-template-columns: 335px 1fr; gap: 20px; align-items: start; }
    @media (max-width: 1060px) {
      .grid-3, .grid-2, .grid-eq, .grid-sim { grid-template-columns: 1fr; }
      .author-stamp { text-align: left; border-left: none; padding-left: 0; }
    }

    /* Controls Toolbar */
    .toolbar {
      background: var(--sheet-alt);
      border: 1px solid var(--rule);
      padding: 12px 16px;
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: flex-end;
      justify-content: space-between;
      margin-bottom: 18px;
    }
    .toolbar-group { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; }
    .field { display: flex; flex-direction: column; gap: 4px; min-width: 165px; }
    .field label {
      font-family: var(--mono);
      font-size: 0.69rem;
      font-weight: 600;
      text-transform: uppercase;
      color: var(--muted);
      letter-spacing: 0.04em;
    }
    select, button.btn {
      font-family: var(--sans);
      font-size: 0.84rem;
      padding: 7px 11px;
      border: 1px solid #bfb8a8;
      background: #ffffff;
      color: var(--ink);
      border-radius: 2px;
    }
    select:focus { outline: 2px solid var(--water); outline-offset: -1px; }
    button.btn {
      cursor: pointer;
      font-weight: 600;
      transition: background 0.14s, border-color 0.14s;
    }
    button.btn:hover { background: #ede9df; border-color: var(--ink); }
    button.btn.primary { background: var(--pine); border-color: var(--pine); color: #fff; }
    button.btn.primary:hover { background: #143c25; }
    button.btn.seg.active { background: var(--ink); border-color: var(--ink); color: #fff; }

    /* Sub-switcher (for Water GIS vs EPANET) */
    .sub-tabs { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 16px; }
    .sub-tab {
      font-family: var(--mono);
      font-size: 0.77rem;
      font-weight: 600;
      padding: 7px 13px;
      border: 1px solid var(--rule);
      background: var(--sheet);
      color: var(--ink-2);
      cursor: pointer;
      border-radius: 2px;
    }
    .sub-tab.active { background: var(--water); border-color: var(--water); color: #fff; }

    /* Maps & Charts */
    .map-canvas {
      height: 500px;
      width: 100%;
      border: 1px solid var(--rule);
      background: #eae6dc;
    }
    .chart-wrap { position: relative; height: 290px; width: 100%; }
    .chart-wrap.sm { height: 240px; }
    .chart-wrap.lg { height: 325px; }

    /* Engineering Note Callout */
    .eng-note {
      background: var(--sheet-alt);
      border-left: 3px solid var(--water);
      border-top: 1px solid var(--rule);
      border-right: 1px solid var(--rule);
      border-bottom: 1px solid var(--rule);
      padding: 12px 15px;
      font-size: 0.84rem;
      color: var(--ink);
      margin-top: 14px;
    }
    .eng-note.terra { border-left-color: var(--terra); }
    .eng-note.pine { border-left-color: var(--pine); }

    /* Blueprint Schematic Canvas */
    .blueprint-box {
      background-color: #fbf9f2;
      background-image:
        linear-gradient(to right, rgba(21, 86, 112, 0.07) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(21, 86, 112, 0.07) 1px, transparent 1px);
      background-size: 28px 28px;
      border: 1px solid #bfb8a8;
      padding: 8px;
    }
    svg#epanet-svg { width: 100%; height: 420px; display: block; }
    .ep-node { cursor: pointer; }
    .ep-node:hover circle, .ep-node:hover rect, .ep-node:hover polygon { stroke: var(--terra); stroke-width: 3px; }
    .ep-node.selected circle, .ep-node.selected rect { stroke: var(--terra) !important; stroke-width: 3.5px !important; }

    /* Tables & Stamps */
    table.data-table { width: 100%; border-collapse: collapse; font-size: 0.83rem; }
    table.data-table th, table.data-table td {
      padding: 8px 10px;
      border-bottom: 1px solid var(--rule);
      text-align: left;
    }
    table.data-table th {
      font-family: var(--mono);
      font-size: 0.71rem;
      text-transform: uppercase;
      color: var(--muted);
      background: var(--sheet-alt);
    }
    table.data-table td.num { font-family: var(--mono); font-variant-numeric: tabular-nums; }

    .stamp {
      display: inline-block;
      font-family: var(--mono);
      font-size: 0.72rem;
      font-weight: 600;
      padding: 2px 8px;
      border: 1px solid currentColor;
      border-radius: 2px;
      text-transform: uppercase;
    }
    .stamp.pass { color: var(--pine); background: var(--pine-bg); }
    .stamp.fail { color: var(--terra); background: var(--terra-bg); }
    .stamp.warn { color: var(--ochre); background: var(--ochre-bg); }
    .stamp.info { color: var(--water); background: var(--water-bg); }

    .legend-inline {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      font-family: var(--mono);
      font-size: 0.74rem;
      color: var(--ink-2);
      margin-top: 10px;
    }
    .swatch { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; border: 1px solid rgba(0,0,0,0.3); }

    /* Stormwater Sidebar */
    .sim-panel {
      background: var(--sheet);
      border: 1px solid var(--rule);
      border-top: 2px solid var(--pine);
      padding: 16px 18px;
      position: sticky;
      top: 16px;
    }
    .sim-panel h3 {
      font-family: var(--mono);
      font-size: 0.75rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--pine);
      margin-bottom: 12px;
    }
    .slider-row { margin-bottom: 13px; }
    .slider-lbl { display: flex; justify-content: space-between; font-size: 0.82rem; font-weight: 600; margin-bottom: 4px; }
    .slider-val { font-family: var(--mono); color: var(--water); font-weight: 600; }
    input[type="range"] { width: 100%; accent-color: var(--pine); cursor: pointer; }
    .preset-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; margin-top: 14px; }

    /* Overview Domain Cards */
    .domain-card {
      background: var(--sheet);
      border: 1px solid var(--rule);
      border-top: 3px solid var(--dc, var(--pine));
      padding: 20px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 14px;
    }
    .domain-card .kicker {
      font-family: var(--mono);
      font-size: 0.72rem;
      text-transform: uppercase;
      color: var(--dc, var(--pine));
      font-weight: 600;
      letter-spacing: 0.05em;
    }
    .domain-card h3 {
      font-family: var(--serif);
      font-size: 1.32rem;
      margin: 4px 0 8px;
      line-height: 1.2;
    }
    .domain-card p { font-size: 0.86rem; color: var(--ink-2); }
    .domain-stats {
      border-top: 1px solid var(--rule);
      border-bottom: 1px solid var(--rule);
      padding: 10px 0;
      font-family: var(--mono);
      font-size: 0.77rem;
      color: var(--ink);
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    /* Published Technical Plates Grid */
    .plate-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
    }
    @media (max-width: 1060px) { .plate-grid { grid-template-columns: 1fr; } }
    .plate-card {
      display: block;
      text-decoration: none;
      color: inherit;
      border: 1px solid var(--rule);
      background: var(--sheet-alt);
      transition: border-color 0.15s, transform 0.15s;
    }
    .plate-card:hover { border-color: var(--rule-strong); transform: translateY(-2px); }
    .plate-card img {
      width: 100%;
      height: 190px;
      object-fit: contain;
      background: #ffffff;
      border-bottom: 1px solid var(--rule);
      display: block;
      padding: 6px;
    }
    .plate-cap {
      padding: 9px 11px;
      font-size: 0.79rem;
      color: var(--ink-2);
    }
    .plate-cap strong {
      display: block;
      font-family: var(--mono);
      font-size: 0.72rem;
      text-transform: uppercase;
      color: var(--ink);
      margin-bottom: 2px;
    }

    footer {
      border-top: 1px solid var(--rule);
      background: var(--sheet);
      padding: 18px 28px;
      font-family: var(--mono);
      font-size: 0.74rem;
      color: var(--muted);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 10px;
    }
  </style>
</head>
<body>
  <div class="spec-strip">
    <span>SHEET CALENV-2026 &middot; CALIFORNIA ENVIRONMENTAL ENGINEERING WORKBENCH</span>
    <span>CRS: EPSG:3310 (CA ALBERS) / EPSG:4326 &middot; ENGINES: EPA EPANET 2.2 &middot; EPA SWMM 5.2 &middot; EPA AQS &middot; NOAA ATLAS 14</span>
  </div>

  <header class="masthead">
    <div class="masthead-inner">
      <div class="masthead-top">
        <div>
          <h1>CalEnv Workbench</h1>
          <p class="deck">
            Unified California drinking water hydraulics, regulatory air quality compliance, and real-time urban stormwater LID hydrology — built from official CA SWRCB, U.S. EPA, NOAA Atlas 14, and ERA5 datasets.
          </p>
        </div>
        <div class="author-stamp">
          <strong>Afeef Ali</strong>
          B.S. Environmental Engineering, UC Davis<br />
          Davis, CA &middot; Dec 2026
        </div>
      </div>

      <nav class="nav-rail" aria-label="Workspace navigation">
        <button class="nav-tab active" data-view="view-overview" onclick="openView('view-overview', this)">
          <span class="num">00</span> Executive Brief &amp; Artifacts
        </button>
        <button class="nav-tab" data-view="view-water" onclick="openView('view-water', this)">
          <span class="num">01</span> Drinking Water &amp; EPANET
        </button>
        <button class="nav-tab" data-view="view-air" onclick="openView('view-air', this)">
          <span class="num">02</span> Air Quality &amp; Meteorology
        </button>
        <button class="nav-tab" data-view="view-storm" onclick="openView('view-storm', this)">
          <span class="num">03</span> Stormwater &amp; LID Simulator
        </button>
      </nav>
    </div>
  </header>

  <main>
    <!-- ==================== 00: OVERVIEW ==================== -->
    <section id="view-overview" class="view active">
      <div class="ledger">
        <div class="ledger-cell">
          <div class="ledger-k">CA Water Systems Audited</div>
          <div class="ledger-v water">3,179</div>
          <div class="ledger-s">SWRCB SAFER 2026 (422 Failing, 637 At-Risk)</div>
        </div>
        <div class="ledger-cell">
          <div class="ledger-k">EPA Air Site-Days Analyzed</div>
          <div class="ledger-v terra">365,437</div>
          <div class="ledger-s">2020 + 2023–25 CA PM2.5 &amp; 8-Hr Ozone</div>
        </div>
        <div class="ledger-cell">
          <div class="ledger-k">Gravity Network Modeled</div>
          <div class="ledger-v water">3,146.5 m</div>
          <div class="ledger-s">EPA EPANET 2.2 · 12/12 WHO Chlorine Pass</div>
        </div>
        <div class="ledger-cell">
          <div class="ledger-k">10-Yr Urban Flood Cut</div>
          <div class="ledger-v pine">&minus;88.1%</div>
          <div class="ledger-s">NOAA 14 UC Davis LID · 16.0 &rarr; 1.9 cfs</div>
        </div>
        <div class="ledger-cell">
          <div class="ledger-k">Desktop GIS &amp; EPA Exports</div>
          <div class="ledger-v">17 Files</div>
          <div class="ledger-s">ArcGIS .gpkg/.shp · EPANET &amp; SWMM .inp</div>
        </div>
      </div>

      <div class="grid-3">
        <article class="domain-card" style="--dc: var(--water);">
          <div>
            <div class="kicker">Module 01 &middot; Water Supply &amp; Compliance</div>
            <h3>Drinking Water Hydraulics &amp; CA SAFER GIS</h3>
            <p>
              Couples an EWB-inspired Andean gravity-fed community distribution network (EPA EPANET 2.2 / WNTR) with a statewide geospatial audit of California's 3,179 public water systems (SWRCB SAFER 2026).
            </p>
          </div>
          <div class="domain-stats">
            <span>&bull; Chlorination sweep: 1.10 mg/L &rarr; 0.27–0.62 mg/L</span>
            <span>&bull; SGMA overdraft risk: 56.3% vs 30.6% (p &lt; 1e-29)</span>
            <span>&bull; 273 / 422 failing systems within 10 km peer</span>
          </div>
          <button class="btn primary" style="background:var(--water); border-color:var(--water);" onclick="jumpTo('view-water')">Open Water &amp; EPANET Workspace &rarr;</button>
        </article>

        <article class="domain-card" style="--dc: var(--terra);">
          <div>
            <div class="kicker">Module 02 &middot; Atmospheric Science &amp; NAAQS</div>
            <h3>California Air Quality, Wildfire &amp; ERA5 Physics</h3>
            <p>
              Computes official 3-year EPA NAAQS Design Values (2023–2025) across 228 regulatory monitors, quantifies EPA's Feb 2024 9.0 &micro;g/m&sup3; PM2.5 rule flip, and couples UC Davis &amp; Fresno stations with ERA5 weather.
            </p>
          </div>
          <div class="domain-stats">
            <span>&bull; 9.0 &micro;g/m&sup3; rule flips +21 monitors (11 &rarr; 32)</span>
            <span>&bull; UC Davis O3: +0.73 ppb/&deg;C (&rho;=0.534, p&lt;1e-54)</span>
            <span>&bull; Fresno winter inversions: 6.7&times; calm PM2.5 jump</span>
          </div>
          <button class="btn primary" style="background:var(--terra); border-color:var(--terra);" onclick="jumpTo('view-air')">Open Air Quality &amp; Meteorology Workspace &rarr;</button>
        </article>

        <article class="domain-card" style="--dc: var(--pine);">
          <div>
            <div class="kicker">Module 03 &middot; Urban Hydrology &amp; Green Infrastructure</div>
            <h3>Real-Time Stormwater LID &amp; EPA SWMM Engine</h3>
            <p>
              Live 60 FPS hydrology calculator built on official NOAA Atlas 14 Vol. 6 precipitation quantiles for 4 California cities, solving NRCS TR-55 unit hydrographs and Modified Puls detention routing in real time.
            </p>
          </div>
          <div class="domain-stats">
            <span>&bull; UC Davis 10-yr storm (3.34 in): &minus;88.1% peak cut</span>
            <span>&bull; Annual capture: &minus;79.9% TSS (1,159 kg/yr)</span>
            <span>&bull; Green LID ($1.07M) beats grey vault ($1.11M)</span>
          </div>
          <button class="btn primary" onclick="jumpTo('view-storm')">Open Live Stormwater Simulator &rarr;</button>
        </article>
      </div>

      <div class="sheet">
        <div class="sheet-head">
          <h2>Reproducible Desktop Engineering Artifacts</h2>
          <span class="meta">Ready for EPA EPANET 2.2 &middot; EPA SWMM 5.2 &middot; ArcGIS Pro / QGIS</span>
        </div>
        <p class="caption">
          Every figure, simulation, and map in this workbench is generated from reproducible Python pipelines (<code>src/</code>) and exported into native desktop engineering file formats in the repository.
        </p>
        <table class="data-table">
          <thead>
            <tr><th>Artifact Path</th><th>Domain</th><th>Target Software</th><th>Engineering Contents</th></tr>
          </thead>
          <tbody>
            <tr>
              <td class="num"><a href="outputs/epanet/ewb_gravity_network.inp" style="color:var(--water); font-weight:600;">outputs/epanet/ewb_gravity_network.inp</a></td>
              <td>Water Supply</td>
              <td>EPA EPANET 2.2</td>
              <td>72-hr EPS gravity mains (3.15 km HDPE), PRV, inline chlorinator, 12 tap stands</td>
            </tr>
            <tr>
              <td class="num"><a href="outputs/swmm/ucdavis_lid_stormwater.inp" style="color:var(--pine); font-weight:600;">outputs/swmm/ucdavis_lid_stormwater.inp</a></td>
              <td>Stormwater</td>
              <td>EPA SWMM 5.2</td>
              <td>15-acre UC Davis infill site with BC Bioretention, PP Permeable Pavement &amp; NOAA 14 hyetograph</td>
            </tr>
            <tr>
              <td class="num"><a href="outputs/gis/ca_safer_2026_systems.gpkg" style="color:var(--water); font-weight:600;">outputs/gis/ca_safer_2026_systems.gpkg</a></td>
              <td>Drinking Water GIS</td>
              <td>ArcGIS Pro / QGIS</td>
              <td>3,179 CA public water systems (EPSG:3310) with MCL violations, CES, MHI, SGMA &amp; 25 km cluster counts</td>
            </tr>
            <tr>
              <td class="num"><a href="outputs/gis/ca_pm25_naaqs_2023_2025.gpkg" style="color:var(--terra); font-weight:600;">outputs/gis/ca_pm25_naaqs_2023_2025.gpkg</a></td>
              <td>Air Quality GIS</td>
              <td>ArcGIS Pro / QGIS</td>
              <td>98 PM2.5 monitors with 3-yr DVs, 2024 9.0 &micro;g/m&sup3; flip flags &amp; Exceptional Events counterfactuals</td>
            </tr>
            <tr>
              <td class="num"><a href="outputs/gis/ca_ozone_naaqs_2023_2025.gpkg" style="color:var(--terra); font-weight:600;">outputs/gis/ca_ozone_naaqs_2023_2025.gpkg</a></td>
              <td>Air Quality GIS</td>
              <td>ArcGIS Pro / QGIS</td>
              <td>130 CA 8-hour Ozone EPA monitors with 3-yr 4th-highest Design Values &amp; 70 ppb attainment status</td>
            </tr>
            <tr>
              <td class="num"><a href="docs/UC_Davis_LID_Design_Memo.md" style="color:var(--pine); font-weight:600;">docs/UC_Davis_LID_Design_Memo.md</a></td>
              <td>Design Basis</td>
              <td>Markdown / PDF</td>
              <td>Formal California MS4 Hydromodification &amp; CASQA WQDV technical memorandum with CapEx tradeoff</td>
            </tr>
            <tr>
              <td class="num"><a href="docs/TECHNICAL_METHODOLOGY.md" style="color:var(--ink); font-weight:600;">docs/TECHNICAL_METHODOLOGY.md</a></td>
              <td>Methodology</td>
              <td>Markdown / PDF</td>
              <td>Governing physics, regulatory thresholds, ArcGIS Pro drop-in checklist &amp; engineering design notes</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="sheet">
        <div class="sheet-head">
          <h2>Published Technical Plates (300 DPI)</h2>
          <span class="meta">Click Any Plate to Open Full-Resolution Figure</span>
        </div>
        <div class="plate-grid">
          <a class="plate-card" href="outputs/figures/ca_safer_spatial_map.png" target="_blank" rel="noopener">
            <img src="outputs/figures/ca_safer_spatial_map.png" alt="California SWRCB SAFER 2026 Spatial Map" loading="lazy" />
            <div class="plate-cap"><strong>Plate 01 &middot; CA SAFER Water Map</strong>3,179 geocoded utilities &amp; Central Valley hotspots</div>
          </a>
          <a class="plate-card" href="outputs/figures/epanet_network_chlorine_map.png" target="_blank" rel="noopener">
            <img src="outputs/figures/epanet_network_chlorine_map.png" alt="EPANET Gravity Network Chlorine Map" loading="lazy" />
            <div class="plate-cap"><strong>Plate 02 &middot; EPANET 2.2 Hydraulics</strong>1.10 mg/L chlorine sweep &amp; PRV pressure envelope</div>
          </a>
          <a class="plate-card" href="outputs/figures/ca_pm25_9ug_attainment_map.png" target="_blank" rel="noopener">
            <img src="outputs/figures/ca_pm25_9ug_attainment_map.png" alt="2024 EPA 9.0 PM2.5 Attainment Map" loading="lazy" />
            <div class="plate-cap"><strong>Plate 03 &middot; 2024 PM2.5 NAAQS Flip</strong>+21 newly nonattainment CA monitors (11 &rarr; 32)</div>
          </a>
          <a class="plate-card" href="outputs/figures/davis_meteorology_windrose_ozone.png" target="_blank" rel="noopener">
            <img src="outputs/figures/davis_meteorology_windrose_ozone.png" alt="UC Davis Meteorology Wind Rose and Ozone" loading="lazy" />
            <div class="plate-cap"><strong>Plate 04 &middot; Atmospheric Physics</strong>UC Davis +0.73 ppb/&deg;C O3 &amp; Fresno 6.7&times; trapping</div>
          </a>
          <a class="plate-card" href="outputs/figures/hydrograph_routing_comparison.png" target="_blank" rel="noopener">
            <img src="outputs/figures/hydrograph_routing_comparison.png" alt="Stormwater Hydrograph Routing Comparison" loading="lazy" />
            <div class="plate-cap"><strong>Plate 05 &middot; TR-55 &amp; Modified Puls</strong>UC Davis 10-yr (&minus;88.1%) &amp; 100-yr +20% AR</div>
          </a>
          <a class="plate-card" href="outputs/figures/lid_pollutant_cost_tradeoff.png" target="_blank" rel="noopener">
            <img src="outputs/figures/lid_pollutant_cost_tradeoff.png" alt="LID Pollutant Removal and Cost Tradeoff" loading="lazy" />
            <div class="plate-cap"><strong>Plate 06 &middot; LID Quality &amp; CapEx</strong>&minus;79.9% TSS removal &amp; $1.07M vs $1.11M grey vault</div>
          </a>
        </div>
      </div>
    </section>

    <!-- ==================== 01: DRINKING WATER & EPANET ==================== -->
    <section id="view-water" class="view">
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchWaterSub('w-gis', this)">A. California SWRCB SAFER 2026 GIS (3,179 Systems)</button>
        <button class="sub-tab" onclick="switchWaterSub('w-epanet', this)">B. EPA EPANET 2.2 Gravity Network &amp; Chlorination Blueprint</button>
      </div>

      <!-- SUB A: CA SAFER GIS -->
      <div id="w-gis">
        <div class="ledger" id="ca-ledger"></div>

        <div class="toolbar">
          <div class="toolbar-group">
            <div class="field">
              <label>County</label>
              <select id="f-county">
                <option value="ALL">All 58 CA Counties</option>
                <option value="YOLO">Yolo County (UC Davis)</option>
              </select>
            </div>
            <div class="field">
              <label>SAFER Status</label>
              <select id="f-status">
                <option value="ALL">Failing + At-Risk + Potentially At-Risk</option>
                <option value="Failing">Failing Only (422)</option>
                <option value="At-Risk">At-Risk Only (637)</option>
                <option value="Potentially At-Risk">Potentially At-Risk (473)</option>
              </select>
            </div>
            <div class="field">
              <label>Primary MCL Analyte</label>
              <select id="f-analyte">
                <option value="ALL">Any Contaminant</option>
                <option value="NITRATE">Nitrate (10 mg/L N)</option>
                <option value="ARSENIC">Arsenic (10 ppb)</option>
                <option value="1,2,3-TRICHLOROPROPANE">1,2,3-TCP (CA 5 ppt)</option>
                <option value="URANIUM">Combined Uranium</option>
                <option value="TTHM">TTHM (DBP 80 ppb)</option>
                <option value="HAA5">HAA5 (DBP 60 ppb)</option>
                <option value="FLUORIDE">Fluoride (CA 2.0 mg/L)</option>
              </select>
            </div>
            <div class="field">
              <label>SGMA Overdraft</label>
              <select id="f-sgma">
                <option value="ALL">All Groundwater Basins</option>
                <option value="OVERDRAFT">Critically Overdrafted Only</option>
              </select>
            </div>
          </div>
          <div class="toolbar-group">
            <button class="btn primary" style="background:var(--water); border-color:var(--water);" onclick="zoomYolo()">Yolo / UC Davis</button>
            <button class="btn" onclick="resetWaterFilters()">Reset CA</button>
          </div>
        </div>

        <div class="grid-2">
          <div class="sheet" style="margin-bottom:0;">
            <div class="sheet-head">
              <h2>California Drinking Water Compliance Atlas</h2>
              <span class="meta" id="w-map-count"></span>
            </div>
            <p class="caption">Geocoded CA SWRCB 2026 Risk Assessment (projected to EPSG:3310 for metric consolidation clustering). Click any marker for MCL violations, MHI, CalEnviroScreen &amp; nearby failing peers.</p>
            <div id="ca-map" class="map-canvas"></div>
            <div class="legend-inline">
              <span><i class="swatch" style="background:#b03a22"></i>Failing (422)</span>
              <span><i class="swatch" style="background:#c47514"></i>At-Risk (637)</span>
              <span><i class="swatch" style="background:#c9a62a"></i>Potentially At-Risk (473)</span>
              <span><i class="swatch" style="background:#1d5234"></i>Not At-Risk (Yolo context)</span>
            </div>
          </div>

          <div class="sheet" style="margin-bottom:0;">
            <div class="sheet-head">
              <h2>Primary MCL Violations &amp; EJ Proof</h2>
              <span class="meta">SDWA &middot; SciPy Mann-Whitney U</span>
            </div>
            <div class="chart-wrap"><canvas id="chart-analytes"></canvas></div>
            <div class="eng-note" id="ej-note"></div>
          </div>
        </div>

        <div class="grid-eq" style="margin-top:20px;">
          <div class="sheet" style="margin-bottom:0;">
            <div class="sheet-head">
              <h2>Top 10 Counties by Failing Systems</h2>
              <span class="meta">Terracotta = Central Valley (44.5% share)</span>
            </div>
            <div class="chart-wrap"><canvas id="chart-counties"></canvas></div>
          </div>

          <div class="sheet" style="margin-bottom:0;">
            <div class="sheet-head">
              <h2>Yolo County &amp; UC Davis Spotlight</h2>
              <span class="meta">21 Mapped Local Systems</span>
            </div>
            <div style="max-height:290px; overflow-y:auto;">
              <table class="data-table">
                <thead><tr><th>Water System</th><th>Status</th><th>Pop.</th><th>MCL / Notes</th><th>CES</th></tr></thead>
                <tbody id="yolo-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- SUB B: EPANET HYDRAULICS -->
      <div id="w-epanet" style="display:none;">
        <div class="ledger" id="ep-ledger"></div>

        <div class="toolbar">
          <div class="toolbar-group">
            <button class="btn seg active" onclick="setEpMode('chlorine', this)">Chlorine Residual (1.10 mg/L)</button>
            <button class="btn seg" onclick="setEpMode('pressure', this)">PRV Pressure Profile (psi)</button>
            <button class="btn seg" onclick="setEpMode('stress_loop', this)">Stress A: Looped Spine Break</button>
            <button class="btn seg" onclick="setEpMode('stress_dead', this)">Stress B: Dead-End Break</button>
          </div>
          <span class="stamp info" id="ep-sel-stamp">SELECTED: T12_DEADEND</span>
        </div>

        <div class="grid-2">
          <div class="sheet" style="margin-bottom:0;">
            <div class="sheet-head">
              <h2>Gravity-Fed Community Distribution Schematic</h2>
              <span class="meta">EPA EPANET 2.2 / WNTR &middot; HDPE C=140</span>
            </div>
            <p class="caption">EWB-style Andean hillside gravity system (58 m relief, 46.5 m&sup3; contact tank, PRV header, 12 tap stands). Click any node to inspect its 72-hour hydraulic &amp; water-quality curves.</p>
            <div class="blueprint-box">
              <svg id="epanet-svg" viewBox="-70 -20 990 790"></svg>
            </div>
            <div class="eng-note pine" id="ep-stress-note"></div>
          </div>

          <div class="sheet" style="margin-bottom:0;">
            <div class="sheet-head">
              <h2 id="ep-node-title">72-Hour Profile: T12_DEADEND</h2>
              <span class="meta" id="ep-node-meta"></span>
            </div>
            <div class="chart-wrap sm"><canvas id="chart-ep-node"></canvas></div>
            <div class="sheet-head" style="margin-top:16px;">
              <h2>Chlorination Dose Optimization</h2>
              <span class="meta">WHO Floor 0.20 vs DBP Risk &le; 0.80 mg/L</span>
            </div>
            <div class="chart-wrap sm"><canvas id="chart-ep-sweep"></canvas></div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== 02: AIR QUALITY & METEOROLOGY ==================== -->
    <section id="view-air" class="view">
      <div class="ledger" id="aq-ledger"></div>

      <div class="toolbar">
        <div class="toolbar-group">
          <button class="btn seg active" onclick="setAqMode('pm9', this)">2024 PM2.5 (9.0 &micro;g/m&sup3;)</button>
          <button class="btn seg" onclick="setAqMode('pm12', this)">Prior PM2.5 (12.0)</button>
          <button class="btn seg" onclick="setAqMode('flipped', this)">Newly Flipped (+21)</button>
          <button class="btn seg" onclick="setAqMode('ozone', this)">8-Hr Ozone (70 ppb)</button>
          <button class="btn seg" onclick="setAqMode('smoke2020', this)">2020 Megafire Peaks</button>
        </div>
        <span class="stamp warn" id="aq-map-count"></span>
      </div>

      <div class="grid-2">
        <div class="sheet" style="margin-bottom:0;">
          <div class="sheet-head">
            <h2 id="aq-map-title">California EPA Monitors — 2024 Annual PM2.5 NAAQS (9.0 &micro;g/m&sup3;)</h2>
            <span class="meta">40 CFR Part 50 App. N &amp; U</span>
          </div>
          <p class="caption">Official 3-Year Design Values (2023–2025) across complete California regulatory monitors. Click any site for Design Values, Exceptional Events counterfactual &amp; 2020 wildfire peak.</p>
          <div id="aq-map" class="map-canvas"></div>
          <div class="legend-inline" id="aq-legend"></div>
        </div>

        <div class="sheet" style="margin-bottom:0;">
          <div class="sheet-head">
            <h2>Top 10 Counties — 8-Hour Ozone DV</h2>
            <span class="meta">EPA NAAQS = 70 ppb</span>
          </div>
          <div class="chart-wrap"><canvas id="chart-o3-counties"></canvas></div>
          <div class="eng-note terra" id="aq-ee-note"></div>
        </div>
      </div>

      <div class="toolbar" style="margin-top:20px;">
        <div class="toolbar-group">
          <div class="field" style="min-width:250px;">
            <label>Regional Air Corridor Climatology</label>
            <select id="aq-region-sel" onchange="updateAqRegion()"></select>
          </div>
        </div>
        <span class="stamp info" id="aq-reg-stamp"></span>
      </div>

      <div class="grid-eq">
        <div class="sheet" style="margin-bottom:0;">
          <div class="sheet-head">
            <h2 id="aq-reg-title">Monthly PM2.5: 2020 Megafire vs. 2023–2025 Baseline</h2>
            <span class="meta">Summer Wildfire vs. Winter Inversion</span>
          </div>
          <div class="chart-wrap sm"><canvas id="chart-aq-region"></canvas></div>
        </div>

        <div class="sheet" style="margin-bottom:0;">
          <div class="sheet-head">
            <h2>UC Davis Campus: Photochemical O3 vs. Max Temp</h2>
            <span class="meta">Site 06-113-0004 &middot; ERA5 May–Oct</span>
          </div>
          <div class="chart-wrap sm"><canvas id="chart-davis-o3"></canvas></div>
        </div>
      </div>

      <div class="grid-eq" style="margin-top:20px;">
        <div class="sheet" style="margin-bottom:0;">
          <div class="sheet-head">
            <h2>UC Davis Warm-Season Dominant Wind Direction</h2>
            <span class="meta">Southerly Carquinez Delta Marine Inflow</span>
          </div>
          <div class="chart-wrap sm"><canvas id="chart-davis-wind"></canvas></div>
        </div>

        <div class="sheet" style="margin-bottom:0;">
          <div class="sheet-head">
            <h2>Atmospheric Physics &amp; ERA5 Summary</h2>
            <span class="meta">SciPy Non-Parametric &amp; OLS Verification</span>
          </div>
          <div id="atm-physics-notes"></div>
        </div>
      </div>
    </section>

    <!-- ==================== 03: STORMWATER & LID SIMULATOR ==================== -->
    <section id="view-storm" class="view">
      <div class="grid-sim">
        <aside class="sim-panel">
          <h3>Live Hydrology Parameters</h3>
          <div class="slider-row">
            <div class="slider-lbl"><span>California City (NOAA 14)</span></div>
            <select id="s-city">
              <option value="davis">UC Davis / Yolo County</option>
              <option value="sacramento">Sacramento</option>
              <option value="sanjose">San Jose (Bay Area)</option>
              <option value="losangeles">Los Angeles</option>
            </select>
          </div>
          <div class="slider-row">
            <div class="slider-lbl"><span>Return Period (24-Hr)</span><span class="slider-val" id="sv-rp">10-Yr</span></div>
            <select id="s-rp">
              <option value="2">2-Year Storm</option>
              <option value="5">5-Year Storm</option>
              <option value="10" selected>10-Year Design Storm</option>
              <option value="25">25-Year Storm</option>
              <option value="50">50-Year Storm</option>
              <option value="100">100-Year Flood Storm</option>
            </select>
          </div>
          <div class="slider-row">
            <div class="slider-lbl"><span>Atmospheric River Factor</span><span class="slider-val" id="sv-clim">1.00&times;</span></div>
            <input type="range" id="s-clim" min="1.0" max="1.35" step="0.05" value="1.0" />
          </div>
          <div class="slider-row">
            <div class="slider-lbl"><span>Watershed Area</span><span class="slider-val" id="sv-area">15 ac</span></div>
            <input type="range" id="s-area" min="5" max="50" step="1" value="15" />
          </div>
          <div class="slider-row">
            <div class="slider-lbl"><span>Hydrologic Soil Group</span></div>
            <select id="s-hsg">
              <option value="A">HSG A — Sand (1.20 in/hr)</option>
              <option value="B" selected>HSG B — Yolo Silt Loam (0.50 in/hr)</option>
              <option value="C">HSG C — Clay Loam (0.20 in/hr)</option>
              <option value="D">HSG D — Heavy Clay (0.08 in/hr)</option>
            </select>
          </div>
          <div class="slider-row">
            <div class="slider-lbl"><span>Urban Imperviousness</span><span class="slider-val" id="sv-imp">72%</span></div>
            <input type="range" id="s-imp" min="25" max="95" step="1" value="72" />
          </div>

          <hr style="border:none; border-top:1px solid var(--rule); margin:12px 0;" />
          <h3>Green Infrastructure (LID)</h3>
          <div class="slider-row">
            <div class="slider-lbl"><span>Bioretention (% of Imp.)</span><span class="slider-val" id="sv-bio">4.8%</span></div>
            <input type="range" id="s-bio" min="0.5" max="10.0" step="0.1" value="4.8" />
          </div>
          <div class="slider-row">
            <div class="slider-lbl"><span>Permeable Pavement</span><span class="slider-val" id="sv-pp">25%</span></div>
            <input type="range" id="s-pp" min="0" max="60" step="5" value="25" />
          </div>
          <div class="slider-row">
            <div class="slider-lbl"><span>Outlet Orifice Diameter</span><span class="slider-val" id="sv-orif">8.0 in</span></div>
            <input type="range" id="s-orif" min="4" max="18" step="0.5" value="8.0" />
          </div>

          <div class="preset-grid">
            <button class="btn" onclick="applyStormPreset('davis10')">UC Davis 10-Yr</button>
            <button class="btn" onclick="applyStormPreset('ar100')">100-Yr +20% AR</button>
            <button class="btn" onclick="applyStormPreset('unmit')">Minimal LID</button>
            <button class="btn" onclick="applyStormPreset('la25')">LA Clay 25-Yr</button>
          </div>
        </aside>

        <div>
          <div style="display:flex; flex-wrap:wrap; gap:10px; justify-content:space-between; align-items:center; margin-bottom:14px;">
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <span id="st-hydro-stamp" class="stamp pass">MS4 HYDROMOD: PASS</span>
              <span id="st-wqdv-stamp" class="stamp pass">85TH-PCT WQDV: PASS</span>
            </div>
            <span class="stamp info" id="st-storm-stamp"></span>
          </div>

          <div class="ledger" id="st-ledger"></div>

          <div class="sheet">
            <div class="sheet-head">
              <h2>Live Storm Hydrographs &amp; Modified Puls Routing</h2>
              <span class="meta">NRCS TR-55 SCS-CN + 484 UH &middot; dt = 6 min</span>
            </div>
            <div class="chart-wrap lg"><canvas id="chart-st-hydro"></canvas></div>
            <div class="eng-note pine" id="st-verdict"></div>
          </div>

          <div class="grid-eq">
            <div class="sheet" style="margin-bottom:0;">
              <div class="sheet-head">
                <h2>Bioretention Basin Stage</h2>
                <span class="meta">Emergency Weir Crest = 2.0 ft</span>
              </div>
              <div class="chart-wrap sm"><canvas id="chart-st-stage"></canvas></div>
            </div>

            <div class="sheet" style="margin-bottom:0;">
              <div class="sheet-head">
                <h2>Annual Pollutant Capture</h2>
                <span class="meta">Simple Method / CASQA BMPs</span>
              </div>
              <div class="chart-wrap sm"><canvas id="chart-st-poll"></canvas></div>
            </div>
          </div>

          <div class="sheet" style="margin-top:20px; margin-bottom:0;">
            <div class="sheet-head">
              <h2>Official NOAA Atlas 14 Volume 6 IDF Curves</h2>
              <span class="meta">5-Min through 24-Hr Intensity (Log Scale)</span>
            </div>
            <div class="chart-wrap sm"><canvas id="chart-st-idf"></canvas></div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <footer>
    <span>CALENV WORKBENCH &middot; AFEEF ALI (UC DAVIS ENVIRONMENTAL ENGINEERING)</span>
    <span>SOURCES: CA SWRCB SAFER 2026 &middot; U.S. EPA AIRDATA AQS &middot; NOAA ATLAS 14 VOL. 6 &middot; ERA5 REANALYSIS</span>
  </footer>

  <script>
    const WATER_CA = __WATER_CA_JSON__;
    const WATER_EP = __WATER_EP_JSON__;
    const AIR_DATA = __AIR_DATA_JSON__;
    const STORM_DATA = __STORM_DATA_JSON__;

    Chart.defaults.font.family = "'IBM Plex Sans', sans-serif";
    Chart.defaults.color = '#4a4e46';
    const GRID_COL = 'rgba(74, 78, 70, 0.14)';

    let waterInited = false, airInited = false, stormInited = false;
    let caMap = null, caLayer = null, aqMap = null, aqLayer = null;
    let epMode = 'chlorine', epSel = 'T12_DEADEND', epNodeChart = null;
    let aqMode = 'pm9', aqRegChart = null;
    let stHydro = null, stStage = null, stPoll = null, stIdf = null;

    function openView(viewId, tabBtn) {
      document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
      document.querySelectorAll('.nav-tab').forEach(b => b.classList.remove('active'));
      document.getElementById(viewId).classList.add('active');
      tabBtn.classList.add('active');

      if (viewId === 'view-water') {
        if (!waterInited) { initWater(); waterInited = true; }
        if (caMap) setTimeout(() => caMap.invalidateSize(), 80);
      } else if (viewId === 'view-air') {
        if (!airInited) { initAir(); airInited = true; }
        if (aqMap) setTimeout(() => aqMap.invalidateSize(), 80);
      } else if (viewId === 'view-storm') {
        if (!stormInited) { initStorm(); stormInited = true; }
      }
    }

    function jumpTo(viewId) {
      const btn = document.querySelector(`.nav-tab[data-view="${viewId}"]`);
      if (btn) openView(viewId, btn);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function switchWaterSub(subId, btn) {
      document.getElementById('w-gis').style.display = subId === 'w-gis' ? 'block' : 'none';
      document.getElementById('w-epanet').style.display = subId === 'w-epanet' ? 'block' : 'none';
      document.querySelectorAll('.sub-tab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      if (subId === 'w-gis' && caMap) setTimeout(() => caMap.invalidateSize(), 80);
      if (subId === 'w-epanet') { renderEpSvg(); renderEpNode(epSel); }
    }

    // ==================== MODULE 01: WATER & EPANET ====================
    function initWater() {
      const sc = WATER_CA.status_counts, sp = WATER_CA.status_population, ej = WATER_CA.ej_stats;
      document.getElementById('ca-ledger').innerHTML = [
        { k: 'Mapped CA Systems', v: WATER_CA.total_systems_mapped.toLocaleString(), s: 'SWRCB SAFER 2026 Risk File', cls: 'water' },
        { k: 'Failing Systems', v: sc['Failing'].toLocaleString(), s: `${sp['Failing'].toLocaleString()} Californians served`, cls: 'terra' },
        { k: 'At-Risk Systems', v: sc['At-Risk'].toLocaleString(), s: `${sp['At-Risk'].toLocaleString()} Californians at risk`, cls: 'ochre' },
        { k: 'Primary MCL Violations', v: WATER_CA.primary_mcl_violation_systems.toLocaleString(), s: 'Led by Nitrate (81) & Arsenic (73)', cls: 'terra' },
        { k: 'SGMA Overdraft Risk', v: `${ej.sgma_overdraft_highrisk_pct}%`, s: `vs ${ej.sgma_nonoverdraft_highrisk_pct}% non-overdraft (p < 1e-29)`, cls: 'pine' },
      ].map(x => `<div class="ledger-cell"><div class="ledger-k">${x.k}</div><div class="ledger-v ${x.cls}">${x.v}</div><div class="ledger-s">${x.s}</div></div>`).join('');

      const cSel = document.getElementById('f-county');
      WATER_CA.all_counties_list.forEach(c => {
        if (c === 'YOLO') return;
        const o = document.createElement('option');
        o.value = c; o.textContent = c.charAt(0) + c.slice(1).toLowerCase() + ' County';
        cSel.appendChild(o);
      });
      ['f-county', 'f-status', 'f-analyte', 'f-sgma'].forEach(id => document.getElementById(id).addEventListener('change', updateWaterMap));

      caMap = L.map('ca-map', { preferCanvas: true }).setView([37.2, -119.7], 6);
      L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; OpenStreetMap &copy; CARTO', maxZoom: 18
      }).addTo(caMap);
      caLayer = L.layerGroup().addTo(caMap);
      updateWaterMap();

      document.getElementById('ej-note').innerHTML = `
        <strong>Environmental Justice &amp; Consolidation Proof (SciPy):</strong>
        Failing/At-Risk communities bear a <strong>48% higher CalEnviroScreen burden</strong> (median <strong>${ej.ces_failing_atrisk_median}</strong> vs <strong>${ej.ces_not_atrisk_median}</strong>, Mann-Whitney <em>p</em> = ${ej.ces_p_value.toExponential(2)})
        and <strong>$${(ej.mhi_not_atrisk_median - ej.mhi_failing_atrisk_median).toLocaleString()} lower median income</strong> ($${ej.mhi_failing_atrisk_median.toLocaleString()} vs $${ej.mhi_not_atrisk_median.toLocaleString()}).
        Under EPSG:3310 metric clustering, <strong>${ej.failing_within_10km_of_peer} of ${sc['Failing']} failing systems (${(100*ej.failing_within_10km_of_peer/sc['Failing']).toFixed(1)}%)</strong> lie within 10 km of a failing peer (median spacing ${ej.median_dist_between_failing_km} km).
      `;

      const topA = WATER_CA.top_analytes.slice(0, 8);
      const pMap = { 'NITRATE': 'Nitrate', 'ARSENIC': 'Arsenic', '1,2,3-TRICHLOROPROPANE': '1,2,3-TCP', 'COMBINED URANIUM': 'Uranium', 'TTHM': 'TTHM (DBP)', 'TOTAL HALOACETIC ACIDS (HAA5)': 'HAA5 (DBP)', 'FLUORIDE': 'Fluoride', 'GROSS ALPHA PARTICLE ACTIVITY': 'Gross Alpha' };
      new Chart(document.getElementById('chart-analytes'), {
        type: 'bar',
        data: {
          labels: topA.map(x => pMap[x.analyte] || x.analyte),
          datasets: [{ data: topA.map(x => x.systems), backgroundColor: '#b03a22d9', borderColor: '#7c2514', borderWidth: 1 }]
        },
        options: {
          indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } },
          scales: { x: { grid: { color: GRID_COL } }, y: { grid: { display: false }, ticks: { color: '#1a1d19', font: { weight: 600 } } } }
        }
      });

      const topC = WATER_CA.top_counties.slice(0, 10);
      new Chart(document.getElementById('chart-counties'), {
        type: 'bar',
        data: {
          labels: topC.map(c => c.county.charAt(0) + c.county.slice(1).toLowerCase()),
          datasets: [
            { label: 'Failing', data: topC.map(c => c.failing_systems), backgroundColor: topC.map(c => c.in_central_valley ? '#b03a22e0' : '#6f7369cc') },
            { label: 'At-Risk', data: topC.map(c => c.at_risk_systems), backgroundColor: '#c47514aa' }
          ]
        },
        options: { responsive: true, maintainAspectRatio: false, scales: { x: { grid: { display: false } }, y: { grid: { color: GRID_COL } } } }
      });

      const stCls = s => s === 'Failing' ? 'fail' : s === 'At-Risk' ? 'warn' : s === 'Potentially At-Risk' ? 'info' : 'pass';
      document.getElementById('yolo-tbody').innerHTML = WATER_CA.yolo_spotlight
        .filter(r => r.status !== 'Not Assessed')
        .map(r => `<tr><td><strong>${r.name}</strong></td><td><span class="stamp ${stCls(r.status)}">${r.status}</span></td><td class="num">${r.pop.toLocaleString()}</td><td>${r.analytes}</td><td class="num">${r.ces_score ?? '—'}</td></tr>`).join('');

      // EPANET KPI ledger & sweep chart
      const ek = WATER_EP.kpis, dead = WATER_EP.stress_test.deadend_comparison;
      document.getElementById('ep-ledger').innerHTML = [
        { k: 'Gravity Mains (HDPE)', v: `${ek.total_pipe_length_m.toLocaleString()} m`, s: `${ek.tap_stand_count} tap stands (${ek.population_served} residents)`, cls: 'water' },
        { k: 'PRV Operating Pressure', v: `${ek.min_tap_pressure_psi}–${ek.max_tap_pressure_psi} psi`, s: `${ek.pressure_compliant_taps}/12 taps inside 20–80 psi`, cls: 'pine' },
        { k: 'Optimal Intake Chlorine', v: `${ek.selected_chlorine_dose_mg_l.toFixed(2)} mg/L`, s: `Taps: ${ek.min_tap_chlorine_mg_l}–${ek.max_tap_chlorine_mg_l} mg/L (12/12 WHO)`, cls: 'pine' },
        { k: 'Dead-End Water Age', v: `${ek.max_water_age_hr} hr`, s: 'Drives T12_DEADEND decay floor', cls: 'ochre' },
        { k: 'Looped vs Dead-End WSA', v: `${ek.stress_wsa_pct}% / ${dead.nodes['T12_DEADEND'].wsa_pct}%`, s: 'T12 local WSA under pipe isolation', cls: 'terra' },
      ].map(x => `<div class="ledger-cell"><div class="ledger-k">${x.k}</div><div class="ledger-v ${x.cls}">${x.v}</div><div class="ledger-s">${x.s}</div></div>`).join('');

      document.getElementById('ep-stress-note').innerHTML = `
        <strong>Resilience Finding (EPANET PDD):</strong>
        Closing central looped spine <code>P06_N_PLZ</code> under 1.6&times; drought demand sustains <strong>${WATER_EP.stress_test.system_wsa_pct}% WSA</strong> (min ${WATER_EP.stress_test.min_system_pressure_psi} psi).
        Isolating unlooped branch <code>P20_DEADEND</code> drops <strong>T12_DEADEND to 0% WSA</strong> (system WSA ${dead.system_wsa_pct}%), quantifying the case for looped mains.
      `;

      const sw = WATER_EP.chlorine_sweep;
      new Chart(document.getElementById('chart-ep-sweep'), {
        type: 'line',
        data: {
          labels: sw.map(s => s.dose_mg_l.toFixed(2)),
          datasets: [
            { label: 'Farthest Tap Min Cl2 (T12)', data: sw.map(s => s.deadend_min_cl_mg_l), borderColor: '#b03a22', backgroundColor: '#b03a22', borderWidth: 2.2, tension: 0.2 },
            { label: 'Nearest Tap Max Cl2 (T01)', data: sw.map(s => s.max_tap_cl_mg_l), borderColor: '#155670', backgroundColor: '#155670', borderWidth: 2.0, tension: 0.2 },
            { label: 'WHO Floor (0.20 mg/L)', data: sw.map(() => 0.20), borderColor: '#a8640e', borderDash: [5, 4], borderWidth: 1.5, pointRadius: 0 },
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { labels: { boxWidth: 12, font: { size: 11 } } } },
          scales: { x: { title: { display: true, text: 'Intake Dose (mg/L)' }, grid: { color: GRID_COL } }, y: { title: { display: true, text: 'mg/L' }, grid: { color: GRID_COL } } }
        }
      });
    }

    function updateWaterMap() {
      caLayer.clearLayers();
      const county = document.getElementById('f-county').value;
      const status = document.getElementById('f-status').value;
      const analyte = document.getElementById('f-analyte').value;
      const sgma = document.getElementById('f-sgma').value;
      const cols = { 'Failing': '#b03a22', 'At-Risk': '#c47514', 'Potentially At-Risk': '#c9a62a', 'Not At-Risk': '#1d5234', 'Not Assessed': '#8c8f85' };

      const pts = WATER_CA.map_points.filter(p => {
        if (county !== 'ALL' && p.c !== county) return false;
        if (status !== 'ALL' && p.s !== status) return false;
        if (status === 'ALL' && county === 'ALL' && p.s === 'Not At-Risk') return false;
        if (analyte !== 'ALL' && !p.a.toUpperCase().includes(analyte)) return false;
        if (sgma === 'OVERDRAFT' && !p.sgma) return false;
        return true;
      });
      document.getElementById('w-map-count').textContent = `${pts.length.toLocaleString()} Systems Shown`;

      const bds = [];
      pts.forEach(p => {
        const m = L.circleMarker([p.lat, p.lon], {
          radius: p.s === 'Failing' ? 6 : p.s === 'At-Risk' ? 4.8 : 4,
          color: '#1a1d19', weight: p.s === 'Failing' ? 0.85 : 0.4, fillColor: cols[p.s], fillOpacity: 0.86
        });
        m.bindPopup(`
          <div style="font-family:'IBM Plex Sans',sans-serif; min-width:215px; font-size:12.5px;">
            <strong>${p.n}</strong><br/><span style="color:#6f7369; font-family:'IBM Plex Mono',monospace; font-size:11px;">${p.id} &middot; ${p.c} COUNTY</span>
            <hr style="margin:6px 0; border:none; border-top:1px solid #d4cec0;"/>
            <strong>SAFER Status:</strong> ${p.s}<br/>
            <strong>Population:</strong> ${p.p.toLocaleString()}<br/>
            <strong>Primary Analytes:</strong> ${p.a || 'None'}<br/>
            <strong>CalEnviroScreen:</strong> ${p.ces ?? 'N/A'} &middot; <strong>MHI:</strong> ${p.mhi ? '$' + p.mhi.toLocaleString() : 'N/A'}<br/>
            <strong>SGMA Overdraft:</strong> ${p.sgma ? 'Yes' : 'No'} &middot; <strong>Failing Peers (&le;25 km):</strong> ${p.f25}
          </div>
        `);
        m.addTo(caLayer);
        bds.push([p.lat, p.lon]);
      });
      if (county !== 'ALL' && bds.length) caMap.fitBounds(bds, { padding: [35, 35], maxZoom: 11 });
    }

    function zoomYolo() {
      document.getElementById('f-county').value = 'YOLO';
      document.getElementById('f-status').value = 'ALL';
      document.getElementById('f-analyte').value = 'ALL';
      document.getElementById('f-sgma').value = 'ALL';
      updateWaterMap();
    }
    function resetWaterFilters() {
      document.getElementById('f-county').value = 'ALL';
      document.getElementById('f-status').value = 'ALL';
      document.getElementById('f-analyte').value = 'ALL';
      document.getElementById('f-sgma').value = 'ALL';
      updateWaterMap();
      caMap.setView([37.2, -119.7], 6);
    }

    function setEpMode(m, btn) {
      epMode = m;
      btn.parentElement.querySelectorAll('.seg').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      renderEpSvg();
    }

    function renderEpSvg() {
      const svg = document.getElementById('epanet-svg');
      const nodes = WATER_EP.nodes, links = WATER_EP.links;
      const mapY = y => 740 - y;
      const broken = epMode === 'stress_loop' ? 'P06_N_PLZ' : epMode === 'stress_dead' ? 'P20_DEADEND' : null;

      let html = `
        <!-- Drafting Title Block: North Arrow & 200m Graphic Scale -->
        <g transform="translate(835, 25)" font-family="IBM Plex Mono, monospace" fill="#1a1d19">
          <polygon points="0,0 -7,20 0,15 7,20" fill="#1a1d19"/>
          <text x="0" y="-6" font-size="11" font-weight="700" text-anchor="middle">N</text>
        </g>
        <g transform="translate(15, 725)" font-family="IBM Plex Mono, monospace" fill="#4a4e46">
          <line x1="0" y1="0" x2="200" y2="0" stroke="#1a1d19" stroke-width="2"/>
          <line x1="0" y1="-5" x2="0" y2="5" stroke="#1a1d19" stroke-width="2"/>
          <line x1="100" y1="-4" x2="100" y2="4" stroke="#1a1d19" stroke-width="1.5"/>
          <line x1="200" y1="-5" x2="200" y2="5" stroke="#1a1d19" stroke-width="2"/>
          <text x="0" y="-9" font-size="10">0</text>
          <text x="100" y="-9" font-size="10" text-anchor="middle">100 m</text>
          <text x="200" y="-9" font-size="10" text-anchor="middle">200 m (UTM 18S)</text>
        </g>
      `;

      Object.values(links).forEach(lk => {
        const n1 = nodes[lk.start], n2 = nodes[lk.end];
        const isBrk = lk.id === broken, isPrv = lk.id === 'V_PRV_MAIN';
        const col = isBrk ? '#b03a22' : isPrv ? '#a8640e' : '#3d5866';
        const dash = isBrk ? 'stroke-dasharray="8 5"' : '';
        const sw = isPrv ? 5.5 : Math.max(2, lk.diameter_mm / 15);
        html += `<line x1="${n1.x_m}" y1="${mapY(n1.y_m)}" x2="${n2.x_m}" y2="${mapY(n2.y_m)}" stroke="${col}" stroke-width="${sw}" ${dash} />`;
        if (isBrk) {
          const mx = (n1.x_m + n2.x_m) / 2, my = (mapY(n1.y_m) + mapY(n2.y_m)) / 2;
          html += `<text x="${mx}" y="${my - 8}" fill="#b03a22" font-family="IBM Plex Mono, monospace" font-size="12" font-weight="700" text-anchor="middle">ISOLATED: ${lk.id}</text>`;
        }
      });

      Object.values(nodes).forEach(nd => {
        const cx = nd.x_m, cy = mapY(nd.y_m);
        let fill = '#155670', val = '';
        if (nd.type === 'Reservoir') { fill = '#155670'; val = epMode === 'chlorine' ? '1.10' : '112m'; }
        else if (nd.type === 'Tank') { fill = '#1d5234'; val = epMode === 'chlorine' ? nd.min_chlorine_mg_l.toFixed(2) : 'Tank'; }
        else if (epMode === 'chlorine') {
          fill = nd.min_chlorine_mg_l < 0.30 ? '#b03a22' : nd.min_chlorine_mg_l < 0.42 ? '#a8640e' : '#155670';
          val = nd.min_chlorine_mg_l.toFixed(2);
        } else if (epMode === 'pressure') {
          fill = nd.min_pressure_psi > 65 ? '#a8640e' : '#1d5234';
          val = Math.round(nd.min_pressure_psi) + ' psi';
        } else {
          const st = epMode === 'stress_loop' ? WATER_EP.stress_test.nodes[nd.id] : WATER_EP.stress_test.deadend_comparison.nodes[nd.id];
          if (st) { fill = st.wsa_pct < 50 ? '#b03a22' : '#1d5234'; val = st.wsa_pct < 50 ? '0% WSA' : Math.round(st.min_pressure_psi) + ' psi'; }
          else { fill = '#6f7369'; val = 'PRV'; }
        }
        const sel = nd.id === epSel ? 'ep-node selected' : 'ep-node';
        const shape = nd.type === 'Reservoir'
          ? `<polygon points="${cx},${cy-13} ${cx-13},${cy+10} ${cx+13},${cy+10}" fill="${fill}" stroke="#1a1d19" stroke-width="1.8"/>`
          : nd.type === 'Tank'
          ? `<rect x="${cx-12}" y="${cy-12}" width="24" height="24" fill="${fill}" stroke="#1a1d19" stroke-width="1.8"/>`
          : `<circle cx="${cx}" cy="${cy}" r="11" fill="${fill}" stroke="#1a1d19" stroke-width="1.6"/>`;

        const nm = nd.id === 'SPRING_BOX' ? 'SPRING BOX' : nd.id === 'CHLOR_TANK' ? 'CHLOR TANK' : nd.id === 'J_PRV_IN' ? 'PRV IN' : nd.id === 'J_PRV_OUT' ? 'PRV OUT' : nd.id.split('_')[0];
        let lx = cx, ly = cy - 17;
        if (nd.id === 'J_PRV_IN') { lx = cx - 40; ly = cy - 10; }
        else if (nd.id === 'J_PRV_OUT') { lx = cx + 42; ly = cy + 23; }
        else if (['T06_WEST2', 'T10_SOUTH1', 'T11_SOUTH2', 'T12_DEADEND'].includes(nd.id)) ly = cy + 25;

        html += `
          <g class="${sel}" onclick="selectEpNode('${nd.id}')">
            ${shape}
            <text x="${lx}" y="${ly}" fill="#1a1d19" font-family="IBM Plex Mono, monospace" font-size="11.5" font-weight="600" text-anchor="middle">${nm} (${val})</text>
          </g>
        `;
      });
      svg.innerHTML = html;
    }

    function selectEpNode(nid) {
      epSel = nid;
      document.getElementById('ep-sel-stamp').textContent = `SELECTED: ${nid}`;
      renderEpSvg();
      renderEpNode(nid);
    }

    function renderEpNode(nid) {
      const nd = WATER_EP.nodes[nid];
      document.getElementById('ep-node-title').textContent = `72-Hour Profile: ${nd.label}`;
      document.getElementById('ep-node-meta').textContent = `ELEV ${nd.elevation_m}M · MIN CL2 ${nd.min_chlorine_mg_l} MG/L · AGE ${nd.avg_age_hr} HR`;
      if (epNodeChart) epNodeChart.destroy();
      epNodeChart = new Chart(document.getElementById('chart-ep-node'), {
        type: 'line',
        data: {
          labels: WATER_EP.hours,
          datasets: [
            { label: 'Free Chlorine (mg/L)', data: nd.chlorine_series_mg_l, borderColor: '#1d5234', backgroundColor: 'rgba(29,82,52,0.1)', yAxisID: 'yCl', borderWidth: 2.2, pointRadius: 0, fill: true, tension: 0.2 },
            { label: 'WHO Floor (0.20)', data: WATER_EP.hours.map(() => 0.20), borderColor: '#b03a22', borderDash: [5, 4], yAxisID: 'yCl', borderWidth: 1.4, pointRadius: 0 },
            { label: 'Pressure (psi)', data: nd.pressure_series_psi, borderColor: '#155670', yAxisID: 'yP', borderWidth: 1.9, pointRadius: 0, tension: 0.2 },
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false },
          plugins: { legend: { labels: { boxWidth: 12, font: { size: 11 } } } },
          scales: {
            x: { title: { display: true, text: 'Hours' }, ticks: { maxTicksLimit: 9 }, grid: { color: GRID_COL } },
            yCl: { type: 'linear', position: 'left', min: 0, max: 1.2, title: { display: true, text: 'Cl2 (mg/L)', color: '#1d5234' }, grid: { color: GRID_COL } },
            yP: { type: 'linear', position: 'right', min: 0, max: 85, title: { display: true, text: 'psi', color: '#155670' }, grid: { drawOnChartArea: false } },
          }
        }
      });
    }

    // ==================== MODULE 02: AIR QUALITY & METEOROLOGY ====================
    function initAir() {
      const k = AIR_DATA.kpis, met = AIR_DATA.meteorology;
      document.getElementById('aq-ledger').innerHTML = [
        { k: 'EPA Site-Days Processed', v: k.total_epa_observations.toLocaleString(), s: '2020 + 2023–2025 CA AQS', cls: 'water' },
        { k: '2024 PM2.5 Nonattainment', v: `${k.pm25_nonatt_new_9} / ${k.pm25_dv_sites}`, s: `Up from ${k.pm25_nonatt_old_12} (+${k.pm25_flipped_sites} newly flipped!)`, cls: 'terra' },
        { k: '8-Hr Ozone Nonattainment', v: `${k.o3_nonatt_70} / ${k.o3_dv_sites}`, s: `Peak ${k.o3_max_dv_ppb} ppb (${k.o3_max_site})`, cls: 'ochre' },
        { k: 'UC Davis Campus O3 DV', v: `${k.ucd_o3_dv_ppb} ppb`, s: 'Attainment (<= 70 ppb NAAQS)', cls: 'pine' },
        { k: 'Winter vs Smoke Exceed.', v: `${k.total_winter_exceed_2325} / ${k.total_smoke_exceed_2325}`, s: '3.0x more Nov–Feb inversion days', cls: 'terra' },
      ].map(x => `<div class="ledger-cell"><div class="ledger-k">${x.k}</div><div class="ledger-v ${x.cls}">${x.v}</div><div class="ledger-s">${x.s}</div></div>`).join('');

      document.getElementById('aq-ee-note').innerHTML = `
        <strong>EPA Exceptional Events Counterfactual (40 CFR &sect;50.14):</strong>
        Lowering Annual PM2.5 NAAQS from 12.0 to <strong>9.0 &micro;g/m&sup3;</strong> nearly triples CA nonattainment (<strong>${k.pm25_nonatt_old_12} &rarr; ${k.pm25_nonatt_new_9}</strong>, <strong>+${k.pm25_flipped_sites} flipped</strong>).
        Excluding all <strong>${k.total_smoke_exceed_2325}</strong> Jun–Oct wildfire smoke exceedances (&gt;35 &micro;g/m&sup3;) restores <strong>${k.pm25_ee_restored_by_smoke_excl} monitors</strong> back to attainment—proving chronic winter inversions (<strong>${k.total_winter_exceed_2325} days</strong>) dominate baseline nonattainment.
      `;

      aqMap = L.map('aq-map', { preferCanvas: true }).setView([36.8, -119.6], 6);
      L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; OpenStreetMap &copy; CARTO', maxZoom: 18
      }).addTo(aqMap);
      aqLayer = L.layerGroup().addTo(aqMap);
      renderAqMap();

      new Chart(document.getElementById('chart-o3-counties'), {
        type: 'bar',
        data: {
          labels: AIR_DATA.top_o3_counties.map(x => x.county),
          datasets: [{ data: AIR_DATA.top_o3_counties.map(x => x.dv_o3_ppb), backgroundColor: '#c47514d9', borderColor: '#7a4507', borderWidth: 1 }]
        },
        options: {
          indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } },
          scales: { x: { min: 50, max: 115, grid: { color: GRID_COL } }, y: { grid: { display: false }, ticks: { color: '#1a1d19', font: { weight: 600 } } } }
        }
      });

      const rSel = document.getElementById('aq-region-sel');
      Object.keys(AIR_DATA.regions_pm).forEach(r => {
        const o = document.createElement('option'); o.value = r; o.textContent = r; rSel.appendChild(o);
      });
      rSel.value = 'Fresno (Central Valley)';
      updateAqRegion();

      new Chart(document.getElementById('chart-davis-o3'), {
        type: 'scatter',
        data: {
          datasets: [{
            label: `UC Davis 8-Hr O3 (+${met.davis_temp_o3_slope_ppb_per_c} ppb/°C, ρ=${met.davis_temp_o3_spearman_r})`,
            data: met.davis_scatter.map(p => ({ x: p.t, y: p.o3 })),
            backgroundColor: 'rgba(176,58,34,0.52)', pointRadius: 3.1
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          scales: {
            x: { title: { display: true, text: 'Daily Max Temperature (°C, ERA5)' }, grid: { color: GRID_COL } },
            y: { title: { display: true, text: '8-Hr Ozone (ppb)' }, grid: { color: GRID_COL } }
          }
        }
      });

      const wr = met.davis_wind_rose;
      new Chart(document.getElementById('chart-davis-wind'), {
        type: 'bar',
        data: {
          labels: wr.map(w => w.sector),
          datasets: [{
            label: 'Warm-Season Days by Dominant Wind Sector',
            data: wr.map(w => w.days),
            backgroundColor: wr.map(w => ['S', 'SSW', 'SW'].includes(w.sector) ? '#155670d9' : '#c47514cc')
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          scales: { x: { grid: { display: false } }, y: { title: { display: true, text: 'Days (May–Oct)' }, grid: { color: GRID_COL } } }
        }
      });

      document.getElementById('atm-physics-notes').innerHTML = `
        <div class="eng-note terra" style="margin-top:0;">
          <strong>1. Photochemical Ozone Sensitivity (UC Davis):</strong>
          Across ${met.davis_warm_days} warm-season days, max temp drives 8-hr ozone (<strong>&rho; = +${met.davis_temp_o3_spearman_r}</strong>, <em>p</em> = ${met.davis_temp_o3_p.toExponential(2)}, <strong>+${met.davis_temp_o3_slope_ppb_per_c} ppb/&deg;C</strong>; median <strong>${met.davis_hot_ge35c_median_o3} ppb</strong> &ge;35&deg;C vs <strong>${met.davis_mild_lt30c_median_o3} ppb</strong> &lt;30&deg;C).
        </div>
        <div class="eng-note" style="margin-top:10px;">
          <strong>2. Winter Boundary-Layer Inversions (Fresno):</strong>
          Across ${met.fresno_winter_days} Nov–Feb days, wind speed strongly suppresses PM2.5 (<strong>&rho; = ${met.fresno_ws_pm_spearman_r}</strong>, <em>p</em> = ${met.fresno_ws_pm_p.toExponential(2)}). Calm days (&lt;8 km/h) trap <strong>${met.fresno_calm_median_pm25} &micro;g/m&sup3;</strong> vs <strong>${met.fresno_breezy_median_pm25} &micro;g/m&sup3;</strong> on breezy days (<strong>${(met.fresno_calm_median_pm25/met.fresno_breezy_median_pm25).toFixed(1)}&times;</strong> trapping jump!).
        </div>
        <div class="eng-note pine" style="margin-top:10px;">
          <strong>3. 2020 Megafires vs. Chronic Baseline:</strong>
          Historic 2020 wildfire plumes hit <strong>329 &micro;g/m&sup3;</strong> in Chico, <strong>163 &micro;g/m&sup3;</strong> in Fresno, and <strong>134 &micro;g/m&sup3;</strong> in Yolo/Davis, yet non-megafire winter inversions still drive 3&times; more annual NAAQS exceedances.
        </div>
      `;
    }

    function setAqMode(m, btn) {
      aqMode = m;
      btn.parentElement.querySelectorAll('.seg').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      renderAqMap();
    }

    function renderAqMap() {
      aqLayer.clearLayers();
      const tEl = document.getElementById('aq-map-title'), leg = document.getElementById('aq-legend'), cnt = document.getElementById('aq-map-count');
      if (aqMode === 'ozone') {
        tEl.textContent = 'California 8-Hour Ozone Design Values (2023–2025, NAAQS = 70 ppb)';
        cnt.textContent = `${AIR_DATA.o3_points.length} OZONE MONITORS`;
        leg.innerHTML = `<span><i class="swatch" style="background:#b03a22"></i>Severe (&gt;85 ppb)</span><span><i class="swatch" style="background:#c47514"></i>Nonattainment (71–85)</span><span><i class="swatch" style="background:#1d5234"></i>Attainment (&le;70)</span>`;
        AIR_DATA.o3_points.forEach(p => {
          const fill = p.dv > 85 ? '#b03a22' : p.n70 ? '#c47514' : '#1d5234';
          L.circleMarker([p.lat, p.lon], { radius: p.n70 ? 6.5 : 5, color: '#1a1d19', weight: 0.7, fillColor: fill, fillOpacity: 0.88 })
            .bindPopup(`<div style="font-family:'IBM Plex Sans',sans-serif; font-size:12.5px;"><strong>${p.n}</strong><br/><span style="color:#6f7369; font-family:'IBM Plex Mono',monospace; font-size:11px;">${p.id} &middot; ${p.c}</span><hr style="margin:5px 0; border:none; border-top:1px solid #d4cec0;"/><strong>3-Yr O3 DV:</strong> ${p.dv} ppb (${p.n70 ? 'Nonattainment' : 'Attainment'})<br/><strong>Days &gt; 70 ppb:</strong> ${p.ex} &middot; <strong>Peak:</strong> ${p.mx} ppb</div>`)
            .addTo(aqLayer);
        });
        return;
      }

      const pts = aqMode === 'flipped' ? AIR_DATA.pm_points.filter(p => p.flip) : AIR_DATA.pm_points;
      cnt.textContent = `${pts.length} PM2.5 MONITORS`;
      if (aqMode === 'pm9') {
        tEl.textContent = '2024 Revised EPA Annual PM2.5 NAAQS (9.0 µg/m³) — +21 Flipped Sites';
        leg.innerHTML = `<span><i class="swatch" style="background:#b03a22"></i>Prior Nonatt. (&gt;12.0)</span><span><i class="swatch" style="background:#c47514"></i>Newly Flipped (9.1–12.0)</span><span><i class="swatch" style="background:#1d5234"></i>Attainment (&le;9.0)</span>`;
      } else if (aqMode === 'pm12') {
        tEl.textContent = 'Prior EPA Annual PM2.5 NAAQS (12.0 µg/m³ Baseline)';
        leg.innerHTML = `<span><i class="swatch" style="background:#b03a22"></i>Nonattainment (&gt;12.0)</span><span><i class="swatch" style="background:#1d5234"></i>Attainment (&le;12.0)</span>`;
      } else if (aqMode === 'flipped') {
        tEl.textContent = '21 California Monitors Newly Flipped by the 9.0 µg/m³ Standard';
        leg.innerHTML = `<span><i class="swatch" style="background:#c47514"></i>Newly Flipped Monitor (9.1–12.0 µg/m³)</span>`;
      } else {
        tEl.textContent = '2020 Historic Wildfire Megafire Season — Peak 24-Hr PM2.5 (µg/m³)';
        leg.innerHTML = `<span><i class="swatch" style="background:#6b21a8"></i>Hazardous (&ge;250)</span><span><i class="swatch" style="background:#b03a22"></i>Very Unhealthy (150–249)</span><span><i class="swatch" style="background:#c47514"></i>Unhealthy (55–149)</span><span><i class="swatch" style="background:#1d5234"></i>&lt;55</span>`;
      }

      pts.forEach(p => {
        let fill = '#1d5234', r = 5.5;
        if (aqMode === 'pm9') { fill = p.n12 ? '#b03a22' : p.flip ? '#c47514' : '#1d5234'; r = p.n9 ? 7 : 5; }
        else if (aqMode === 'pm12') { fill = p.n12 ? '#b03a22' : '#1d5234'; r = p.n12 ? 7 : 5; }
        else if (aqMode === 'flipped') { fill = '#c47514'; r = 7.5; }
        else { const v = p.p20 || 0; fill = v >= 250 ? '#6b21a8' : v >= 150 ? '#b03a22' : v >= 55 ? '#c47514' : '#1d5234'; r = v >= 150 ? 7.5 : 5.5; }
        L.circleMarker([p.lat, p.lon], { radius: r, color: '#1a1d19', weight: 0.75, fillColor: fill, fillOpacity: 0.88 })
          .bindPopup(`<div style="font-family:'IBM Plex Sans',sans-serif; font-size:12.5px;"><strong>${p.n}</strong><br/><span style="color:#6f7369; font-family:'IBM Plex Mono',monospace; font-size:11px;">${p.id} &middot; ${p.c}</span><hr style="margin:5px 0; border:none; border-top:1px solid #d4cec0;"/><strong>Annual DV:</strong> ${p.dv} &micro;g/m&sup3; (No-smoke: ${p.dv_ns})<br/><strong>24-Hr DV:</strong> ${p.dv24} &micro;g/m&sup3;<br/><strong>Exceedances (23–25):</strong> ${p.win} Winter vs ${p.smk} Smoke<br/><strong>2020 Peak:</strong> ${p.p20 ?? 'N/A'} &micro;g/m&sup3;</div>`)
          .addTo(aqLayer);
      });
    }

    function updateAqRegion() {
      const reg = document.getElementById('aq-region-sel').value;
      const d = AIR_DATA.regions_pm[reg];
      document.getElementById('aq-reg-title').textContent = `Monthly PM2.5: ${reg}`;
      document.getElementById('aq-reg-stamp').textContent = `DV ${d.dv_ann ?? 'N/A'} · 2020 PEAK ${d.peak_2020 ?? 'N/A'} µG/M³ · WINT ${d.winter_ex_2325} / SMK ${d.smoke_ex_2325}`;
      if (aqRegChart) aqRegChart.destroy();
      aqRegChart = new Chart(document.getElementById('chart-aq-region'), {
        type: 'line',
        data: {
          labels: ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],
          datasets: [
            { label: '2020 Megafire Year', data: d.monthly_2020, borderColor: '#b03a22', backgroundColor: 'rgba(176,58,34,0.1)', borderWidth: 2.2, fill: true, tension: 0.25 },
            { label: '2023–2025 Baseline', data: d.monthly_2325, borderColor: '#155670', backgroundColor: 'rgba(21,86,112,0.1)', borderWidth: 2.2, fill: true, tension: 0.25 },
            { label: '2024 NAAQS (9.0)', data: new Array(12).fill(9.0), borderColor: '#1d5234', borderDash: [5, 4], borderWidth: 1.5, pointRadius: 0 }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          scales: { x: { grid: { color: GRID_COL } }, y: { title: { display: true, text: 'µg/m³' }, grid: { color: GRID_COL } } }
        }
      });
    }

    // ==================== MODULE 03: LIVE STORMWATER SIMULATOR ====================
    const DUR_HR = [5/60, 10/60, 15/60, 30/60, 1, 2, 3, 6, 12, 24];
    const TU = STORM_DATA.nrcs_uh.tu, QU = STORM_DATA.nrcs_uh.qu;

    function linInterp(x, xs, ys) {
      if (x <= xs[0]) return ys[0];
      if (x >= xs[xs.length - 1]) return ys[ys.length - 1];
      for (let i = 0; i < xs.length - 1; i++) {
        if (x >= xs[i] && x <= xs[i + 1]) return ys[i] + ((x - xs[i]) / (xs[i + 1] - xs[i])) * (ys[i + 1] - ys[i]);
      }
      return ys[ys.length - 1];
    }

    function buildStormHyet(depthsIn, mult) {
      const dt = 0.1, n = 240, logD = DUR_HR.map(Math.log), logP = depthsIn.map(d => Math.log(d * mult));
      const cum = [];
      for (let i = 1; i <= n; i++) cum.push(Math.exp(linInterp(Math.log(Math.max(DUR_HR[0], i * dt)), logD, logP)));
      cum[n - 1] = depthsIn[depthsIn.length - 1] * mult;
      const inc = cum.map((v, i) => Math.max(0, v - (i > 0 ? cum[i - 1] : 0))).sort((a, b) => b - a);
      const hyet = new Array(n).fill(0), mid = 120;
      hyet[mid] = inc[0];
      for (let k = 1; k < n; k++) {
        const off = Math.floor((k + 1) / 2);
        if (k % 2 === 1 && mid + off < n) hyet[mid + off] = inc[k];
        else if (mid - off >= 0) hyet[mid - off] = inc[k];
        else if (mid + off < n) hyet[mid + off] = inc[k];
      }
      return hyet;
    }

    function runScsUh(hyet, areaAc, cn, tcHr) {
      const dt = 0.1, S = (1000 / cn) - 10, Ia = 0.2 * S;
      let pCum = 0, qPrev = 0;
      const dq = hyet.map(h => { pCum += h; const qc = pCum > Ia ? Math.pow(pCum - Ia, 2) / (pCum - Ia + S) : 0; const d = qc - qPrev; qPrev = qc; return d; });
      const tp = 0.5 * dt + 0.6 * tcHr, qp = 484 * (areaAc / 640) / tp;
      const nUh = Math.max(10, Math.ceil(5 * tp / dt) + 1), uh = [];
      let sumUh = 0;
      for (let i = 0; i < nUh; i++) { const v = linInterp((i * dt) / tp, TU, QU) * qp; uh.push(v); sumUh += v; }
      const sc = sumUh > 0 ? (areaAc * 43560 / 12) / (sumUh * dt * 3600) : 1;
      for (let i = 0; i < nUh; i++) uh[i] *= sc;
      const qOut = new Array(300).fill(0);
      for (let i = 0; i < dq.length; i++) if (dq[i] > 0) for (let j = 0; j < nUh && i + j < 300; j++) qOut[i + j] += dq[i] * uh[j];
      return qOut;
    }

    function runModPuls(inflow, basinSqft, orifIn, infilInHr) {
      const dtS = 360, Cd = 0.62, g = 32.174, ao = Math.PI * Math.pow(orifIn / 12, 2) / 4, weirH = 2.0, weirL = 10.0;
      const qInfMax = basinSqft * (infilInHr / 12) / 3600, sideP = 4 * Math.sqrt(Math.max(basinSqft, 100));
      const hG = [], SG = [], OS = [], QI = [], MP = [];
      for (let i = 0; i < 226; i++) {
        const h = i * 0.02, S = basinSqft * h + 0.5 * 3.0 * sideP * h * h / 4.0;
        const qo = Cd * ao * Math.sqrt(2 * g * Math.max(0, h - 0.25));
        const qw = h > weirH ? 3.0 * weirL * Math.pow(h - weirH, 1.5) : 0;
        const qi = h > 0.01 ? qInfMax : 0;
        hG.push(h); SG.push(S); OS.push(qo + qw); QI.push(qi); MP.push((2 * S / dtS) + qo + qw + qi);
      }
      let Sc = 0, Oc = 0, infCf = 0, maxStg = 0;
      const out = [], stg = [];
      for (let i = 0; i < inflow.length; i++) {
        const rhs = Math.max(0, (i > 0 ? inflow[i - 1] : 0) + inflow[i] + (2 * Sc / dtS) - Oc);
        const hn = linInterp(rhs, MP, hG), Sn = linInterp(hn, hG, SG), os = linInterp(hn, hG, OS), oi = linInterp(hn, hG, QI);
        out.push(os); stg.push(hn); if (hn > maxStg) maxStg = hn; infCf += oi * dtS; Sc = Sn; Oc = os + oi;
      }
      return { out, stg, maxStg, infilAcFt: infCf / 43560, maxSAcFt: linInterp(maxStg, hG, SG) / 43560 };
    }

    function initStorm() {
      ['s-city', 's-rp', 's-clim', 's-area', 's-hsg', 's-imp', 's-bio', 's-pp', 's-orif'].forEach(id => {
        document.getElementById(id).addEventListener('input', runStormLive);
        document.getElementById(id).addEventListener('change', runStormLive);
      });
      runStormLive();
    }

    function applyStormPreset(p) {
      const s = (id, v) => { document.getElementById(id).value = v; };
      if (p === 'davis10') { s('s-city','davis'); s('s-rp','10'); s('s-clim',1.0); s('s-area',15); s('s-hsg','B'); s('s-imp',72); s('s-bio',4.8); s('s-pp',25); s('s-orif',8.0); }
      if (p === 'ar100')   { s('s-city','davis'); s('s-rp','100'); s('s-clim',1.2); s('s-area',15); s('s-hsg','B'); s('s-imp',72); s('s-bio',4.8); s('s-pp',25); s('s-orif',8.0); }
      if (p === 'unmit')   { s('s-city','davis'); s('s-rp','10'); s('s-clim',1.0); s('s-area',15); s('s-hsg','B'); s('s-imp',72); s('s-bio',1.0); s('s-pp',0); s('s-orif',14.0); }
      if (p === 'la25')    { s('s-city','losangeles'); s('s-rp','25'); s('s-clim',1.1); s('s-area',20); s('s-hsg','C'); s('s-imp',82); s('s-bio',6.0); s('s-pp',30); s('s-orif',8.5); }
      runStormLive();
    }

    function runStormLive() {
      const ck = document.getElementById('s-city').value, rp = document.getElementById('s-rp').value;
      const clim = parseFloat(document.getElementById('s-clim').value), area = parseFloat(document.getElementById('s-area').value);
      const hsg = document.getElementById('s-hsg').value, imp = parseFloat(document.getElementById('s-imp').value);
      const bio = parseFloat(document.getElementById('s-bio').value), pp = parseFloat(document.getElementById('s-pp').value);
      const orif = parseFloat(document.getElementById('s-orif').value);

      document.getElementById('sv-rp').textContent = `${rp}-Yr`;
      document.getElementById('sv-clim').textContent = `${clim.toFixed(2)}×`;
      document.getElementById('sv-area').textContent = `${area} ac`;
      document.getElementById('sv-imp').textContent = `${imp}%`;
      document.getElementById('sv-bio').textContent = `${bio.toFixed(1)}%`;
      document.getElementById('sv-pp').textContent = `${pp}%`;
      document.getElementById('sv-orif').textContent = `${orif.toFixed(1)} in`;

      const city = STORM_DATA.cities[ck], hyet = buildStormHyet(city.depths_in[rp], clim), totR = city.depths_in[rp][9] * clim;
      const cnP = STORM_DATA.hsg_cn[hsg], inf = STORM_DATA.hsg_infil[hsg], fI = imp / 100, fPP = fI * (pp / 100);
      const cnPre = 0.05 * 98 + 0.95 * cnP, cnUrb = fI * 98 + (1 - fI) * cnP, cnLid = (fI - fPP) * 98 + fPP * 74 + (1 - fI) * cnP;

      const qPre = runScsUh(hyet, area, cnPre, 0.45), qUrb = runScsUh(hyet, area, cnUrb, 0.22), qLidIn = runScsUh(hyet, area, cnLid, 0.28);
      const bSqft = Math.max(500, area * fI * 43560 * (bio / 100));
      const rtd = runModPuls(qLidIn, bSqft, orif, inf);

      const pPre = Math.max(...qPre), pUrb = Math.max(...qUrb), pLid = Math.max(...rtd.out);
      const att = 100 * (pUrb - pLid) / Math.max(pUrb, 0.001);
      const rv = 0.05 + 0.9 * fI, wqReq = (city.wqdv_storm_in / 12) * rv * area, wqCap = (bSqft * 1.5) / 43560;
      const hOk = pLid <= pPre * 1.05, wOk = wqCap >= wqReq;

      const hSt = document.getElementById('st-hydro-stamp'), wSt = document.getElementById('st-wqdv-stamp');
      hSt.className = 'stamp ' + (hOk ? 'pass' : 'fail'); hSt.textContent = `MS4 HYDROMOD: ${hOk ? 'PASS' : 'EXCEEDS PRE-DEV'}`;
      wSt.className = 'stamp ' + (wOk ? 'pass' : 'fail'); wSt.textContent = `85TH-PCT WQDV: ${wOk ? 'PASS' : 'UNDERSIZED'}`;
      document.getElementById('st-storm-stamp').textContent = `${city.label.toUpperCase()} · ${totR.toFixed(2)} IN / 24 HR`;

      const lidCapex = bSqft * 24 + (area * fPP * 43560) * 4.5, greyCapex = rtd.maxSAcFt * 1450000;
      document.getElementById('st-ledger').innerHTML = [
        { k: 'Unmitigated Urban Peak', v: `${pUrb.toFixed(2)} cfs`, s: `CN ${cnUrb.toFixed(1)} vs Pre ${pPre.toFixed(2)} cfs`, cls: 'terra' },
        { k: 'Post-LID Routed Peak', v: `${pLid.toFixed(2)} cfs`, s: `-${att.toFixed(1)}% Peak Attenuation`, cls: hOk ? 'pine' : 'ochre' },
        { k: 'Bioretention Basin', v: `${Math.round(bSqft).toLocaleString()} ft²`, s: `Max Stage ${rtd.maxStg.toFixed(2)} ft`, cls: 'water' },
        { k: 'Storm Recharge', v: `${rtd.infilAcFt.toFixed(2)} ac-ft`, s: `${Math.round(rtd.infilAcFt * 325851).toLocaleString()} gal infiltrated`, cls: 'pine' },
        { k: 'Incremental LID CapEx', v: `$${Math.round(lidCapex/1000).toLocaleString()}k`, s: `vs $${Math.round(greyCapex/1000).toLocaleString()}k grey vault`, cls: '' },
      ].map(x => `<div class="ledger-cell"><div class="ledger-k">${x.k}</div><div class="ledger-v ${x.cls}">${x.v}</div><div class="ledger-s">${x.s}</div></div>`).join('');

      document.getElementById('st-verdict').innerHTML = `
        <strong>Design Verdict (${city.receiving_water}):</strong>
        ${totR.toFixed(2)} in storm yields <strong>${pUrb.toFixed(2)} cfs</strong> unmitigated peak vs <strong>${pPre.toFixed(2)} cfs</strong> natural baseline.
        Routed LID cuts peak to <strong>${pLid.toFixed(2)} cfs (&minus;${att.toFixed(1)}%)</strong> and supplies <strong>${wqCap.toFixed(3)} ac-ft</strong> treatment volume vs <strong>${wqReq.toFixed(3)} ac-ft</strong> required.
      `;

      const lbls = [], dU = [], dP = [], dL = [], dS = [];
      for (let i = 60; i <= 260; i += 2) {
        lbls.push((i * 0.1).toFixed(1));
        dU.push(+qUrb[i].toFixed(2)); dP.push(+qPre[i].toFixed(2)); dL.push(+rtd.out[i].toFixed(2)); dS.push(+rtd.stg[i].toFixed(2));
      }

      if (!stHydro) {
        stHydro = new Chart(document.getElementById('chart-st-hydro'), {
          type: 'line',
          data: {
            labels: lbls,
            datasets: [
              { label: 'Unmitigated Urban (cfs)', data: dU, borderColor: '#b03a22', borderWidth: 2.2, pointRadius: 0, tension: 0.2 },
              { label: 'Pre-Dev Baseline (cfs)', data: dP, borderColor: '#1d5234', borderDash: [6, 4], borderWidth: 2.0, pointRadius: 0, tension: 0.2 },
              { label: 'Post-Dev + LID Routed (cfs)', data: dL, borderColor: '#155670', backgroundColor: 'rgba(21,86,112,0.14)', fill: true, borderWidth: 2.5, pointRadius: 0, tension: 0.2 },
            ]
          },
          options: {
            responsive: true, maintainAspectRatio: false, animation: { duration: 100 },
            scales: { x: { title: { display: true, text: 'Storm Elapsed Time (hr)' }, ticks: { maxTicksLimit: 11 }, grid: { color: GRID_COL } }, y: { title: { display: true, text: 'Discharge (cfs)' }, beginAtZero: true, grid: { color: GRID_COL } } }
          }
        });
      } else { stHydro.data.datasets[0].data = dU; stHydro.data.datasets[1].data = dP; stHydro.data.datasets[2].data = dL; stHydro.update(); }

      if (!stStage) {
        stStage = new Chart(document.getElementById('chart-st-stage'), {
          type: 'line',
          data: {
            labels: lbls,
            datasets: [
              { label: 'Ponding Stage (ft)', data: dS, borderColor: '#1d5234', backgroundColor: 'rgba(29,82,52,0.14)', fill: true, borderWidth: 2.2, pointRadius: 0 },
              { label: 'Emergency Weir (2.0 ft)', data: lbls.map(() => 2.0), borderColor: '#b03a22', borderDash: [5, 4], borderWidth: 1.4, pointRadius: 0 }
            ]
          },
          options: { responsive: true, maintainAspectRatio: false, animation: { duration: 100 }, scales: { x: { ticks: { maxTicksLimit: 8 }, grid: { color: GRID_COL } }, y: { min: 0, suggestedMax: 2.6, title: { display: true, text: 'ft' }, grid: { color: GRID_COL } } } }
        });
      } else { stStage.data.datasets[0].data = dS; stStage.update(); }

      const cf = Math.min(0.98, Math.min(1.0, wqCap / Math.max(wqReq, 1e-6)) * 0.92 + 0.08 * (pp / 100));
      const pv = [85, 80, 70, 65, 45].map(e => +(e * cf).toFixed(1));
      if (!stPoll) {
        stPoll = new Chart(document.getElementById('chart-st-poll'), {
          type: 'bar',
          data: { labels: ['TSS', 'Zinc', 'Copper', 'Total P', 'Total N'], datasets: [{ data: pv, backgroundColor: ['#1d5234d9','#155670d9','#3d5866d9','#a8640ed9','#b03a22d9'] }] },
          options: { responsive: true, maintainAspectRatio: false, animation: { duration: 100 }, plugins: { legend: { display: false } }, scales: { x: { grid: { display: false } }, y: { min: 0, max: 100, title: { display: true, text: '% Removed' }, grid: { color: GRID_COL } } } }
        });
      } else { stPoll.data.datasets[0].data = pv; stPoll.update(); }

      const idfs = [{ rp: '2', c: '#155670' }, { rp: '10', c: '#1d5234' }, { rp: '25', c: '#a8640e' }, { rp: '100', c: '#b03a22' }].map(o => ({
        label: `${o.rp}-Yr (${city.depths_in[o.rp][9].toFixed(2)} in)`, data: city.intensities_in_hr[o.rp], borderColor: o.c, borderWidth: 2, tension: 0.25
      }));
      if (!stIdf) {
        stIdf = new Chart(document.getElementById('chart-st-idf'), {
          type: 'line', data: { labels: city.duration_labels, datasets: idfs },
          options: { responsive: true, maintainAspectRatio: false, animation: { duration: 120 }, scales: { x: { grid: { color: GRID_COL } }, y: { type: 'logarithmic', title: { display: true, text: 'in/hr (log)' }, grid: { color: GRID_COL } } } }
        });
      } else { stIdf.data.datasets = idfs; stIdf.update(); }
    }
  </script>
</body>
</html>
"""


def main():
    ca_water = json.load(open(OUT_DATA / "ca_safer_dashboard.json", encoding="utf-8"))
    ep_water = json.load(open(OUT_DATA / "epanet_results.json", encoding="utf-8"))
    air_data = json.load(open(OUT_DATA / "atmoscope_dashboard.json", encoding="utf-8"))
    storm_data = json.load(open(OUT_DATA / "stormsight_data.json", encoding="utf-8"))

    html = HTML_TEMPLATE
    html = html.replace("__WATER_CA_JSON__", json.dumps(ca_water, separators=(",", ":")))
    html = html.replace("__WATER_EP_JSON__", json.dumps(ep_water, separators=(",", ":")))
    html = html.replace("__AIR_DATA_JSON__", json.dumps(air_data, separators=(",", ":")))
    html = html.replace("__STORM_DATA_JSON__", json.dumps(storm_data, separators=(",", ":")))

    out_path = ROOT / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Built unified editorial CalEnv Workbench: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
