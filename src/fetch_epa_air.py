"""
AtmoScope — Module 0: Official U.S. EPA AirData (AQS) & Open-Meteo ERA5 Data Acquisition
Fetches official regulatory daily PM2.5 (Parameter 88101) and 8-Hour Ozone (Parameter 44201)
archives from aqs.epa.gov for:
  - 2020 (California historic megafire benchmark: August Complex, LNU Lightning, Creek Fire)
  - 2023, 2024, 2025 (Current complete 3-year EPA NAAQS Design Value attainment window)
Filters strictly to California (State Code == '06') and caches clean CSVs locally.
Also fetches Open-Meteo ERA5 daily meteorology for UC Davis (Yolo County) and Fresno.
"""

from __future__ import annotations

import concurrent.futures
import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "air"
DATA_DIR.mkdir(parents=True, exist_ok=True)

YEARS = [2020, 2023, 2024, 2025]
KEEP_COLS = [
    "State Code",
    "County Code",
    "Site Num",
    "POC",
    "Latitude",
    "Longitude",
    "Date Local",
    "Arithmetic Mean",
    "1st Max Value",
    "AQI",
    "Local Site Name",
    "County Name",
    "City Name",
    "CBSA Name",
]


def download_ca_epa_year(param_code: str, year: int) -> pd.DataFrame:
    url = f"https://aqs.epa.gov/aqsweb/airdata/daily_{param_code}_{year}.zip"
    print(f"  Fetching {url} ...")
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        csv_name = zf.namelist()[0]
        with zf.open(csv_name) as f:
            chunks = []
            for chunk in pd.read_csv(
                f,
                usecols=lambda c: c in KEEP_COLS,
                dtype={"State Code": str, "County Code": str, "Site Num": str},
                chunksize=100_000,
                low_memory=False,
            ):
                ca = chunk[chunk["State Code"].str.zfill(2) == "06"]
                if len(ca):
                    chunks.append(ca)
    df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(columns=KEEP_COLS)
    df["Year"] = year
    print(f"  -> param={param_code} year={year}: {len(df):,} California daily monitor records")
    return df


def fetch_era5_station(name: str, lat: float, lon: float) -> pd.DataFrame:
    frames = []
    for start, end in [("2020-01-01", "2020-12-31"), ("2023-01-01", "2025-12-31")]:
        r = requests.get(
            "https://archive-api.open-meteo.com/v1/archive",
            params={
                "latitude": lat,
                "longitude": lon,
                "start_date": start,
                "end_date": end,
                "daily": ",".join([
                    "temperature_2m_max",
                    "temperature_2m_mean",
                    "relative_humidity_2m_mean",
                    "wind_speed_10m_max",
                    "wind_speed_10m_mean",
                    "wind_direction_10m_dominant",
                    "shortwave_radiation_sum",
                    "precipitation_sum",
                ]),
                "timezone": "America/Los_Angeles",
            },
            timeout=45,
        )
        r.raise_for_status()
        d = r.json()["daily"]
        sub = pd.DataFrame(d)
        sub["station"] = name
        frames.append(sub)
    out = pd.concat(frames, ignore_index=True)
    print(f"  -> ERA5 {name}: {len(out):,} daily weather rows")
    return out


def main(force: bool = False):
    pm_path = DATA_DIR / "ca_pm25_epa_aqs.csv"
    o3_path = DATA_DIR / "ca_ozone_epa_aqs.csv"
    met_path = DATA_DIR / "ca_era5_meteorology.csv"

    if force or not pm_path.exists():
        print("=== Downloading U.S. EPA AirData PM2.5 (88101) for CA ===")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            dfs = list(ex.map(lambda y: download_ca_epa_year("88101", y), YEARS))
        pm_df = pd.concat(dfs, ignore_index=True)
        pm_df.to_csv(pm_path, index=False)
        print(f"Saved {pm_path} ({len(pm_df):,} rows)")
    else:
        print(f"Using cached {pm_path}")

    if force or not o3_path.exists():
        print("=== Downloading U.S. EPA AirData 8-Hour Ozone (44201) for CA ===")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            dfs = list(ex.map(lambda y: download_ca_epa_year("44201", y), YEARS))
        o3_df = pd.concat(dfs, ignore_index=True)
        o3_df.to_csv(o3_path, index=False)
        print(f"Saved {o3_path} ({len(o3_df):,} rows)")
    else:
        print(f"Using cached {o3_path}")

    if force or not met_path.exists():
        print("=== Downloading Open-Meteo ERA5 Daily Meteorology (Davis & Fresno) ===")
        davis = fetch_era5_station("Davis_UCD", 38.5382, -121.7617)
        fresno = fetch_era5_station("Fresno", 36.7468, -119.7726)
        met = pd.concat([davis, fresno], ignore_index=True)
        met.to_csv(met_path, index=False)
        print(f"Saved {met_path} ({len(met):,} rows)")
    else:
        print(f"Using cached {met_path}")


if __name__ == "__main__":
    main()
