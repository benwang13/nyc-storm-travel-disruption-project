"""Make FAKE data shaped like the real downloads, to test the pipeline offline.

    python tests/make_fake_data.py tests/fake_raw [--wide]
    python src/analyze.py --raw tests/fake_raw --out tests/fake_results

Nothing made here is real. Never put these figures in the write-up.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
out = Path(sys.argv[1])
wide = "--wide" in sys.argv
out.mkdir(parents=True, exist_ok=True)
days = pd.date_range("2021-10-01", "2026-12-20", freq="D")

# weather: mostly dry, a few fake storms
stations = ["USW00094728", "USW00094789", "USW00014732", "USW00014734"]
rain = rng.gamma(0.3, 0.5, len(days)) * (rng.random(len(days)) < 0.3)
storm_idx = rng.choice(np.arange(100, len(days)), 14, replace=False)
rain[storm_idx] = rng.uniform(2, 6, len(storm_idx))
snow = np.zeros(len(days))
winter = np.where(days.month.isin([1, 2]))[0]
snow_idx = rng.choice(winter, 4, replace=False)
snow[snow_idx] = rng.uniform(4, 12, 4)
rows = []
for s in stations:
    f = rng.uniform(0.6, 1.2, len(days))
    rows.append(pd.DataFrame({"STATION": s, "DATE": days.strftime("%Y-%m-%d"),
                              "PRCP": np.round(rain * f, 2), "SNOW": np.round(snow * f, 1),
                              "SNWD": 0, "AWND": 8.0, "WSF2": 25.0}))
pd.concat(rows).to_csv(out / "weather_daily.csv", index=False)

long_days = pd.date_range("1900-01-01", "2026-12-20", freq="D")
trend = 1 + (long_days.year - 1900) / 300
lr = rng.gamma(0.3, 0.5, len(long_days)) * (rng.random(len(long_days)) < 0.3) * trend
pd.DataFrame({"STATION": stations[0], "DATE": long_days.strftime("%Y-%m-%d"),
              "PRCP": np.round(lr * 3, 2)}).to_csv(out / "central_park_precip_long.csv", index=False)

# MTA: weekly pattern + noise, cut on fake storm days
impact = 1 - np.clip(rain / 12 + snow / 25, 0, 0.6)
weekly = np.where(days.dayofweek < 5, 1.0, 0.65)
base = {"Subway": 3.6e6, "Bus": 1.3e6, "LIRR": 2.4e5, "MNR": 2.0e5, "BT": 9.5e5, "AAR": 3e4}
modes = {k: np.round(v * weekly * impact * rng.normal(1, 0.03, len(days))) for k, v in base.items()}
if wide:
    pd.DataFrame({"Date": days.strftime("%m/%d/%Y"),
                  "Subways: Total Estimated Ridership": modes["Subway"],
                  "Subways: % of Comparable Pre-Pandemic Day": 0.7,
                  "Buses: Total Estimated Ridersip": modes["Bus"],
                  "LIRR: Total Estimated Ridership": modes["LIRR"],
                  "Metro-North: Total Estimated Ridership": modes["MNR"],
                  "Bridges and Tunnels: Total Traffic": modes["BT"]}).to_csv(out / "mta_daily.csv", index=False)
else:
    pd.concat([pd.DataFrame({"Date": days.strftime("%Y-%m-%dT00:00:00.000"), "Mode": k, "Count": v})
               for k, v in modes.items()]).to_csv(out / "mta_daily.csv", index=False)

# Port Authority monthly
months = pd.date_range("2019-01-01", "2026-10-01", freq="MS")
pd.concat([pd.DataFrame({"Year": months.year, "Month": months.month, "Facility": fac,
                         "Total Volume": rng.normal(v, v * 0.04, len(months)).round()})
           for fac, v in {"GWB": 4.2e6, "Lincoln Tunnel": 1.6e6, "Holland Tunnel": 1.2e6}.items()]
          ).to_csv(out / "panynj_crossings_monthly.csv", index=False)
pd.concat([pd.DataFrame({"Year": months.year, "Month": months.strftime("%B"), "Airport Code": a,
                         "Type": t, "Passengers": rng.normal(v * m, v * 0.05, len(months)).round()})
           for a, v in {"JFK": 5.2e6, "EWR": 4.1e6, "LGA": 2.8e6}.items()
           for t, m in {"Domestic": 0.6, "International": 0.4, "Total": 1.0}.items()]
          ).to_csv(out / "panynj_air_passengers_monthly.csv", index=False)

# flights (daily per airport)
fl = []
for a, n in {"JFK": 650, "LGA": 550, "EWR": 600}.items():
    canc_rate = np.clip(0.015 + rain / 12 + snow / 20 + rng.normal(0, 0.005, len(days)), 0, 0.9)
    fl.append(pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "airport": a, "scheduled": n,
                            "cancelled": (n * canc_rate).round(), "mean_dep_delay_min": 15}))
pd.concat(fl).to_csv(out / "flights_daily_nyc.csv", index=False)
print("FAKE test data written to", out)
