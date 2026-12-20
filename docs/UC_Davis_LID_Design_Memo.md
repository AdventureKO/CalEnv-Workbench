# Technical Design Basis Memorandum — UC Davis Stormwater LID Retrofit

**To:** Campus & Municipal Water Resources Review  
**From:** Afeef Ali, Environmental Engineering (UC Davis)  
**Project:** 15-Acre Urban Infill Low-Impact Development (LID) & Hydromodification Design (`StormSight`)  
**Receiving Water:** Putah Creek / Yolo Bypass Watershed  
**Precipitation Basis:** Official NOAA Atlas 14 Volume 6 (California), Point `(38.5382°N, 121.7617°W)`

---

## 1. Executive Summary
Converting a **15.0-acre** natural Yolo silt-loam parcel (Hydrologic Soil Group `B`, composite `CN = 62.8`) into a `72%` impervious urban development (`CN = 87.6`) increases the **10-Year, 24-Hour peak discharge** (`3.34 in` NOAA Atlas 14 storm) from **`2.4 cfs` to `16.03 cfs`** (+`567.9%`).

Implementing a distributed Green Infrastructure train—**`4.8%` bioretention basin footprint (`22,582 ft²`)** with an `8-inch` restricted orifice outlet plus **`25%` permeable pavement conversion**—reduces the 10-year peak discharge to **`1.9 cfs`** (**`-88.1%` attenuation**), meeting California MS4 hydromodification criteria and fully capturing the **85th-percentile Water Quality Design Volume** (`0.778 ac-ft` capacity vs. `0.742 ac-ft` required).

## 2. Hydrologic & Hydraulic Performance Summary
| Design Storm Scenario (NOAA Atlas 14 Davis) | 24-Hr Depth | Pre-Dev Peak | Unmitigated Urban Peak | Post-Dev + LID Peak | Peak Attenuation | Max Basin Stage |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **10-Year Design Storm** | `3.34 in` | `2.4 cfs` | `16.03 cfs` | **`1.9 cfs`** | **`-88.1%`** | `1.45 ft` |
| **100-Year Flood Storm** | `5.09 in` | `9.23 cfs` | `30.79 cfs` | **`9.85 cfs`** | **`-68.0%`** | `2.39 ft` |
| **100-Yr + 20% Atmospheric River** | `6.11 in` | `13.8 cfs` | `38.46 cfs` | **`19.89 cfs`** | **`-48.3%`** | `2.69 ft` |

## 3. Annual Stormwater Pollutant Load Reduction (CASQA / Simple Method)
| Pollutant | Unmitigated Load (kg/yr) | Removed by LID (kg/yr) | Net Reduction |
| :--- | :---: | :---: | :---: |
| **Total Suspended Solids (TSS)** | `1450.56` | **`1159.0`** | **`-79.9%`** |
| **Total Zinc (Zn)** | `2.98` | **`2.24`** | **`-75.2%`** |
| **Total Copper (Cu)** | `0.33` | **`0.22`** | **`-65.8%`** |
| **Total Phosphorus (TP)** | `5.58` | **`3.41`** | **`-61.1%`** |
| **Total Nitrogen (TN)** | `37.19` | **`15.73`** | **`-42.3%`** |

## 4. Capital Cost Comparison & Desktop Model Hand-Off
* **Green LID Train CapEx (Bioretention + Permeable Pavement):** **`$1,071,210`** (delivers water quality treatment, groundwater recharge of `0.482 ac-ft` per 10-yr storm, and urban heat mitigation).
* **Grey Underground Vault Equivalent (Detention Only, No Treatment):** **`$1,107,406`** for `0.764 ac-ft` peak storage.
* **EPA SWMM 5.2 Model File:** `outputs/swmm/ucdavis_lid_stormwater.inp` ready for direct hydraulic verification in EPA SWMM 5.2 GUI.
