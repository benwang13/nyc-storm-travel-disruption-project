"""Settings shared by the download and analysis scripts.

Change the numbers here, not inside the other scripts.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
RESULTS_DIR = ROOT / "results"
FIG_DIR = RESULTS_DIR / "figures"

# ---------------------------------------------------------------------------
# Study period. MTA daily data starts in March 2020, but 2020-2021 is dominated
# by the pandemic, so storms are only picked from 2022 onward ("recent storms").
# ---------------------------------------------------------------------------
DATA_START = "2021-10-01"   # a few months of lead-in so 2022 storms have a baseline
STORM_START = "2022-01-01"

# ---------------------------------------------------------------------------
# NOAA GHCN-Daily weather stations (NCEI Access Data Service, no API key needed)
# ---------------------------------------------------------------------------
STATIONS = {
    "USW00094728": "Central Park",
    "USW00094789": "JFK Airport",
    "USW00014732": "LaGuardia Airport",
    "USW00014734": "Newark Airport",
}
CENTRAL_PARK = "USW00094728"
LONG_RECORD_START = "1900-01-01"   # for the Central Park heavy-rain history figure

# A "storm day" is any day where at least one station had this much rain,
# or Central Park had this much snow. Flash floods are local, so the wettest
# station is used for rain.
STORM_RAIN_IN = 2.0
STORM_SNOW_IN = 4.0
MAX_STORMS = 12            # keep the biggest events after merging back-to-back days

# Days that count as "wet" are left out of other days' baselines.
WET_DAY_RAIN_IN = 0.5
WET_DAY_SNOW_IN = 1.0

# Baseline: median of the same weekday this many weeks before and after.
BASELINE_WEEKS = 4
MIN_BASELINE_DAYS = 4

# ---------------------------------------------------------------------------
# Travel data
# ---------------------------------------------------------------------------
# MTA Daily Ridership and Traffic: Beginning 2020 (NY Open Data id sayj-mze2).
MTA_URLS = [
    "https://data.ny.gov/api/v3/views/sayj-mze2/export.csv?accessType=DOWNLOAD",
]

# Port Authority of NY & NJ monthly datasets on NY Open Data
# (listed on data.gov as "Eastbound Tunnel and Bridge Traffic Monthly Volume"
# and "Air Passenger Traffic per Month").
PANYNJ_URLS = {
    "panynj_crossings_monthly":
        "https://data.ny.gov/api/v3/views/5uvq-7ebw/export.csv?accessType=DOWNLOAD",
    "panynj_air_passengers_monthly":
        "https://data.ny.gov/api/v3/views/8pkr-4b7t/export.csv?accessType=DOWNLOAD",
}

# Bureau of Transportation Statistics on-time data, one zip per month (~30 MB).
# Only flights departing the three Port Authority airports are kept.
BTS_URL = ("https://transtats.bts.gov/PREZIP/"
           "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip")
AIRPORTS = ["JFK", "LGA", "EWR"]
MAX_FLIGHT_MONTHS = 30

# Readable names for the MTA columns after cleaning.
MODE_LABELS = {
    "subway": "Subway",
    "bus": "Bus",
    "lirr": "LIRR",
    "metro_north": "Metro-North",
    "bridges_tunnels": "MTA bridges & tunnels",
    "access_a_ride": "Access-A-Ride",
    "commuter_rail": "LIRR + Metro-North",
}
MAIN_MODES = ["subway", "bus", "lirr", "metro_north", "bridges_tunnels"]

# Chart colors (validated categorical order, light background)
COLORS = {
    "subway": "#257de0",
    "bus": "#f47230",
    "lirr": "#00b894",
    "metro_north": "#f2a600",
    "bridges_tunnels": "#ee7fac",
    "flights": "#008a17",
}
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
RAIN = "#257de0"
SNOW = "#6a4ce2"
