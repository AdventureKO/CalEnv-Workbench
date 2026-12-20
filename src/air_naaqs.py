"""
AtmoScope — Module 1: California EPA NAAQS Regulatory, Wildfire Smoke & Meteorology Engine
Data Sources:
  - U.S. EPA AirData (AQS) Regulatory Daily PM2.5 (88101) & 8-Hr Ozone (44201) (2020, 2023-2025)
  - Open-Meteo ERA5 Reanalysis Daily Meteorology (UC Davis & Fresno)

Performs:
  1. Official 3-Year EPA NAAQS Design Values (2023-2025, 40 CFR Part 50 App. N & U):
       - Annual PM2.5: Old 12.0 ug/m3 vs Revised Feb 2024 9.0 ug/m3 standard (flipped sites!)
       - 24-Hr PM2.5: 98th percentile 3-year mean vs 35.0 ug/m3
       - 8-Hr Ozone: 4th-highest daily max 8-hr 3-year mean vs 70 ppb
  2. EPA Exceptional Events Wildfire Counterfactual (removing Jun-Oct >35 ug/m3 smoke spikes)
  3. 2020 Megafire vs 2023-2025 Baseline & Summer Wildfire vs Winter Inversion decomposition
  4. ERA5 Meteorological Coupling (SciPy):
       - UC Davis (06-113-0004) Photochemical Ozone vs Max Temperature & Solar Radiation
       - UC Davis 16-Sector Pollution Wind Rose (SW Delta Breeze vs N/NW Valley Heat/Smoke)
       - Fresno (06-019-0011) Winter Stagnation / Boundary-Layer Inversion PM2.5 trapping
  5. Exports ArcGIS Pro / QGIS layers (.shp, .gpkg, .geojson) + 4 publication figures + dashboard JSON
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "air"
OUT_GIS = ROOT / "outputs" / "gis"
OUT_DATA = ROOT / "outputs" / "data"
OUT_FIG = ROOT / "outputs" / "figures"
for d in (OUT_GIS, OUT_DATA, OUT_FIG):
    d.mkdir(parents=True, exist_ok=True)

# Focal California corridors for regional explorer
FOCAL_PM_SITES = {
    "Yolo / Davis Corridor (Woodland)": "06-113-1003",
    "Sacramento (Del Paso Manor)": "06-067-0006",
    "San Jose (Bay Area)": "06-085-0005",
    "Fresno (Central Valley)": "06-019-0011",
    "Bakersfield (Kern)": "06-029-0014",
    "Chico (Butte / Smoke Corridor)": "06-007-0008",
    "Los Angeles (North Main)": "06-037-1103",
    "San Francisco": "06-075-0005",
}
FOCAL_O3_SITES = {
    "UC Davis Campus (Yolo)": "06-113-0004",
    "Sacramento (Del Paso Manor)": "06-067-0006",
    "San Jose (Bay Area)": "06-085-0005",
    "Fresno / Clovis": "06-019-5001",
    "Bakersfield (Kern)": "06-029-0014",
    "Chico (Butte)": "06-007-0008",
    "Los Angeles (Pomona)": "06-037-1701",
    "San Francisco": "06-075-0005",
}


def load_site_daily(csv_path: Path, value_col: str, scale: float = 1.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(csv_path, dtype={"County Code": str, "Site Num": str}, low_memory=False)
    df["site_id"] = "06-" + df["County Code"].str.zfill(3) + "-" + df["Site Num"].str.zfill(4)
    df["date"] = pd.to_datetime(df["Date Local"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["quarter"] = df["date"].dt.quarter
    df["val"] = pd.to_numeric(df[value_col], errors="coerce") * scale
    df["aqi"] = pd.to_numeric(df["AQI"], errors="coerce")
    df = df.dropna(subset=["val", "Latitude", "Longitude"])
    df = df[df["Latitude"].between(32.3, 42.2) & df["Longitude"].between(-124.6, -114.0)]

    # Deduplicate co-located instruments per EPA primary monitor rule (lowest POC per site-day)
    df = df.sort_values(["site_id", "date", "POC"])
    daily = df.groupby(["site_id", "date"], as_index=False).first()

    # Site metadata table
    meta = (
        daily.sort_values("date", ascending=False)
        .groupby("site_id", as_index=False)
        .agg(
            site_name=("Local Site Name", "first"),
            county=("County Name", "first"),
            city=("City Name", "first"),
            lat=("Latitude", "first"),
            lon=("Longitude", "first"),
        )
    )
    meta["site_name"] = meta["site_name"].fillna(meta["city"]).fillna(meta["site_id"])
    return daily, meta


def compute_pm25_design_values(daily: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """EPA 40 CFR Part 50 Appendix N: quarterly-weighted annual mean & 98th percentile 3-yr DVs (2023-2025)."""
    dv_years = [2023, 2024, 2025]
    sub = daily[daily["year"].isin(dv_years)].copy()
    sub20 = daily[daily["year"] == 2020].copy()

    rows = []
    for sid, grp in sub.groupby("site_id"):
        ann_means = []
        ann_means_nosmoke = []
        p98_vals = []
        yr_days = {}
        for y in dv_years:
            gy = grp[grp["year"] == y]
            yr_days[y] = len(gy)
            # Require data in all 4 quarters and at least 45 days (covers 1-in-6 / 1-in-3 / daily monitors)
            if gy["quarter"].nunique() >= 4 and len(gy) >= 45:
                q_means = gy.groupby("quarter")["val"].mean()
                ann_means.append(float(q_means.mean()))
                p98_vals.append(float(np.percentile(gy["val"], 98)))

                # Exceptional Events counterfactual: exclude Jun-Oct wildfire smoke days (> 35 ug/m3)
                gy_ns = gy[~((gy["month"].between(6, 10)) & (gy["val"] > 35.0))]
                if gy_ns["quarter"].nunique() >= 4:
                    ann_means_nosmoke.append(float(gy_ns.groupby("quarter")["val"].mean().mean()))

        if len(ann_means) < 3:
            continue

        dv_ann = round(float(np.mean(ann_means)), 1)
        dv_ann_ns = round(float(np.mean(ann_means_nosmoke)), 1) if len(ann_means_nosmoke) == 3 else dv_ann
        dv_24h = round(float(np.mean(p98_vals)), 1)

        # Exceedance regime breakdown across 2023-2025
        smoke_ex = int(((grp["month"].between(6, 10)) & (grp["val"] > 35.0)).sum())
        winter_ex = int(((grp["month"].isin([11, 12, 1, 2])) & (grp["val"] > 35.0)).sum())
        spring_ex = int(((grp["month"].between(3, 5)) & (grp["val"] > 35.0)).sum())
        total_ex = smoke_ex + winter_ex + spring_ex
        peak_23_25 = round(float(grp["val"].max()), 1)

        g20 = sub20[sub20["site_id"] == sid]
        peak_2020 = round(float(g20["val"].max()), 1) if len(g20) else None
        ex_2020 = int((g20["val"] > 35.0).sum()) if len(g20) else None
        max_aqi_2020 = int(g20["aqi"].max()) if len(g20) and g20["aqi"].notna().any() else None

        rows.append({
            "site_id": sid,
            "dv_ann": dv_ann,
            "dv_ann_ns": dv_ann_ns,
            "smoke_delta": round(dv_ann - dv_ann_ns, 2),
            "dv_24h": dv_24h,
            "nonatt_12": bool(dv_ann > 12.0),
            "nonatt_9": bool(dv_ann > 9.0),
            "flipped_9": bool(9.0 < dv_ann <= 12.0),
            "nonatt_24h": bool(dv_24h > 35.0),
            "ee_restores_9": bool(dv_ann > 9.0 and dv_ann_ns <= 9.0),
            "smoke_days": smoke_ex,
            "wint_days": winter_ex,
            "tot_ex_2325": total_ex,
            "peak_2325": peak_23_25,
            "peak_2020": peak_2020,
            "ex_2020": ex_2020,
            "aqi_2020": max_aqi_2020,
            "days_2325": int(len(grp)),
        })

    out = pd.DataFrame(rows).merge(meta, on="site_id", how="left")
    return out.sort_values("dv_ann", ascending=False).reset_index(drop=True)


def compute_ozone_design_values(daily: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """EPA 40 CFR Part 50 Appendix U: 3-year average of annual 4th-highest daily max 8-hr O3 (2023-2025)."""
    dv_years = [2023, 2024, 2025]
    sub = daily[daily["year"].isin(dv_years)].copy()

    rows = []
    for sid, grp in sub.groupby("site_id"):
        fourth_highs = []
        for y in dv_years:
            gy = grp[grp["year"] == y]
            # Ozone season completeness: >= 180 days/yr
            if len(gy) >= 180:
                s = gy["val"].sort_values(ascending=False).to_numpy()
                if len(s) >= 4:
                    fourth_highs.append(float(s[3]))
        if len(fourth_highs) < 3:
            continue
        # EPA Appendix U truncates (floors) 3-yr avg to integer ppb (0.001 ppm)
        dv_o3 = int(math.floor(float(np.mean(fourth_highs))))
        ex_70 = int((grp["val"] > 70.0).sum())
        max_o3 = round(float(grp["val"].max()), 1)
        rows.append({
            "site_id": sid,
            "dv_o3_ppb": dv_o3,
            "nonatt_70": bool(dv_o3 > 70),
            "ex_70_2325": ex_70,
            "max_o3_ppb": max_o3,
            "days_2325": int(len(grp)),
        })

    out = pd.DataFrame(rows).merge(meta, on="site_id", how="left")
    return out.sort_values("dv_o3_ppb", ascending=False).reset_index(drop=True)


def analyze_meteorology(o3_daily: pd.DataFrame, pm_daily: pd.DataFrame) -> dict:
    met = pd.read_csv(DATA_DIR / "ca_era5_meteorology.csv")
    met["date"] = pd.to_datetime(met["time"])

    # 1. UC Davis Ozone (06-113-0004) + ERA5 Davis Meteorology
    ucd_o3 = o3_daily[o3_daily["site_id"] == "06-113-0004"][["date", "val", "month", "year"]].rename(columns={"val": "o3_ppb"})
    ucd_m = met[met["station"] == "Davis_UCD"].merge(ucd_o3, on="date", how="inner")

    warm = ucd_m[ucd_m["month"].between(5, 10)].dropna(subset=["temperature_2m_max", "o3_ppb", "shortwave_radiation_sum"])
    rho_t_o3, p_t_o3 = stats.spearmanr(warm["temperature_2m_max"], warm["o3_ppb"])
    slope_t_o3, intercept_t_o3, r_lin, p_lin, _ = stats.linregress(warm["temperature_2m_max"], warm["o3_ppb"])
    rho_rad_o3, p_rad_o3 = stats.spearmanr(warm["shortwave_radiation_sum"], warm["o3_ppb"])

    hot_o3 = warm[warm["temperature_2m_max"] >= 35.0]["o3_ppb"]
    mild_o3 = warm[warm["temperature_2m_max"] < 30.0]["o3_ppb"]
    _, p_hot_u = stats.mannwhitneyu(hot_o3, mild_o3, alternative="greater")

    # 16-sector Wind Rose for UC Davis Warm-Season Ozone (May-Oct)
    sectors_16 = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    w_valid = warm.dropna(subset=["wind_direction_10m_dominant"]).copy()
    w_valid["sector_idx"] = (((w_valid["wind_direction_10m_dominant"] + 11.25) % 360.0) // 22.5).astype(int)
    wind_rose = []
    for idx, label in enumerate(sectors_16):
        sg = w_valid[w_valid["sector_idx"] == idx]
        wind_rose.append({
            "sector": label,
            "angle_deg": idx * 22.5,
            "days": int(len(sg)),
            "mean_o3_ppb": round(float(sg["o3_ppb"].mean()), 1) if len(sg) else 0.0,
            "high_o3_pct": round(100.0 * float((sg["o3_ppb"] >= 60.0).mean()), 1) if len(sg) else 0.0,
            "mean_tmax_c": round(float(sg["temperature_2m_max"].mean()), 1) if len(sg) else 0.0,
        })

    # Clean SW Delta Breeze (S, SSW, SW, WSW = 168.75..258.75) vs Northerly Valley/Diablo Winds (NW, NNW, N, NNE, NE)
    sw_breeze = w_valid[w_valid["sector_idx"].isin([8, 9, 10, 11])]["o3_ppb"]
    north_wind = w_valid[w_valid["sector_idx"].isin([14, 15, 0, 1, 2])]["o3_ppb"]
    _, p_wind_dir = stats.mannwhitneyu(north_wind, sw_breeze, alternative="greater")

    # 2. Fresno (06-019-0011) Winter Stagnation / Inversion PM2.5 + ERA5 Fresno Wind Speed
    fr_pm = pm_daily[pm_daily["site_id"] == "06-019-0011"][["date", "val", "month", "year"]].rename(columns={"val": "pm25"})
    fr_m = met[met["station"] == "Fresno"].merge(fr_pm, on="date", how="inner")
    fr_win = fr_m[fr_m["month"].isin([11, 12, 1, 2])].dropna(subset=["wind_speed_10m_mean", "pm25"])

    rho_ws_pm, p_ws_pm = stats.spearmanr(fr_win["wind_speed_10m_mean"], fr_win["pm25"])
    calm_pm = fr_win[fr_win["wind_speed_10m_mean"] < 8.0]["pm25"]   # < 8 km/h (~2.2 m/s stagnant inversion)
    breezy_pm = fr_win[fr_win["wind_speed_10m_mean"] >= 14.0]["pm25"]  # >= 14 km/h (~3.9 m/s ventilated)
    _, p_stag = stats.mannwhitneyu(calm_pm, breezy_pm, alternative="greater")

    # Scatter sample for dashboard (UC Davis Warm-Season Tmax vs O3, 2023-2025)
    warm_recent = warm[warm["year"].isin([2023, 2024, 2025])]
    scatter_pts = [
        {
            "d": r["date"].strftime("%Y-%m-%d"),
            "t": round(float(r["temperature_2m_max"]), 1),
            "o3": round(float(r["o3_ppb"]), 1),
            "wd": round(float(r["wind_direction_10m_dominant"]), 0) if pd.notna(r["wind_direction_10m_dominant"]) else None,
        }
        for _, r in warm_recent.iterrows()
    ]

    return {
        "davis_warm_days": int(len(warm)),
        "davis_temp_o3_spearman_r": round(float(rho_t_o3), 3),
        "davis_temp_o3_p": float(p_t_o3),
        "davis_temp_o3_slope_ppb_per_c": round(float(slope_t_o3), 2),
        "davis_temp_o3_intercept": round(float(intercept_t_o3), 2),
        "davis_rad_o3_spearman_r": round(float(rho_rad_o3), 3),
        "davis_hot_ge35c_median_o3": round(float(hot_o3.median()), 1),
        "davis_mild_lt30c_median_o3": round(float(mild_o3.median()), 1),
        "davis_hot_vs_mild_p": float(p_hot_u),
        "davis_north_wind_mean_o3": round(float(north_wind.mean()), 1),
        "davis_sw_delta_breeze_mean_o3": round(float(sw_breeze.mean()), 1),
        "davis_wind_dir_p": float(p_wind_dir),
        "davis_wind_rose": wind_rose,
        "davis_scatter": scatter_pts,
        "fresno_winter_days": int(len(fr_win)),
        "fresno_ws_pm_spearman_r": round(float(rho_ws_pm), 3),
        "fresno_ws_pm_p": float(p_ws_pm),
        "fresno_calm_median_pm25": round(float(calm_pm.median()), 1),
        "fresno_breezy_median_pm25": round(float(breezy_pm.median()), 1),
        "fresno_stagnation_p": float(p_stag),
        "_warm_df": warm,
        "_fr_win_df": fr_win,
    }


def export_gis_layers(pm_dv: pd.DataFrame, o3_dv: pd.DataFrame) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    gdf_pm_wgs = gpd.GeoDataFrame(
        pm_dv,
        geometry=[Point(xy) for xy in zip(pm_dv["lon"], pm_dv["lat"])],
        crs="EPSG:4326",
    )
    gdf_pm_alb = gdf_pm_wgs.to_crs("EPSG:3310")
    gdf_pm_alb.to_file(OUT_GIS / "ca_pm25_naaqs_2023_2025.gpkg", layer="ca_pm25_naaqs", driver="GPKG")
    pm_shp = gdf_pm_alb.rename(columns={"smoke_delta": "smk_delta", "ee_restores_9": "ee_fix_9", "tot_ex_2325": "ex_23_25"})
    pm_shp.to_file(OUT_GIS / "ca_pm25_naaqs_2023_2025.shp")
    gdf_pm_wgs.to_file(OUT_GIS / "ca_pm25_naaqs_2023_2025.geojson", driver="GeoJSON")

    gdf_o3_wgs = gpd.GeoDataFrame(
        o3_dv,
        geometry=[Point(xy) for xy in zip(o3_dv["lon"], o3_dv["lat"])],
        crs="EPSG:4326",
    )
    gdf_o3_alb = gdf_o3_wgs.to_crs("EPSG:3310")
    gdf_o3_alb.to_file(OUT_GIS / "ca_ozone_naaqs_2023_2025.gpkg", layer="ca_ozone_naaqs", driver="GPKG")
    gdf_o3_alb.to_file(OUT_GIS / "ca_ozone_naaqs_2023_2025.shp")
    gdf_o3_wgs.to_file(OUT_GIS / "ca_ozone_naaqs_2023_2025.geojson", driver="GeoJSON")
    return gdf_pm_alb, gdf_o3_alb


def make_figures(
    gdf_pm_alb: gpd.GeoDataFrame,
    gdf_o3_alb: gpd.GeoDataFrame,
    pm_daily: pd.DataFrame,
    met_stats: dict,
):
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
    })

    # Figure 1: Old 12.0 vs New 2024 9.0 ug/m3 EPA PM2.5 NAAQS Attainment Map (EPSG:3310)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 7.0), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    n_tot = len(gdf_pm_alb)
    n_old = int(gdf_pm_alb["nonatt_12"].sum())
    n_new = int(gdf_pm_alb["nonatt_9"].sum())
    n_flip = int(gdf_pm_alb["flipped_9"].sum())

    # Panel A: Old 12.0 ug/m3
    ax1.set_facecolor("#f8fafc")
    ok_old = gdf_pm_alb[~gdf_pm_alb["nonatt_12"]]
    bad_old = gdf_pm_alb[gdf_pm_alb["nonatt_12"]]
    ax1.scatter(ok_old.geometry.x / 1000.0, ok_old.geometry.y / 1000.0, s=46, c="#16a34a", alpha=0.80, edgecolors="#0f172a", lw=0.45, label=f"Attainment <= 12.0 ({len(ok_old)})")
    ax1.scatter(bad_old.geometry.x / 1000.0, bad_old.geometry.y / 1000.0, s=74, c="#dc2626", alpha=0.92, edgecolors="#0f172a", lw=0.65, label=f"Nonattainment > 12.0 ({len(bad_old)})")
    ax1.set_title(f"Prior EPA Annual PM2.5 NAAQS (12.0 µg/m³)\n{n_old} / {n_tot} CA Monitors Nonattainment", fontsize=11, fontweight="bold", pad=9)

    # Panel B: New 2024 9.0 ug/m3 highlighting FLIPPED monitors!
    ax2.set_facecolor("#f8fafc")
    ok_new = gdf_pm_alb[~gdf_pm_alb["nonatt_9"]]
    flipped = gdf_pm_alb[gdf_pm_alb["flipped_9"]]
    already = gdf_pm_alb[gdf_pm_alb["nonatt_12"]]
    ax2.scatter(ok_new.geometry.x / 1000.0, ok_new.geometry.y / 1000.0, s=46, c="#16a34a", alpha=0.80, edgecolors="#0f172a", lw=0.45, label=f"Attainment <= 9.0 ({len(ok_new)})")
    ax2.scatter(flipped.geometry.x / 1000.0, flipped.geometry.y / 1000.0, s=82, marker="D", c="#f97316", alpha=0.94, edgecolors="#0f172a", lw=0.7, label=f"Newly Flipped: 9.0–12.0 ({n_flip})")
    ax2.scatter(already.geometry.x / 1000.0, already.geometry.y / 1000.0, s=74, c="#dc2626", alpha=0.92, edgecolors="#0f172a", lw=0.65, label=f"Prior Nonattainment > 12.0 ({n_old})")
    ax2.set_title(f"Revised 2024 EPA Annual PM2.5 NAAQS (9.0 µg/m³)\n{n_new} / {n_tot} Nonattainment (+{n_flip} Newly Flipped!)", fontsize=11, fontweight="bold", pad=9)

    for ax in (ax1, ax2):
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(-400, 560)
        ax.set_ylim(-640, 480)
        ax.set_xlabel("California Albers Easting (km, EPSG:3310)")
        ax.set_ylabel("California Albers Northing (km, EPSG:3310)")
        ax.grid(True, ls="--", alpha=0.32)
        ax.legend(loc="upper right", fontsize=8.6, frameon=True, facecolor="#ffffff", framealpha=0.95)

    fig.suptitle("AtmoScope — Regulatory Impact of EPA's 2024 PM2.5 NAAQS Revision (2023–2025 Design Values)", fontsize=13.2, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(OUT_FIG / "ca_pm25_9ug_attainment_map.png", dpi=220)
    plt.close(fig)

    # Figure 2: Wildfire Smoke (2020) vs Baseline (2023-2025) & Monthly Seasonality Regimes
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 5.6), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    # Panel A: Monthly Mean PM2.5 Climatology (2023-2025) showing Winter Inversion vs Summer Wildfire
    months = np.arange(1, 13)
    m_lbls = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for lbl, sid, col in [
        ("Fresno (Central Valley Inversion)", "06-019-0011", "#dc2626"),
        ("Bakersfield (Southern SJV)", "06-029-0014", "#f97316"),
        ("Sacramento (Del Paso)", "06-067-0006", "#2563eb"),
        ("San Jose (Bay Area)", "06-085-0005", "#0d9488"),
        ("Chico (Northern CA / Smoke)", "06-007-0008", "#7c3aed"),
    ]:
        s23 = pm_daily[(pm_daily["site_id"] == sid) & (pm_daily["year"].isin([2023, 2024, 2025]))]
        mm = s23.groupby("month")["val"].mean().reindex(months)
        ax1.plot(months, mm.to_numpy(), marker="o", lw=2.1, label=lbl, color=col)
    ax1.axhline(9.0, color="#15803d", ls="--", lw=1.4, label="2024 EPA Annual NAAQS (9.0 µg/m³)")
    ax1.axvspan(11, 12.4, color="#bfdbfe", alpha=0.25)
    ax1.axvspan(0.6, 2.2, color="#bfdbfe", alpha=0.25, label="Winter Inversion Window")
    ax1.set_xticks(months)
    ax1.set_xticklabels(m_lbls)
    ax1.set_title("2023–2025 Monthly PM2.5 Climatology by California Region", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Monthly Mean PM2.5 (µg/m³)")
    ax1.set_xlim(0.7, 12.3)
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(fontsize=7.8, loc="upper center")

    # Panel B: 2020 Megafire Peak vs 2023-2025 Peak Daily PM2.5 across Cities
    cities = [
        ("Yolo / Davis", "06-113-1003"),
        ("Sacramento", "06-067-0006"),
        ("San Jose", "06-085-0005"),
        ("Fresno", "06-019-0011"),
        ("Bakersfield", "06-029-0014"),
        ("Chico", "06-007-0008"),
        ("Los Angeles", "06-037-1103"),
    ]
    c_names, p20s, p25s = [], [], []
    for cname, sid in cities:
        g20 = pm_daily[(pm_daily["site_id"] == sid) & (pm_daily["year"] == 2020)]["val"]
        g25 = pm_daily[(pm_daily["site_id"] == sid) & (pm_daily["year"].isin([2023, 2024, 2025]))]["val"]
        c_names.append(cname)
        p20s.append(float(g20.max()) if len(g20) else 0.0)
        p25s.append(float(g25.max()) if len(g25) else 0.0)
    x = np.arange(len(c_names))
    w = 0.36
    b1 = ax2.bar(x - w / 2, p20s, width=w, color="#b91c1c", alpha=0.90, label="2020 Megafire Season Peak")
    b2 = ax2.bar(x + w / 2, p25s, width=w, color="#0284c7", alpha=0.88, label="2023–2025 Baseline Peak")
    ax2.axhline(35.0, color="#f59e0b", ls="--", lw=1.4, label="24-Hr EPA NAAQS (35 µg/m³)")
    for b in b1:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 4, f"{b.get_height():.0f}", ha="center", fontsize=8, fontweight="bold", color="#7f1d1d")
    for b in b2:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 4, f"{b.get_height():.0f}", ha="center", fontsize=8, fontweight="bold", color="#075985")
    ax2.set_xticks(x)
    ax2.set_xticklabels(c_names, rotation=20, ha="right")
    ax2.set_ylabel("Peak 24-Hour PM2.5 (µg/m³)")
    ax2.set_ylim(0, max(p20s) * 1.18)
    ax2.set_title("Historic 2020 Megafire Extremes vs. 2023–2025 Peak PM2.5", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", ls="--", alpha=0.35)
    ax2.legend(fontsize=8.4, loc="upper left")

    fig.suptitle("AtmoScope — Dual California PM2.5 Regimes: Summer Wildfire Smoke vs. Winter Inversions", fontsize=13, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_FIG / "ca_wildfire_vs_inversion_regimes.png", dpi=220)
    plt.close(fig)

    # Figure 3: UC Davis Meteorology & Atmospheric Physics (Wind Rose + Photochemical O3 + Fresno Inversion)
    fig = plt.figure(figsize=(17.0, 5.5), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    # Panel A: Polar Pollution Wind Rose (UC Davis Warm-Season Ozone)
    ax1 = fig.add_subplot(1, 3, 1, projection="polar")
    wr = met_stats["davis_wind_rose"]
    angles = np.deg2rad([w["angle_deg"] for w in wr])
    mean_o3s = np.array([w["mean_o3_ppb"] for w in wr])
    days_arr = np.array([w["days"] for w in wr])
    norm = plt.Normalize(36, 58)
    colors = plt.cm.YlOrRd(norm(mean_o3s))
    ax1.bar(angles, days_arr, width=np.deg2rad(20), color=colors, edgecolor="#0f172a", lw=0.6, alpha=0.92)
    ax1.set_theta_zero_location("N")
    ax1.set_theta_direction(-1)
    ax1.set_xticklabels(["N", "NE", "E", "SE", "S", "SW", "W", "NW"], fontsize=8.5, fontweight="bold")
    ax1.set_title(
        "UC Davis Warm-Season Wind Rose\n(Bar = Days, Color = Mean O3 ppb)\nDominant S Delta Inflow vs. NNW Flow",
        fontsize=9.6, fontweight="bold", pad=14,
    )
    sm = plt.cm.ScalarMappable(cmap=plt.cm.YlOrRd, norm=norm)
    sm.set_array([])
    cb = plt.colorbar(sm, ax=ax1, fraction=0.045, pad=0.11)
    cb.set_label("Mean 8-Hr O3 (ppb)", fontsize=8.5)

    # Panel B: Photochemical Ozone vs Max Temperature at UC Davis Campus
    ax2 = fig.add_subplot(1, 3, 2)
    warm = met_stats["_warm_df"]
    ax2.scatter(warm["temperature_2m_max"], warm["o3_ppb"], s=16, c=warm["shortwave_radiation_sum"], cmap="plasma", alpha=0.68, edgecolors="none")
    xs = np.linspace(warm["temperature_2m_max"].min(), warm["temperature_2m_max"].max(), 80)
    ys = met_stats["davis_temp_o3_slope_ppb_per_c"] * xs + met_stats["davis_temp_o3_intercept"]
    ax2.plot(xs, ys, color="#0f172a", lw=2.2, label=f"OLS: +{met_stats['davis_temp_o3_slope_ppb_per_c']} ppb/°C (ρ={met_stats['davis_temp_o3_spearman_r']})")
    ax2.axhline(70.0, color="#dc2626", ls="--", lw=1.4, label="EPA 8-Hr O3 NAAQS (70 ppb)")
    ax2.set_xlabel("Daily Max Temperature (°C, ERA5)")
    ax2.set_ylabel("UC Davis Campus Daily Max 8-Hr Ozone (ppb)")
    ax2.set_title("Photochemical Ozone vs. Temperature (UC Davis)\nNOx + VOC + Sunlight Response (May–Oct)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.35)
    ax2.legend(fontsize=8.2, loc="upper left")

    # Panel C: Fresno Winter Stagnation / Boundary-Layer Inversion Trapping
    ax3 = fig.add_subplot(1, 3, 3)
    fw = met_stats["_fr_win_df"]
    g_calm = fw[fw["wind_speed_10m_mean"] < 8.0]["pm25"].to_numpy()
    g_mod = fw[(fw["wind_speed_10m_mean"] >= 8.0) & (fw["wind_speed_10m_mean"] < 14.0)]["pm25"].to_numpy()
    g_brz = fw[fw["wind_speed_10m_mean"] >= 14.0]["pm25"].to_numpy()
    bp = ax3.boxplot(
        [g_calm, g_mod, g_brz],
        tick_labels=["Calm Inversion\n(< 8 km/h)", "Moderate\n(8–14 km/h)", "Ventilated\n(>= 14 km/h)"],
        patch_artist=True,
        showfliers=False,
        medianprops=dict(color="#0f172a", lw=2.0),
    )
    for patch, col in zip(bp["boxes"], ["#fca5a5", "#fdba74", "#93c5fd"]):
        patch.set_facecolor(col)
        patch.set_edgecolor("#334155")
    ax3.axhline(35.0, color="#dc2626", ls="--", lw=1.3, label="24-Hr NAAQS (35 µg/m³)")
    ax3.text(
        0.5, 0.94,
        f"Mann-Whitney p = {met_stats['fresno_stagnation_p']:.1e}\nCalm Median: {met_stats['fresno_calm_median_pm25']} vs Breezy: {met_stats['fresno_breezy_median_pm25']} µg/m³",
        transform=ax3.transAxes, ha="center", va="top", fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.28", fc="#eff6ff", ec="#2563eb", lw=0.8),
    )
    ax3.set_title("Central Valley Winter Inversion Trapping (Fresno)\nPM2.5 by Wind Ventilation Regime (Nov–Feb)", fontsize=10.2, fontweight="bold")
    ax3.set_ylabel("Daily PM2.5 (µg/m³)")
    ax3.set_ylim(0, max(np.percentile(g_calm, 95) * 1.32, 65))
    ax3.grid(axis="y", ls="--", alpha=0.35)
    ax3.legend(fontsize=8.0, loc="upper right", bbox_to_anchor=(1.0, 0.78))

    fig.suptitle("AtmoScope — Atmospheric Physics: Wind Transport, Photochemistry & Boundary-Layer Stagnation", fontsize=13, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_FIG / "davis_meteorology_windrose_ozone.png", dpi=220)
    plt.close(fig)

    # Figure 4: California 8-Hour Ozone 70 ppb NAAQS Map + Top Counties
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 6.4), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    ax1.set_facecolor("#f8fafc")
    ok_o3 = gdf_o3_alb[~gdf_o3_alb["nonatt_70"]]
    bad_o3 = gdf_o3_alb[gdf_o3_alb["nonatt_70"]]
    ax1.scatter(ok_o3.geometry.x / 1000.0, ok_o3.geometry.y / 1000.0, s=44, c="#16a34a", alpha=0.82, edgecolors="#0f172a", lw=0.45, label=f"Attainment <= 70 ppb ({len(ok_o3)})")
    sc = ax1.scatter(bad_o3.geometry.x / 1000.0, bad_o3.geometry.y / 1000.0, s=66, c=bad_o3["dv_o3_ppb"], cmap="YlOrRd", vmin=71, vmax=112, alpha=0.93, edgecolors="#0f172a", lw=0.6, label=f"Nonattainment > 70 ppb ({len(bad_o3)})")
    cb = plt.colorbar(sc, ax=ax1, fraction=0.042, pad=0.03)
    cb.set_label("Nonattainment 8-Hr Ozone Design Value (ppb)")
    ax1.set_aspect("equal", adjustable="box")
    ax1.set_xlim(-400, 560)
    ax1.set_ylim(-640, 480)
    ax1.set_xlabel("California Albers Easting (km)")
    ax1.set_ylabel("California Albers Northing (km)")
    ax1.set_title(f"California 8-Hour Ozone Design Values (2023–2025)\n{len(bad_o3)} / {len(gdf_o3_alb)} Monitors Exceed 70 ppb NAAQS", fontsize=11, fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.32)
    ax1.legend(loc="upper right", fontsize=8.4)

    # Top 10 Counties by Max Ozone Design Value
    top_o3_c = gdf_o3_alb.groupby("county", as_index=False)["dv_o3_ppb"].max().sort_values("dv_o3_ppb", ascending=False).head(10).iloc[::-1]
    bars = ax2.barh(top_o3_c["county"], top_o3_c["dv_o3_ppb"], color="#ea580c", alpha=0.88, edgecolor="#7c2d12", lw=0.7)
    ax2.axvline(70.0, color="#15803d", ls="--", lw=1.5, label="EPA 8-Hr O3 NAAQS (70 ppb)")
    for b, v in zip(bars, top_o3_c["dv_o3_ppb"]):
        ax2.text(v + 1.2, b.get_y() + b.get_height() / 2, f"{v} ppb", va="center", fontsize=8.6, fontweight="bold")
    ax2.set_xlim(0, top_o3_c["dv_o3_ppb"].max() * 1.18)
    ax2.set_xlabel("Peak Monitor 3-Year Ozone Design Value (ppb)")
    ax2.set_title("Top 10 California Counties by 8-Hour Ozone Design Value", fontsize=11, fontweight="bold")
    ax2.grid(axis="x", ls="--", alpha=0.35)
    ax2.legend(loc="lower right", fontsize=8.5)

    fig.suptitle("AtmoScope — California Photochemical Ozone Attainment & Regional Hotspots", fontsize=13, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_FIG / "ca_ozone_naaqs_hotspots.png", dpi=220)
    plt.close(fig)


def main():
    print("=== AtmoScope Module 1: Loading Official EPA AQS Data ===")
    pm_daily, pm_meta = load_site_daily(DATA_DIR / "ca_pm25_epa_aqs.csv", "Arithmetic Mean", scale=1.0)
    o3_daily, o3_meta = load_site_daily(DATA_DIR / "ca_ozone_epa_aqs.csv", "1st Max Value", scale=1000.0)
    print(f"Deduplicated site-days: PM2.5={len(pm_daily):,} ({len(pm_meta)} sites) | Ozone={len(o3_daily):,} ({len(o3_meta)} sites)")

    pm_dv = compute_pm25_design_values(pm_daily, pm_meta)
    o3_dv = compute_ozone_design_values(o3_daily, o3_meta)
    met_stats = analyze_meteorology(o3_daily, pm_daily)
    gdf_pm_alb, gdf_o3_alb = export_gis_layers(pm_dv, o3_dv)
    make_figures(gdf_pm_alb, gdf_o3_alb, pm_daily, met_stats)

    # Build regional monthly & annual summary profiles for interactive dashboard
    regions_pm = {}
    for label, sid in FOCAL_PM_SITES.items():
        g = pm_daily[pm_daily["site_id"] == sid]
        g23 = g[g["year"].isin([2023, 2024, 2025])]
        g20 = g[g["year"] == 2020]
        monthly_2325 = [round(float(g23[g23["month"] == m]["val"].mean()), 1) if len(g23[g23["month"] == m]) else None for m in range(1, 13)]
        monthly_2020 = [round(float(g20[g20["month"] == m]["val"].mean()), 1) if len(g20[g20["month"] == m]) else None for m in range(1, 13)]
        dv_row = pm_dv[pm_dv["site_id"] == sid]
        regions_pm[label] = {
            "site_id": sid,
            "monthly_2325": monthly_2325,
            "monthly_2020": monthly_2020,
            "peak_2020": round(float(g20["val"].max()), 1) if len(g20) else None,
            "peak_2325": round(float(g23["val"].max()), 1) if len(g23) else None,
            "ex_2020": int((g20["val"] > 35.0).sum()),
            "smoke_ex_2325": int(((g23["month"].between(6, 10)) & (g23["val"] > 35.0)).sum()),
            "winter_ex_2325": int(((g23["month"].isin([11, 12, 1, 2])) & (g23["val"] > 35.0)).sum()),
            "dv_ann": float(dv_row["dv_ann"].iloc[0]) if len(dv_row) else None,
            "dv_24h": float(dv_row["dv_24h"].iloc[0]) if len(dv_row) else None,
        }

    regions_o3 = {}
    for label, sid in FOCAL_O3_SITES.items():
        g = o3_daily[o3_daily["site_id"] == sid]
        g23 = g[g["year"].isin([2023, 2024, 2025])]
        monthly_2325 = [round(float(g23[g23["month"] == m]["val"].mean()), 1) if len(g23[g23["month"] == m]) else None for m in range(1, 13)]
        dv_row = o3_dv[o3_dv["site_id"] == sid]
        regions_o3[label] = {
            "site_id": sid,
            "monthly_2325": monthly_2325,
            "dv_o3_ppb": int(dv_row["dv_o3_ppb"].iloc[0]) if len(dv_row) else None,
            "ex_70_2325": int((g23["val"] > 70.0).sum()),
            "max_o3_ppb": round(float(g23["val"].max()), 1) if len(g23) else None,
        }

    kpis = {
        "total_epa_observations": int(len(pm_daily) + len(o3_daily)),
        "pm25_dv_sites": int(len(pm_dv)),
        "pm25_nonatt_old_12": int(pm_dv["nonatt_12"].sum()),
        "pm25_nonatt_new_9": int(pm_dv["nonatt_9"].sum()),
        "pm25_flipped_sites": int(pm_dv["flipped_9"].sum()),
        "pm25_nonatt_24h_35": int(pm_dv["nonatt_24h"].sum()),
        "pm25_ee_restored_by_smoke_excl": int(pm_dv["ee_restores_9"].sum()),
        "pm25_max_dv_ann": float(pm_dv["dv_ann"].max()),
        "pm25_max_site": f"{pm_dv.iloc[0]['site_name']} ({pm_dv.iloc[0]['county']})",
        "o3_dv_sites": int(len(o3_dv)),
        "o3_nonatt_70": int(o3_dv["nonatt_70"].sum()),
        "o3_max_dv_ppb": int(o3_dv["dv_o3_ppb"].max()),
        "o3_max_site": f"{o3_dv.iloc[0]['site_name']} ({o3_dv.iloc[0]['county']})",
        "ucd_o3_dv_ppb": int(o3_dv[o3_dv["site_id"] == "06-113-0004"]["dv_o3_ppb"].iloc[0]) if len(o3_dv[o3_dv["site_id"] == "06-113-0004"]) else None,
        "total_smoke_exceed_2325": int(pm_dv["smoke_days"].sum()),
        "total_winter_exceed_2325": int(pm_dv["wint_days"].sum()),
    }

    # Clean dashboard payload (drop private DataFrames from met_stats)
    met_clean = {k: v for k, v in met_stats.items() if not k.startswith("_")}
    pm_points = [
        {
            "id": r["site_id"],
            "n": r["site_name"],
            "c": r["county"],
            "lat": round(float(r["lat"]), 4),
            "lon": round(float(r["lon"]), 4),
            "dv": float(r["dv_ann"]),
            "dv_ns": float(r["dv_ann_ns"]),
            "dv24": float(r["dv_24h"]),
            "n12": bool(r["nonatt_12"]),
            "n9": bool(r["nonatt_9"]),
            "flip": bool(r["flipped_9"]),
            "smk": int(r["smoke_days"]),
            "win": int(r["wint_days"]),
            "p20": None if pd.isna(r["peak_2020"]) else float(r["peak_2020"]),
            "aqi20": None if pd.isna(r["aqi_2020"]) else int(r["aqi_2020"]),
        }
        for _, r in pm_dv.iterrows()
    ]
    o3_points = [
        {
            "id": r["site_id"],
            "n": r["site_name"],
            "c": r["county"],
            "lat": round(float(r["lat"]), 4),
            "lon": round(float(r["lon"]), 4),
            "dv": int(r["dv_o3_ppb"]),
            "n70": bool(r["nonatt_70"]),
            "ex": int(r["ex_70_2325"]),
            "mx": float(r["max_o3_ppb"]),
        }
        for _, r in o3_dv.iterrows()
    ]

    top_o3_counties = [
        {"county": r["county"], "dv_o3_ppb": int(r["dv_o3_ppb"])}
        for _, r in o3_dv.groupby("county", as_index=False)["dv_o3_ppb"].max().sort_values("dv_o3_ppb", ascending=False).head(10).iterrows()
    ]

    payload = {
        "kpis": kpis,
        "meteorology": met_clean,
        "regions_pm": regions_pm,
        "regions_o3": regions_o3,
        "pm_points": pm_points,
        "o3_points": o3_points,
        "top_o3_counties": top_o3_counties,
    }
    with open(OUT_DATA / "atmoscope_dashboard.json", "w", encoding="utf-8") as f:
        json.dump(payload, f)

    print("\n=== AtmoScope Verified Results (2023-2025 EPA NAAQS + 2020 Wildfire + ERA5) ===")
    print(json.dumps(kpis, indent=2))
    print("\nMeteorology & Boundary-Layer Stats:")
    print(json.dumps({k: v for k, v in met_clean.items() if k not in ("davis_wind_rose", "davis_scatter")}, indent=2))


if __name__ == "__main__":
    main()
