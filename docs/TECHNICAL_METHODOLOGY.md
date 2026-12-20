# CalEnv Workbench — Technical Methodology & Governing Equations

**Author:** Afeef Ali · Environmental Engineering, UC Davis  
**Scope:** Governing equations, regulatory standards, spatial projection basis, and desktop EPA/GIS interoperability notes across all three modules of `CalEnv-Workbench`.

---

## 1. Module 01 · Drinking Water Hydraulics & California SAFER Equity

### Hydraulic & Disinfection Modeling (`EPA EPANET 2.2` / `WNTR`)
- **Hazen–Williams Pressurized Pipe Headloss:**
  $$h_f = 10.67 \, \frac{L \, Q^{1.852}}{C^{1.852} \, D^{4.8704}}$$
  Applied to `3,146.5 m` of pressurized HDPE distribution mains ($C = 140$) across a mountain gravity-fed community network (`58 m` elevation relief, spring box intake, `46.5 m³` contact tank, pressure-reducing valve header, and `12` village tap stands serving `450` residents).
- **First-Order Chlorine Decay Kinetics:**
  $$\frac{dC}{dt} = -k_b C - k_w C_{\text{wall}}$$
  Modeled with bulk decay $k_b = -0.55\text{ d}^{-1}$ and wall decay $k_w = -0.10\text{ m/d}$ over a `72-hour` Extended-Period Simulation (EPS).
- **Target Compliance Envelope:**
  - Free chlorine residual at every consumer tap: **`0.20–0.80 mg/L`** (WHO microbial protection floor vs. disinfection byproduct / taste ceiling).
  - Optimal inline chlorinator setpoint at `SPRING_BOX`: **`1.10 mg/L`** $\rightarrow$ delivers **`0.272–0.616 mg/L`** across `12/12` tap stands.
  - Regulated operating pressures: **`31.8–73.24 psi`** across all junctions (`20–80 psi` municipal design range).
- **Pressure-Driven Demand (PDD) Main-Break Stress Test:**
  - Closing the central looped spine (`P06_N_PLZ`) sustains **`100%`** local Water Service Availability (WSA) under `1.6×` drought demand.
  - Isolating the unlooped spur (`P20_DEADEND`) drops downstream tap `T12_DEADEND` to **`0%` local WSA**, quantifying the reliability value of looped distribution mains.

### California SWRCB SAFER 2026 Spatial Compliance Audit (`EPSG:3310`)
- **Coverage:** `3,179` geocoded out of `3,180` California public water systems (`422` Failing serving `441,854` residents; `637` At-Risk serving `1,530,107` residents).
- **Leading Primary MCL Violations (`251` systems):** Nitrate (`81`), Arsenic (`73`), 1,2,3-Trichloropropane (`58`), Combined Uranium (`32`), TTHM (`27`), and HAA5 (`25`).
- **Nonparametric Statistical Tests (`SciPy` Mann–Whitney U & Chi-Square):**
  - **CalEnviroScreen 4.0 Burden:** Failing/At-Risk median `27.68` vs. Compliant `18.66` ($p = 1.45 \times 10^{-48}$)
  - **Median Household Income (MHI):** Failing/At-Risk `$53,000` vs. Compliant `$87,958` ($p = 4.53 \times 10^{-40}$)
  - **SGMA Critically Overdrafted Basins:** `56.3%` High-Risk share vs. `30.6%` non-overdrafted ($p = 9.69 \times 10^{-30}$)
- **Regional Consolidation Screening:** Projected to `EPSG:3310` California Albers; **`273 / 422` (`64.7%`)** failing systems lie within `10 km` of a failing peer (median spacing `6.01 km`).

---

## 2. Module 02 · California Air Quality NAAQS & Boundary-Layer Meteorology

### Clean Air Act Regulatory Computation (`40 CFR Part 50` Appendices N & U)
- **Dataset:** `365,437` deduplicated daily observations from official U.S. EPA AirData (AQS) covering the `2023–2025` regulatory 3-year Design Value window plus the `2020` megafire benchmark year.
- **2024 Annual $\text{PM}_{2.5}$ Standard Revision (`12.0` $\rightarrow$ `9.0 µg/m³`):**
  - Across `98` complete California monitors, nonattainment nearly triples from **`11`** (at `12.0 µg/m³`) to **`32`** (at `9.0 µg/m³`) — **`+21` newly flipped monitors**.
- **Exceptional Events Counterfactual (`40 CFR §50.14`):**
  - Removing all `142` June–October wildfire smoke exceedance days (`> 35 µg/m³`) restores **`0` of the 21** newly flipped monitors to attainment.
  - Chronic winter radiation inversions generate **`427` exceedance days (`3.0×` summer smoke)** in Central Valley basins, keeping annual averages above `9.0 µg/m³` even in smoke-free years.
- **8-Hour Ozone ($\text{O}_3$) NAAQS (`70 ppb`):** `57 / 130` California monitors exceed `70 ppb` (peak `108 ppb` in Redlands; Davis monitor `06-113-0004` = `61 ppb`, attainment).

### ERA5 Meteorological Reanalysis Coupling
- **Photochemical Ozone–Temperature Sensitivity (Davis):** **`+0.73 ppb/°C`** ($\rho = +0.534$, $p = 4.05 \times 10^{-55}$), driven by accelerated $\text{NO}_x\text{–VOC}$ photochemistry, biogenic isoprene emissions, and thermal PAN decomposition on hot afternoons.
- **Winter Stagnation Trapping (Fresno):** Calm winds (`< 8 km/h`) trap a median **`18.1 µg/m³`** vs. **`2.7 µg/m³`** on ventilated days — a **`6.7×` concentration jump** ($\rho = -0.580$, $p = 1.22 \times 10^{-12}$).
- **2020 Megafire Smoke Peaks:** Daily $\text{PM}_{2.5}$ reached `329 µg/m³` (Chico), `163 µg/m³` (Fresno), and `134 µg/m³` (Yolo/Davis).

---

## 3. Module 03 · Urban Stormwater Hydrology & Green Infrastructure (LID)

### Governing Hydrologic & Routing Equations
- **NRCS TR-55 SCS Curve Number Excess Runoff:**
  $$S = \frac{1000}{CN} - 10, \qquad I_a = 0.2 S, \qquad Q = \frac{(P - I_a)^2}{P - I_a + S} \quad (P > I_a)$$
- **SCS Dimensionless 484 Unit Hydrograph Convolution (`dt = 6 min`):**
  $$q_p = \frac{484 \, A \, Q}{T_p}, \qquad T_p = \frac{\Delta D}{2} + 0.6 \, t_c$$
- **Modified Puls Level-Pool Routing:**
  $$\frac{2 S_{t+1}}{\Delta t} + O_{t+1} = (I_t + I_{t+1}) + \left(\frac{2 S_t}{\Delta t} - O_t\right)$$
  Couples an `8.0 in` underdrain orifice ($Q = C_d A_o \sqrt{2gh}$), engineered media/native soil exfiltration, and a `2.0 ft` broad-crested emergency overflow weir ($Q = C_w L H^{3/2}$).

### Davis 15-Acre Benchmark Retrofit (HSG B, `72%` Impervious)
- **Live NOAA Atlas 14 Vol. 6 Depths (Davis, CA):** 2-yr `1.97 in`, 10-yr `3.34 in`, 100-yr `5.09 in`, 100-yr + 20% Atmospheric River `6.11 in`.
- **Selected LID Footprint:** `4.8%` bioretention (`22,582 ft²`) + `25%` impervious area converted to permeable pavement.
- **Compliance & Cost Verification:**
  - **10-Year Hydromodification (CA Phase II MS4):** Urban peak drops from **`16.03 cfs` $\rightarrow$ `1.90 cfs` (`-88.1%`)**, below the `2.40 cfs` pre-development cap.
  - **85th-Percentile Water Quality Design Volume (CASQA WQDV):** **`0.778 ac-ft` supplied $\ge$ `0.742 ac-ft` required (PASS)**.
  - **100-Year + 20% Atmospheric River:** Peak drops **`38.46 cfs` $\rightarrow$ `19.89 cfs` (`-48.3%`)**.
  - **Annual Pollutant Capture:** TSS **`-79.9%`** (`1,159 kg/yr`), Zinc **`-75.2%`**, Copper **`-65.8%`**, Total P **`-61.1%`**, Total N **`-42.3%`**, plus **`0.482 ac-ft`** groundwater recharge per 10-year storm.
  - **Capital Cost Comparison:** **`$1,071,210`** incremental LID CapEx vs. **`$1,107,406`** conventional underground concrete detention vault (`$36,196` lower while adding water-quality treatment and recharge).

---

## 4. Desktop Engineering Software Interoperability

| Software | File(s) in `outputs/` | Recommended Inspection |
|---|---|---|
| **EPA EPANET 2.2** | `outputs/epanet/ewb_gravity_network.inp` | Run 72-hr EPS, view Node `Chlorine` & `Pressure` maps, and inspect `CHLOR_TANK` mixing profile. |
| **EPA SWMM 5.2** | `outputs/swmm/ucdavis_lid_stormwater.inp` | Run Dynamic Wave simulation and compare `OUTFALL_PRE`, `OUTFALL_DEV`, and `OUTFALL_LID` hydrographs. |
| **ArcGIS Pro / QGIS** | `outputs/gis/ca_safer_2026_systems.gpkg` | Symbolize `status` (`Failing`, `At-Risk`, `Not At-Risk`); open `yolo_county_water_systems.gpkg` for local Yolo detail. |
| **ArcGIS Pro / QGIS** | `outputs/gis/ewb_network_pipes.shp` & `ewb_network_junctions.shp` | Inspect projected UTM 18S (`EPSG:32718`) gravity mains, diameters, chlorine residuals, and PRV pressures. |
| **ArcGIS Pro / QGIS** | `outputs/gis/ca_pm25_naaqs_2023_2025.gpkg` & `ca_ozone_naaqs_2023_2025.gpkg` | Filter `flipped_to_nonatt == 1` to isolate the `21` monitors flipped by the 2024 `9.0 µg/m³` NAAQS alongside `70 ppb` Ozone hotspots. |

---

## 5. Engineering Design Decisions & Methodological Notes

1. **Nonparametric Statistics for SAFER Equity Audit:** CalEnviroScreen scores and Median Household Incomes across `3,179` utilities are strongly right-skewed with rural small-system tails; Mann–Whitney U tests stochastic dominance without normality assumptions.
2. **Upstream Chlorinator Placement in EPANET:** A `SETPOINT` booster directly on a mixing tank modifies outflow concentration without chlorinating bulk storage volume unless initialized; placing an inline `CONCEN` chlorinator at `SPRING_BOX` upstream of `CHLOR_TANK` accurately captures contact-time decay prior to the first tap stand.
3. **Dual Hydromodification + WQDV Bioretention Sizing:** At `4.5%` bioretention area, the site met the 10-year peak discharge cap (`<= 2.40 cfs`) via infiltration and orifice control but fell `0.013 ac-ft` short of the 85th-percentile WQDV capture requirement. Expanding the footprint to `4.8%` (`22,582 ft²`) satisfied both regulatory criteria simultaneously.
