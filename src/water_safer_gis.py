"""
HydroScope — Module 2: California SWRCB SAFER 2026 Drinking Water Compliance & EJ GIS Pipeline
Data Source: California State Water Resources Control Board (SWRCB)
             2026 Drinking Water Needs Assessment / SAFER Risk Assessment (data.ca.gov)

Performs:
  1. Ingestion & QA of all 3,180 California Public Water Systems (live API + local cache)
  2. Geospatial projection (EPSG:4326 WGS84 -> EPSG:3310 California Albers Equal Area)
  3. Metric spatial proximity & regionalization cluster analysis (distance to nearest
     failing system; 25 km consolidation hotspot counts)
  4. EPA / CA SDWA Primary MCL violation breakdown (Arsenic, Nitrate, 1,2,3-TCP,
     TTHM/HAA5 Disinfection Byproducts, Combined Uranium, Fluoride, etc.)
  5. Environmental Justice & SGMA Groundwater statistical testing (Mann-Whitney U,
     Chi-Square contingency, Spearman rank correlation via SciPy)
  6. ArcGIS Pro / QGIS exports (.shp, .gpkg, .geojson) + high-DPI figures + dashboard JSON
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import requests
from scipy import stats
from scipy.spatial import cKDTree
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "water"
OUT_GIS = ROOT / "outputs" / "gis"
OUT_DATA = ROOT / "outputs" / "data"
OUT_FIG = ROOT / "outputs" / "figures"
for d in (DATA_DIR, OUT_GIS, OUT_DATA, OUT_FIG):
    d.mkdir(parents=True, exist_ok=True)

SAFER_RESOURCE_ID = "255887bb-5451-4c19-8e35-27899ae8c3ad"
RAW_CSV = DATA_DIR / "ca_safer_2026_raw.csv"

CENTRAL_VALLEY_COUNTIES = {
    "KERN", "TULARE", "KINGS", "FRESNO", "MADERA", "MERCED",
    "STANISLAUS", "SAN JOAQUIN", "SACRAMENTO", "YOLO", "SUTTER",
    "YUBA", "COLUSA", "GLENN", "BUTTE", "TEHAMA", "SHASTA", "SOLANO",
}

STATUS_ORDER = ["Failing", "At-Risk", "Potentially At-Risk", "Not At-Risk", "Not Assessed"]
STATUS_COLORS = {
    "Failing": "#dc2626",
    "At-Risk": "#f97316",
    "Potentially At-Risk": "#eab308",
    "Not At-Risk": "#16a34a",
    "Not Assessed": "#94a3b8",
}


def fetch_safer_csv(refresh: bool = False) -> Path:
    if RAW_CSV.exists() and not refresh:
        return RAW_CSV
    meta = requests.get(
        "https://data.ca.gov/api/3/action/resource_show",
        params={"id": SAFER_RESOURCE_ID},
        timeout=25,
    ).json()
    dl_url = meta["result"]["url"]
    r = requests.get(dl_url, timeout=60)
    r.raise_for_status()
    RAW_CSV.write_bytes(r.content)
    return RAW_CSV


def clean_num(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def analyze_ca_safer(refresh: bool = False) -> dict:
    csv_path = fetch_safer_csv(refresh=refresh)
    df = pd.read_csv(csv_path, low_memory=False)
    total_raw = len(df)

    df["lat"] = clean_num(df["LATITUDE_MEASURE"])
    df["lon"] = clean_num(df["LONGITUDE_MEASURE"])
    df["pop"] = clean_num(df["POPULATION"]).fillna(0).astype(int)
    df["conns"] = clean_num(df["SERVICE_CONNECTIONS"]).fillna(0).astype(int)
    df["mhi"] = clean_num(df["MHI"])
    df["ces_score"] = clean_num(df["CALENVIRO_SCREEN_SCORE"])
    df["wq_score"] = clean_num(df["WATER_QUALITY_SCORE"])
    df["total_risk"] = clean_num(df["TOTAL_WEIGHTED_RISK_SCORE_BEFORE_DIVIDING_BY_CATEGORY_COUNT"])
    df["county_clean"] = df["COUNTY"].fillna("UNKNOWN").astype(str).str.strip().str.upper()
    df["status"] = df["FINAL_SAFER_STATUS"].fillna("Not Assessed").astype(str).str.strip()
    df["primary_mcl"] = df["PRIMARY_MCL_VIOLATION"].fillna("NO").astype(str).str.strip().str.upper() == "YES"
    df["analytes_raw"] = df["PRIMARY_ANALYTES"].fillna("").astype(str).str.strip()
    df["econ_status"] = df["SERVICE_AREA_ECONOMIC_STATUS"].fillna("Unknown").astype(str).str.strip()
    df["sgma_overdraft"] = (
        df["CRITICALLY_OVERDRAFTED_GROUNDWATER_BASIN_RISK_LEVEL"]
        .fillna("NONE").astype(str).str.strip().str.upper().isin(["HIGH", "MEDIUM"])
    )
    df["in_central_valley"] = df["county_clean"].isin(CENTRAL_VALLEY_COUNTIES)

    # Filter valid California geographic bounding box for clean spatial geometry
    valid_geo = df["lat"].between(32.3, 42.2) & df["lon"].between(-124.6, -114.0)
    dropped_geo = int((~valid_geo).sum())
    df_geo = df[valid_geo].copy().reset_index(drop=True)

    # Build WGS84 GeoDataFrame and project to EPSG:3310 (California Albers Equal Area, meters)
    gdf_wgs = gpd.GeoDataFrame(
        df_geo,
        geometry=[Point(xy) for xy in zip(df_geo["lon"], df_geo["lat"])],
        crs="EPSG:4326",
    )
    gdf_albers = gdf_wgs.to_crs("EPSG:3310")

    # Metric Spatial Proximity Analysis (EPSG:3310):
    # Distance to nearest failing system & count of failing systems within 25 km (consolidation potential)
    coords_all = np.column_stack([gdf_albers.geometry.x.to_numpy(), gdf_albers.geometry.y.to_numpy()])
    fail_mask = (gdf_albers["status"] == "Failing").to_numpy()
    coords_fail = coords_all[fail_mask]

    tree_fail = cKDTree(coords_fail)
    dists_m, _ = tree_fail.query(coords_all, k=1)
    # For failing systems themselves, compute distance to *another* failing system (k=2)
    dists_k2, _ = tree_fail.query(coords_fail, k=2)
    nearest_other_fail_km = dists_m / 1000.0
    nearest_other_fail_km[fail_mask] = dists_k2[:, 1] / 1000.0

    # Count failing systems within 25 km radius (excluding self for failing systems)
    neighbors_25km = np.array([len(idx) for idx in tree_fail.query_ball_point(coords_all, r=25000.0)])
    neighbors_25km = np.where(fail_mask, np.maximum(0, neighbors_25km - 1), neighbors_25km)

    gdf_wgs["near_fail_km"] = np.round(nearest_other_fail_km, 2)
    gdf_wgs["fail_in_25km"] = neighbors_25km.astype(int)
    gdf_albers["near_fail_km"] = gdf_wgs["near_fail_km"]
    gdf_albers["fail_in_25km"] = gdf_wgs["fail_in_25km"]

    # Export ArcGIS Pro / QGIS-ready spatial layers (concise schema for clean DBF/SHP columns)
    export_cols = [
        "WATER_SYSTEM_NUMBER", "SYSTEM_NAME", "county_clean", "status", "pop", "conns",
        "primary_mcl", "analytes_raw", "ces_score", "mhi", "econ_status",
        "wq_score", "total_risk", "sgma_overdraft", "near_fail_km", "fail_in_25km", "geometry",
    ]
    shp_rename = {
        "WATER_SYSTEM_NUMBER": "pwsid",
        "SYSTEM_NAME": "sys_name",
        "county_clean": "county",
        "primary_mcl": "mcl_viol",
        "analytes_raw": "analytes",
        "ces_score": "ces_score",
        "econ_status": "econ_stat",
        "wq_score": "wq_score",
        "total_risk": "tot_risk",
        "sgma_overdraft": "sgma_ovdr",
        "near_fail_km": "n_fail_km",
        "fail_in_25km": "fail_25km",
    }

    gdf_export_albers = gdf_albers[export_cols].rename(columns=shp_rename)
    gdf_export_wgs = gdf_wgs[export_cols].rename(columns=shp_rename)

    # Full statewide exports
    gdf_export_albers.to_file(OUT_GIS / "ca_safer_2026_systems.gpkg", layer="ca_safer_2026", driver="GPKG")
    gdf_export_albers.to_file(OUT_GIS / "ca_safer_2026_systems.shp")
    gdf_export_wgs[gdf_export_wgs["status"].isin(["Failing", "At-Risk"])].to_file(
        OUT_GIS / "ca_safer_2026_failing_atrisk.geojson", driver="GeoJSON"
    )

    # Local Yolo County (UC Davis) dedicated GIS export
    yolo_albers = gdf_export_albers[gdf_export_albers["county"] == "YOLO"]
    yolo_wgs = gdf_export_wgs[gdf_export_wgs["county"] == "YOLO"]
    yolo_albers.to_file(OUT_GIS / "yolo_county_water_systems.shp")
    yolo_wgs.to_file(OUT_GIS / "yolo_county_water_systems.geojson", driver="GeoJSON")

    # 1. Statewide status KPIs
    status_counts = gdf_wgs["status"].value_counts().to_dict()
    status_pop = gdf_wgs.groupby("status")["pop"].sum().to_dict()
    failing_df = gdf_wgs[gdf_wgs["status"] == "Failing"]
    atrisk_df = gdf_wgs[gdf_wgs["status"] == "At-Risk"]
    highrisk_df = gdf_wgs[gdf_wgs["status"].isin(["Failing", "At-Risk"])]
    not_atrisk_df = gdf_wgs[gdf_wgs["status"] == "Not At-Risk"]

    # 2. Contaminant breakdown (parse semicolon-separated PRIMARY_ANALYTES)
    analyte_sys_counts = Counter()
    analyte_pop_sums = defaultdict(int)
    for _, row in gdf_wgs[gdf_wgs["primary_mcl"]].iterrows():
        parts = [p.strip() for p in row["analytes_raw"].split(";") if p.strip()]
        if not parts:
            parts = ["UNSPECIFIED MCL"]
        for a in set(parts):
            analyte_sys_counts[a] += 1
            analyte_pop_sums[a] += int(row["pop"])

    top_analytes = [
        {
            "analyte": a,
            "systems": int(cnt),
            "population": int(analyte_pop_sums[a]),
        }
        for a, cnt in analyte_sys_counts.most_common(12)
    ]

    # 3. County summary
    county_rows = []
    for county, grp in gdf_wgs.groupby("county_clean"):
        f_sub = grp[grp["status"] == "Failing"]
        ar_sub = grp[grp["status"] == "At-Risk"]
        county_rows.append({
            "county": county,
            "total_systems": int(len(grp)),
            "failing_systems": int(len(f_sub)),
            "at_risk_systems": int(len(ar_sub)),
            "failing_pop": int(f_sub["pop"].sum()),
            "at_risk_pop": int(ar_sub["pop"].sum()),
            "mcl_violations": int(grp["primary_mcl"].sum()),
            "median_ces": round(float(grp["ces_score"].median()), 2) if grp["ces_score"].notna().any() else None,
            "in_central_valley": bool(county in CENTRAL_VALLEY_COUNTIES),
        })
    county_rows.sort(key=lambda x: (-x["failing_systems"], -x["at_risk_systems"]))

    # 4. Environmental Justice & SGMA Statistical Hypothesis Tests (SciPy)
    ces_hr = highrisk_df["ces_score"].dropna()
    ces_ok = not_atrisk_df["ces_score"].dropna()
    u_ces, p_ces = stats.mannwhitneyu(ces_hr, ces_ok, alternative="greater")

    mhi_hr = highrisk_df["mhi"].dropna()
    mhi_ok = not_atrisk_df["mhi"].dropna()
    u_mhi, p_mhi = stats.mannwhitneyu(mhi_hr, mhi_ok, alternative="less")

    # Spearman correlation between CalEnviroScreen and Water Quality Risk Score
    valid_sp = gdf_wgs[["ces_score", "wq_score"]].dropna()
    rho_ces_wq, p_rho = stats.spearmanr(valid_sp["ces_score"], valid_sp["wq_score"])

    # Chi-Square test: SGMA Critically Overdrafted Basins vs Failing/At-Risk Status
    assessed = gdf_wgs[gdf_wgs["status"] != "Not Assessed"].copy()
    assessed["is_hr"] = assessed["status"].isin(["Failing", "At-Risk"])
    ct_sgma = pd.crosstab(assessed["sgma_overdraft"], assessed["is_hr"])
    chi2_sgma, p_sgma, _, _ = stats.chi2_contingency(ct_sgma)
    sgma_hr_rate = 100.0 * float(assessed[assessed["sgma_overdraft"]]["is_hr"].mean())
    nonsgma_hr_rate = 100.0 * float(assessed[~assessed["sgma_overdraft"]]["is_hr"].mean())

    # Central Valley share of statewide failing systems
    cv_fail_cnt = int(failing_df["in_central_valley"].sum())
    cv_fail_pct = round(100.0 * cv_fail_cnt / max(len(failing_df), 1), 1)
    # Consolidation clusters: failing systems within 10 km of another failing system
    consol_candidates = int((failing_df["near_fail_km"] <= 10.0).sum())

    ej_stats = {
        "ces_failing_atrisk_median": round(float(ces_hr.median()), 2),
        "ces_not_atrisk_median": round(float(ces_ok.median()), 2),
        "ces_mannwhitney_u": round(float(u_ces), 1),
        "ces_p_value": float(p_ces),
        "mhi_failing_atrisk_median": round(float(mhi_hr.median()), 0),
        "mhi_not_atrisk_median": round(float(mhi_ok.median()), 0),
        "mhi_mannwhitney_u": round(float(u_mhi), 1),
        "mhi_p_value": float(p_mhi),
        "spearman_ces_vs_wq_rho": round(float(rho_ces_wq), 3),
        "spearman_p_value": float(p_rho),
        "sgma_overdraft_highrisk_pct": round(sgma_hr_rate, 1),
        "sgma_nonoverdraft_highrisk_pct": round(nonsgma_hr_rate, 1),
        "sgma_chi2": round(float(chi2_sgma), 2),
        "sgma_p_value": float(p_sgma),
        "central_valley_failing_systems": cv_fail_cnt,
        "central_valley_failing_share_pct": cv_fail_pct,
        "failing_within_10km_of_peer": consol_candidates,
        "median_dist_between_failing_km": round(float(failing_df["near_fail_km"].median()), 2),
    }

    # 5. Yolo County (UC Davis) local spotlight
    yolo_df = gdf_wgs[gdf_wgs["county_clean"] == "YOLO"].sort_values(
        by=["status", "pop"], ascending=[True, False]
    )
    yolo_spotlight = [
        {
            "pwsid": r["WATER_SYSTEM_NUMBER"],
            "name": r["SYSTEM_NAME"],
            "status": r["status"],
            "pop": int(r["pop"]),
            "analytes": r["analytes_raw"] or "None (Risk/Infrastructure)",
            "ces_score": round(float(r["ces_score"]), 1) if pd.notna(r["ces_score"]) else None,
            "mhi": int(r["mhi"]) if pd.notna(r["mhi"]) else None,
        }
        for _, r in yolo_df.iterrows()
    ]

    # 6. Build Publication Figures
    make_ca_figures(gdf_albers, gdf_wgs, top_analytes, county_rows, ej_stats)

    # 7. Compact interactive dashboard JSON (include ALL Failing, At-Risk, Potentially At-Risk + all Yolo systems!)
    map_df = gdf_wgs[
        gdf_wgs["status"].isin(["Failing", "At-Risk", "Potentially At-Risk"]) | (gdf_wgs["county_clean"] == "YOLO")
    ].copy()
    map_points = []
    for _, r in map_df.iterrows():
        map_points.append({
            "id": str(r["WATER_SYSTEM_NUMBER"]),
            "n": str(r["SYSTEM_NAME"]),
            "c": str(r["county_clean"]),
            "s": str(r["status"]),
            "p": int(r["pop"]),
            "lat": round(float(r["lat"]), 4),
            "lon": round(float(r["lon"]), 4),
            "mcl": bool(r["primary_mcl"]),
            "a": str(r["analytes_raw"]),
            "ces": round(float(r["ces_score"]), 1) if pd.notna(r["ces_score"]) else None,
            "mhi": int(r["mhi"]) if pd.notna(r["mhi"]) else None,
            "sgma": bool(r["sgma_overdraft"]),
            "nfk": float(r["near_fail_km"]),
            "f25": int(r["fail_in_25km"]),
            "wq": round(float(r["wq_score"]), 1) if pd.notna(r["wq_score"]) else None,
        })

    summary = {
        "source": "California State Water Resources Control Board (SWRCB) SAFER 2026 Risk Assessment (data.ca.gov)",
        "total_systems_raw": total_raw,
        "total_systems_mapped": int(len(gdf_wgs)),
        "dropped_invalid_geo": dropped_geo,
        "status_counts": {k: int(status_counts.get(k, 0)) for k in STATUS_ORDER},
        "status_population": {k: int(status_pop.get(k, 0)) for k in STATUS_ORDER},
        "primary_mcl_violation_systems": int(gdf_wgs["primary_mcl"].sum()),
        "top_analytes": top_analytes,
        "top_counties": county_rows[:15],
        "all_counties_list": sorted(gdf_wgs["county_clean"].unique().tolist()),
        "ej_stats": ej_stats,
        "yolo_spotlight": yolo_spotlight,
        "map_points": map_points,
    }
    with open(OUT_DATA / "ca_safer_dashboard.json", "w", encoding="utf-8") as f:
        json.dump(summary, f)

    print("=== HydroScope Module 2: CA SWRCB SAFER 2026 Summary ===")
    print(f"Mapped {len(gdf_wgs)} / {total_raw} CA Public Water Systems (dropped_geo={dropped_geo})")
    print("Status counts:", summary["status_counts"])
    print("Failing pop:", f"{summary['status_population']['Failing']:,}", "| At-Risk pop:", f"{summary['status_population']['At-Risk']:,}")
    print("Top 6 Primary MCL Analytes:", [(x["analyte"], x["systems"]) for x in top_analytes[:6]])
    print("EJ & SGMA Stats:", json.dumps(ej_stats, indent=2))
    print(f"Exported ArcGIS-ready shapefiles & GPKG to {OUT_GIS}")
    return summary


def make_ca_figures(gdf_albers, gdf_wgs, top_analytes, county_rows, ej_stats):
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
    })

    # Figure 3: Spatial Map in EPSG:3310 California Albers (Statewide + Central Valley Zoom)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 7.2), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    draw_order = ["Not Assessed", "Not At-Risk", "Potentially At-Risk", "At-Risk", "Failing"]
    sizes = {"Not Assessed": 6, "Not At-Risk": 9, "Potentially At-Risk": 14, "At-Risk": 20, "Failing": 34}
    alphas = {"Not Assessed": 0.30, "Not At-Risk": 0.35, "Potentially At-Risk": 0.65, "At-Risk": 0.78, "Failing": 0.92}

    for ax, title, zoom in [
        (ax1, f"Statewide California SAFER 2026 Status\n({len(gdf_albers):,} Mapped Public Water Systems, EPSG:3310 Albers)", False),
        (ax2, "Central Valley & Yolo County (UC Davis) Hotspot\n(High-Density Consolidation & SGMA Overdraft Corridor)", True),
    ]:
        ax.set_facecolor("#f8fafc")
        for st in draw_order:
            sub = gdf_albers[gdf_albers["status"] == st]
            ax.scatter(
                sub.geometry.x / 1000.0,
                sub.geometry.y / 1000.0,
                s=sizes[st] * (1.5 if zoom else 1.0),
                c=STATUS_COLORS[st],
                alpha=alphas[st],
                edgecolors="#0f172a" if st == "Failing" else "none",
                linewidths=0.35 if st == "Failing" else 0.0,
                label=f"{st} ({len(sub):,})",
                zorder=draw_order.index(st) + 2,
            )

        # Highlight UC Davis coordinate on zoom map
        ucd = gdf_albers[gdf_albers["SYSTEM_NAME"].astype(str).str.contains("UC - DAVIS", case=False, na=False)]
        if len(ucd):
            ux = float(ucd.geometry.x.iloc[0]) / 1000.0
            uy = float(ucd.geometry.y.iloc[0]) / 1000.0
            ax.scatter([ux], [uy], s=140, marker="*", color="#1d4ed8", edgecolor="#ffffff", lw=0.9, zorder=10)
            if zoom:
                ax.annotate(
                    "UC Davis (At-Risk)\n& Yolo Nitrate Failing Sites",
                    (ux, uy),
                    xytext=(16, 18),
                    textcoords="offset points",
                    fontsize=8.2,
                    fontweight="bold",
                    color="#1e3a8a",
                    arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.2),
                    bbox=dict(boxstyle="round,pad=0.25", fc="#eff6ff", ec="#3b82f6", lw=0.8),
                    zorder=11,
                )

        if zoom:
            ax.set_xlim(-220, 180)
            ax.set_ylim(-360, 180)
        else:
            ax.set_xlim(-400, 560)
            ax.set_ylim(-640, 480)
            # Draw zoom box on statewide map
            rect = mpatches.Rectangle((-220, -360), 400, 540, fill=False, ec="#1d4ed8", lw=1.5, ls="--", zorder=9)
            ax.add_patch(rect)

        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("California Albers Easting (km)", fontsize=9)
        ax.set_ylabel("California Albers Northing (km)", fontsize=9)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10, color="#0f172a")
        ax.grid(True, ls="--", alpha=0.32)
        if not zoom:
            ax.legend(loc="upper right", fontsize=8.3, frameon=True, facecolor="#ffffff", framealpha=0.92)

    fig.suptitle("HydroScope — California SWRCB SAFER 2026 Spatial Water Compliance Analysis", fontsize=13.5, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(OUT_FIG / "ca_safer_spatial_map.png", dpi=220)
    plt.close(fig)

    # Figure 4: Regulatory Contaminants, Top Counties & Environmental Justice Boxplot
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.4), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    # Panel A: Top Primary MCL Violating Analytes
    ax = axes[0]
    top8 = top_analytes[:8][::-1]
    pretty_map = {
        "NITRATE": "Nitrate (NO3-N)",
        "ARSENIC": "Arsenic (As)",
        "1,2,3-TRICHLOROPROPANE": "1,2,3-TCP",
        "COMBINED URANIUM": "Combined Uranium",
        "TTHM": "TTHM (DBP)",
        "TOTAL HALOACETIC ACIDS (HAA5)": "HAA5 (DBP)",
        "FLUORIDE": "Fluoride",
        "GROSS ALPHA PARTICLE ACTIVITY": "Gross Alpha",
    }
    labels_a = [pretty_map.get(x["analyte"], x["analyte"].title()) for x in top8]
    vals_a = [x["systems"] for x in top8]
    bars = ax.barh(labels_a, vals_a, color="#dc2626", alpha=0.86, edgecolor="#7f1d1d", lw=0.7)
    for b, v in zip(bars, vals_a):
        ax.text(v + 1.2, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=8.5, fontweight="bold", color="#0f172a")
    ax.set_title("Top Primary MCL Violations (Systems)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Number of Violating Public Water Systems")
    ax.set_xlim(0, max(vals_a) * 1.18)
    ax.grid(axis="x", ls="--", alpha=0.35)

    # Panel B: Top 10 Counties by Failing Systems
    ax = axes[1]
    top10c = county_rows[:10][::-1]
    c_lbls = [c["county"].title() for c in top10c]
    c_fail = [c["failing_systems"] for c in top10c]
    c_colors = ["#b91c1c" if c["in_central_valley"] else "#64748b" for c in top10c]
    bars2 = ax.barh(c_lbls, c_fail, color=c_colors, alpha=0.88, edgecolor="#0f172a", lw=0.6)
    for b, v in zip(bars2, c_fail):
        ax.text(v + 0.8, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=8.5, fontweight="bold")
    ax.set_title("Top 10 Counties by Failing Water Systems", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Failing Systems (Red = Central Valley)")
    ax.set_xlim(0, max(c_fail) * 1.18)
    ax.grid(axis="x", ls="--", alpha=0.35)

    # Panel C: Environmental Justice — CalEnviroScreen Score by SAFER Status
    ax = axes[2]
    groups = [
        gdf_wgs[gdf_wgs["status"] == "Not At-Risk"]["ces_score"].dropna().to_numpy(),
        gdf_wgs[gdf_wgs["status"] == "At-Risk"]["ces_score"].dropna().to_numpy(),
        gdf_wgs[gdf_wgs["status"] == "Failing"]["ces_score"].dropna().to_numpy(),
    ]
    bp = ax.boxplot(
        groups,
        tick_labels=["Not At-Risk", "At-Risk", "Failing"],
        patch_artist=True,
        showfliers=False,
        medianprops=dict(color="#0f172a", lw=2.0),
    )
    for patch, col in zip(bp["boxes"], ["#86efac", "#fdba74", "#fca5a5"]):
        patch.set_facecolor(col)
        patch.set_edgecolor("#334155")
    p_str = "p < 1e-10" if ej_stats["ces_p_value"] < 1e-10 else f"p = {ej_stats['ces_p_value']:.2e}"
    ax.text(
        0.5, 0.94,
        f"Mann-Whitney U ({p_str})\nMedian CES: {ej_stats['ces_failing_atrisk_median']} vs {ej_stats['ces_not_atrisk_median']}\nSGMA Overdraft High-Risk: {ej_stats['sgma_overdraft_highrisk_pct']}% vs {ej_stats['sgma_nonoverdraft_highrisk_pct']}%",
        transform=ax.transAxes,
        ha="center", va="top", fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.3", fc="#fefce8", ec="#ca8a04", lw=0.8),
    )
    ax.set_title("Environmental Justice: CalEnviroScreen Burden", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("CalEnviroScreen Score (Higher = Greater Burden)")
    ax.set_ylim(0, 92)
    ax.grid(axis="y", ls="--", alpha=0.35)

    fig.suptitle("HydroScope — California Drinking Water Contaminants, County Hotspots & Equity Analysis", fontsize=13, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_FIG / "ca_safer_compliance_summary.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="HydroScope CA SWRCB SAFER 2026 GIS Analysis")
    parser.add_argument("--refresh", action="store_true", help="Re-download latest SAFER CSV from data.ca.gov")
    args = parser.parse_args()
    analyze_ca_safer(refresh=args.refresh)
