# CalEnv Workbench — California Environmental Engineering & GIS Atlas

**Author:** Afeef Ali (B.S. Environmental Engineering, UC Davis)  
**Live Interactive Workbench:** [https://adventureko.github.io/CalEnv-Workbench/](https://adventureko.github.io/CalEnv-Workbench/)  
**Core Stack:** Python · EPA EPANET 2.2 (`WNTR`) · EPA SWMM 5.2 · `GeoPandas` (`EPSG:3310` / `EPSG:4326` / `EPSG:32718`) · `SciPy` · Official CA SWRCB, U.S. EPA AQS, NOAA Atlas 14 & ERA5 Datasets · `Leaflet` · `Chart.js`

**CalEnv Workbench** is a unified, reproducible Environmental Engineering & Geospatial Analytics suite spanning the three core pillars of California infrastructure engineering: **Drinking Water Supply & Regulatory Equity**, **Air Quality & Atmospheric Physics**, and **Urban Stormwater Hydrology & Green Infrastructure (LID) Design**.

---

## Module 01 — Drinking Water Hydraulics & CA SWRCB SAFER 2026 GIS (`src/water_epanet.py`, `src/water_safer_gis.py`)
* **EPA EPANET 2.2 / WNTR Gravity Network:** Modeled a 3,146.5 m rural Andean hillside gravity-fed drinking water system (`12` community tap stands, `450` residents, PRV pressure regulation `31.8–73.2 psi`). Swept inline chlorination (`0.50–2.00 mg/L`) to identify the **`1.10 mg/L`** setpoint keeping all `12/12` tap stands safely inside `0.272–0.616 mg/L` (above WHO's `0.20 mg/L` floor without DBP risk) and verified looped (`100%` WSA) vs. dead-end (`0%` local WSA) resilience under Pressure-Driven Demand (PDD).
* **CA SWRCB SAFER 2026 Audit (`3,179` Geocoded Systems):** Projected statewide public water systems to **`EPSG:3310` California Albers** (`422` Failing serving `441,854` residents; `637` At-Risk serving `1,530,107` residents; `251` Primary MCL violations led by Nitrate `81`, Arsenic `73`, 1,2,3-TCP `58`, Uranium `32`, TTHM `27`, HAA5 `25`). Non-parametric `SciPy` tests confirmed **48% higher CalEnviroScreen burden** (`27.68` vs `18.66`, *p* = `1.45e-48`), **$35k lower MHI**, nearly **2× risk in SGMA Critically Overdrafted basins** (`56.3%` vs `30.6%`, *p* = `9.69e-30`), and **273/422 failing systems within 10 km of a peer**.

![EPANET Network Map](outputs/figures/epanet_network_chlorine_map.png)
![CA SAFER Spatial Map](outputs/figures/ca_safer_spatial_map.png)

---

## Module 02 — California Air Quality NAAQS & Atmospheric Physics (`src/air_naaqs.py`)
* **365,437 Deduplicated CA EPA AQS Site-Days (`2020` Megafire + `2023–2025` 3-Year NAAQS Window):** Implemented 40 CFR Part 50 Appendices N & U Design Values across `98` PM2.5 and `130` 8-hour Ozone monitors.
* **Feb 2024 EPA `9.0 µg/m³` PM2.5 Rule Impact:** Nearly **triples** California nonattainment from **11 → 32 monitors (`+21 newly flipped`)**. An EPA Exceptional Events counterfactual excluding all `142` Jun–Oct wildfire exceedances restores **0 monitors**, proving baseline **winter boundary-layer inversions (`427` exceedance days, 3.0× smoke)** dominate chronic nonattainment.
* **ERA5 Meteorological Coupling:** Quantified UC Davis campus photochemical ozone sensitivity (`+0.73 ppb/°C`, ρ = `+0.534`, *p* = `4.05e-55`; campus DV `61 ppb` vs statewide peak `108 ppb` in Redlands) and Fresno's **`6.7×` winter inversion PM2.5 trapping** (`18.1` calm vs `2.7 µg/m³` breezy, *p* = `1.22e-12`).

![EPA 9.0 Attainment Flip](outputs/figures/ca_pm25_9ug_attainment_map.png)
![UC Davis Meteorology and Fresno Inversions](outputs/figures/davis_meteorology_windrose_ozone.png)

---

## Module 03 — Real-Time Urban Stormwater Hydrology & EPA SWMM 5.2 (`src/stormwater_lid.py`)
* **Official NOAA Atlas 14 Vol. 6 Storms (`UC Davis`, `Sacramento`, `San Jose`, `Los Angeles`):** Constructs balanced 6-minute Alternating-Block hyetographs, solves **NRCS TR-55 SCS-CN + 484 Unit Hydrograph** convolution, and runs **Modified Puls** level-pool routing across a bioretention orifice, `2.0 ft` emergency weir, and native soil exfiltration layer.
* **UC Davis 15-Acre Infill Benchmark (`4.8%` Bioretention + `25%` Permeable Pavement):** Cuts 10-year urban peak flow (`3.34 in`) from `16.03` → **`1.90 cfs` (`-88.1%`)**, passing MS4 hydromodification (`<= 2.40 cfs`) and CASQA 85th-percentile WQDV (`0.778 >= 0.742 ac-ft`), removing **`79.9%` TSS (`1,159 kg/yr`)** and **`66–75%` Copper/Zinc**, infiltrating `0.482 ac-ft`/storm, and beating a grey concrete vault on incremental CapEx (`$1.07M` vs `$1.11M`).

![Hydrograph and Modified Puls Routing](outputs/figures/hydrograph_routing_comparison.png)

---

## Desktop Interoperability & Reproducibility
* **EPA EPANET 2.2:** Open `outputs/epanet/ewb_gravity_network.inp`
* **EPA SWMM 5.2:** Open `outputs/swmm/ucdavis_lid_stormwater.inp`
* **ArcGIS Pro / QGIS:** Load `outputs/gis/*.gpkg` or `*.shp` (`EPSG:3310` / `EPSG:32718`)
* **Engineering Documentation:** See [`docs/UC_Davis_LID_Design_Memo.md`](docs/UC_Davis_LID_Design_Memo.md) and [`docs/TECHNICAL_METHODOLOGY.md`](docs/TECHNICAL_METHODOLOGY.md)

```bash
pip install -r requirements.txt
python run_all.py
```
