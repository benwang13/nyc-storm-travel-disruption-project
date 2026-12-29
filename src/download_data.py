"""How the raw files in data/raw/ were downloaded (record and refresh only).

The raw data is already saved in data/raw/ (see data/raw/SOURCES.md), so you
only need this to refresh it with newer data.

    python src/download_data.py              # weather, MTA, Port Authority
    python src/download_data.py --flights    # also BTS flights for storm months

All sources are free and need no account or API key. Files that are already
downloaded are skipped; pass --refresh to fetch them again.
"""
import argparse
import io
import sys
import time
import zipfile
from datetime import date

import pandas as pd
import requests

import config as C

HEADERS = {"User-Agent": "storm-travel-project (public data research)"}


def get(url, tries=4, timeout=180, stream=False):
    for i in range(tries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout, stream=stream)
            if r.status_code == 200:
                return r
            print(f"  HTTP {r.status_code} for {url}")
            if r.status_code in (400, 403, 404):
                return None
        except requests.RequestException as e:
            print(f"  {type(e).__name__}: {e}")
        time.sleep(3 * (i + 1))
    return None


def save_text(text, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(f"  saved {path.relative_to(C.ROOT)} ({len(text) / 1e6:.1f} MB)")


# ---------------------------------------------------------------- weather
def ncei_url(stations, start, end, types):
    return ("https://www.ncei.noaa.gov/access/services/data/v1"
            f"?dataset=daily-summaries&stations={','.join(stations)}"
            f"&startDate={start}&endDate={end}&dataTypes={','.join(types)}"
            "&format=csv&units=standard&includeAttributes=false")


def download_weather(refresh=False):
    today = date.today().isoformat()
    jobs = [
        ("weather_daily.csv", list(C.STATIONS), C.DATA_START, today,
         ["PRCP", "SNOW", "SNWD", "AWND", "WSF2"]),
        ("central_park_precip_long.csv", [C.CENTRAL_PARK], C.LONG_RECORD_START, today,
         ["PRCP"]),
    ]
    for name, stations, start, end, types in jobs:
        path = C.RAW_DIR / name
        if path.exists() and not refresh:
            print(f"  {name} already here")
            continue
        print(f"NOAA {name} ...")
        r = get(ncei_url(stations, start, end, types))
        if r is None:
            sys.exit(f"Could not download {name} from NOAA NCEI.")
        save_text(r.text, path)


# ---------------------------------------------------------------- MTA
def download_mta(refresh=False):
    path = C.RAW_DIR / "mta_daily.csv"
    if path.exists() and not refresh:
        print("  mta_daily.csv already here")
        return
    for url in C.MTA_URLS:
        print(f"MTA daily ridership: {url}")
        r = get(url)
        if r is not None and len(r.text) > 1000:
            save_text(r.text, path)
            return
    sys.exit("Could not download MTA daily ridership from data.ny.gov.")


# ---------------------------------------------------------------- Port Authority
def download_panynj(refresh=False):
    for name, url in C.PANYNJ_URLS.items():
        path = C.RAW_DIR / f"{name}.csv"
        if path.exists() and not refresh:
            print(f"  {name}.csv already here")
            continue
        print(f"Port Authority {name} ...")
        r = get(url)
        if r is None or len(r.text) < 200:
            print("  download failed, skipping (the analysis still runs)")
            continue
        save_text(r.text, path)


# ---------------------------------------------------------------- flights
def storm_months():
    """Months to download for the flight analysis: each storm +/- 4 weeks."""
    sys.path.insert(0, str(C.ROOT / "src"))
    from analyze import load_weather, pick_storms
    storms = pick_storms(load_weather(C.RAW_DIR))
    months = set()
    for d in storms["date"]:
        for offset in (-28, 0, 28):
            m = (d + pd.Timedelta(days=offset)).to_period("M")
            months.add((m.year, m.month))
    return sorted(months)[-C.MAX_FLIGHT_MONTHS:]


def download_flights(refresh=False):
    out = C.RAW_DIR / "flights_daily_nyc.csv"
    done = pd.read_csv(out) if out.exists() and not refresh else pd.DataFrame()
    have = set(pd.to_datetime(done["date"]).dt.to_period("M").astype(str)) if len(done) else set()
    parts = [done] if len(done) else []
    for year, month in storm_months():
        key = f"{year}-{month:02d}"
        if key in have:
            continue
        url = C.BTS_URL.format(year=year, month=month)
        print(f"BTS flights {key} ...")
        r = get(url, timeout=600)
        if r is None:
            print("  not available yet (BTS posts data about 2-3 months late), skipping")
            continue
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
            with z.open(name) as f:
                df = pd.read_csv(f, usecols=["FlightDate", "Origin", "Cancelled", "DepDelayMinutes"],
                                 low_memory=False)
        df = df[df["Origin"].isin(C.AIRPORTS)]
        daily = (df.groupby(["FlightDate", "Origin"])
                   .agg(scheduled=("Cancelled", "size"),
                        cancelled=("Cancelled", "sum"),
                        mean_dep_delay_min=("DepDelayMinutes", "mean"))
                   .reset_index()
                   .rename(columns={"FlightDate": "date", "Origin": "airport"}))
        parts.append(daily)
        pd.concat(parts).to_csv(out, index=False)   # save as we go
        print(f"  kept {len(daily)} airport-days")
    if parts:
        print(f"  saved {out.relative_to(C.ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--flights", action="store_true", help="also download BTS flight data")
    ap.add_argument("--refresh", action="store_true", help="download again even if files exist")
    a = ap.parse_args()
    C.RAW_DIR.mkdir(parents=True, exist_ok=True)
    download_weather(a.refresh)
    download_mta(a.refresh)
    download_panynj(a.refresh)
    if a.flights:
        download_flights(a.refresh)
    print("Done. Next: open 01_process_data.ipynb, or run python src/analyze.py")
