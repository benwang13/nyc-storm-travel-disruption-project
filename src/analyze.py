"""How much did recent storms disrupt travel in the New York region?

    python src/analyze.py                       # uses data/raw/
    python src/analyze.py --raw tests/fake_raw --out tests/fake_results   # test run

Writes figures to results/figures/, tables to results/, and a plain-language
results/summary.md with every number the write-up quotes.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pandas.tseries.holiday import USFederalHolidayCalendar

import config as C

# Named events. Only add a name here if a reliable source confirms the date.
KNOWN_STORMS = {
    "2023-09-29": "Flash flood (Ophelia remnants)",
}


# =============================================================== loading
def load_weather(raw=C.RAW_DIR):
    """Daily weather, one row per date: wettest-station rain, Central Park snow."""
    w = pd.read_csv(Path(raw) / "weather_daily.csv")
    w.columns = [c.strip().upper() for c in w.columns]
    w["DATE"] = pd.to_datetime(w["DATE"])
    for col in ["PRCP", "SNOW", "WSF2"]:
        if col not in w:
            w[col] = np.nan
        w[col] = pd.to_numeric(w[col], errors="coerce")
    rain = w.pivot_table(index="DATE", columns="STATION", values="PRCP", aggfunc="max")
    snow = w.pivot_table(index="DATE", columns="STATION", values="SNOW", aggfunc="max")
    gust = w.pivot_table(index="DATE", columns="STATION", values="WSF2", aggfunc="max")
    out = pd.DataFrame(index=rain.index)
    out["rain_max_in"] = rain.max(axis=1)
    out["wettest_station"] = rain.idxmax(axis=1, skipna=True).map(C.STATIONS)
    out["rain_cp_in"] = rain.get(C.CENTRAL_PARK)
    cp_snow = snow.get(C.CENTRAL_PARK)
    out["snow_in"] = cp_snow.fillna(snow.max(axis=1)) if cp_snow is not None else snow.max(axis=1)
    out["gust_max_mph"] = gust.max(axis=1)
    out.index.name = "date"
    full = pd.date_range(out.index.min(), out.index.max(), freq="D")
    return out.reindex(full).rename_axis("date")


def pick_storms(weather):
    """Biggest rain and snow days since STORM_START, back-to-back days merged."""
    w = weather[weather.index >= C.STORM_START].copy()
    hit = (w["rain_max_in"] >= C.STORM_RAIN_IN) | (w["snow_in"] >= C.STORM_SNOW_IN)
    days = w[hit].copy()
    if days.empty:
        return pd.DataFrame(columns=["date"])
    # group runs of consecutive days into one event
    event_id = (days.index.to_series().diff().dt.days.fillna(99) > 1).cumsum()
    rows = []
    for _, g in days.groupby(event_id.values):
        score = np.maximum(g["rain_max_in"].fillna(0) / C.STORM_RAIN_IN,
                           g["snow_in"].fillna(0) / C.STORM_SNOW_IN)
        d = score.idxmax()
        kind = "snow" if (g.loc[d, "snow_in"] or 0) / C.STORM_SNOW_IN >= \
            (g.loc[d, "rain_max_in"] or 0) / C.STORM_RAIN_IN else "rain"
        rows.append({
            "date": d,
            "kind": kind,
            "rain_max_in": g.loc[d, "rain_max_in"],
            "wettest_station": g.loc[d, "wettest_station"],
            "rain_cp_in": g.loc[d, "rain_cp_in"],
            "snow_in": g.loc[d, "snow_in"],
            "event_days": len(g),
            "event_rain_in": g["rain_max_in"].sum(),
            "score": float(score.max()),
        })
    s = pd.DataFrame(rows).sort_values("score", ascending=False).head(C.MAX_STORMS)
    s = s.sort_values("date").reset_index(drop=True)
    s["weekday"] = s["date"].dt.day_name()
    s["name"] = s["date"].dt.strftime("%Y-%m-%d").map(KNOWN_STORMS).fillna("")
    s["label"] = s.apply(_storm_label, axis=1)
    return s


def _storm_label(r):
    size = f'{r["snow_in"]:.0f}" snow' if r["kind"] == "snow" else f'{r["rain_max_in"]:.1f}" rain'
    return f'{r["date"]:%b %-d, %Y} ({r["date"]:%a}), {size}'


def _mode_key(name):
    t = str(name).lower().replace("_", " ")
    if "staten" in t or t.strip() == "sir":
        return "staten_island_rwy"
    if "subway" in t:
        return "subway"
    if "access" in t or t.strip() == "aar":
        return "access_a_ride"
    if "lirr" in t or "long island" in t:
        return "lirr"
    if ("metro" in t and "north" in t) or t.strip() == "mnr":
        return "metro_north"
    if "bridge" in t or "tunnel" in t or t.strip() in ("bt", "b&t"):
        return "bridges_tunnels"
    if "crz" in t:
        return "crz_entries"
    if "cbd" in t or "congestion" in t:
        return "cbd_entries"
    if "bus" in t:
        return "bus"
    return None


def load_mta(raw=C.RAW_DIR, verbose=True):
    """MTA daily ridership as a wide table: one column per mode."""
    m = pd.read_csv(Path(raw) / "mta_daily.csv", low_memory=False)
    m.columns = [c.strip().lower().replace(" ", "_") for c in m.columns]
    date_col = next(c for c in m.columns if "date" in c)
    m[date_col] = pd.to_datetime(m[date_col], errors="coerce").dt.normalize()
    mode_col = next((c for c in m.columns if c == "mode" or c.endswith("mode")), None)
    if mode_col:  # long format: date, mode, count
        num = [c for c in m.columns if c not in (date_col, mode_col)
               and pd.to_numeric(m[c].astype(str).str.replace(",", ""), errors="coerce").notna().mean() > 0.9]
        val_col = next((c for c in num if "count" in c or "ridership" in c or "traffic" in c), num[0])
        m["key"] = m[mode_col].map(_mode_key)
        m[val_col] = pd.to_numeric(m[val_col].astype(str).str.replace(",", ""), errors="coerce")
        if verbose:
            print("MTA modes found:", dict(zip(m[mode_col].unique(), map(_mode_key, m[mode_col].unique()))))
        wide = m.dropna(subset=["key"]).pivot_table(index=date_col, columns="key",
                                                     values=val_col, aggfunc="sum")
    else:  # wide format: one column per mode
        keep = {}
        for c in m.columns:
            if c == date_col or "comparable" in c or "%" in c or "pre_pandemic" in c:
                continue
            k = _mode_key(c)
            if k and k not in keep:
                keep[k] = c
        if verbose:
            print("MTA columns used:", keep)
        wide = m.set_index(date_col)[list(keep.values())].rename(columns={v: k for k, v in keep.items()})
        wide = wide.apply(lambda s: pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce"))
    wide = wide.sort_index()
    wide.index.name = "date"
    full = pd.date_range(wide.index.min(), wide.index.max(), freq="D")
    wide = wide.reindex(full).rename_axis("date")
    if {"lirr", "metro_north"} <= set(wide.columns):
        wide["commuter_rail"] = wide[["lirr", "metro_north"]].sum(axis=1, min_count=2)
    return wide


def load_flights(raw=C.RAW_DIR):
    p = Path(raw) / "flights_daily_nyc.csv"
    if not p.exists():
        return None
    f = pd.read_csv(p, parse_dates=["date"]).drop_duplicates(["date", "airport"])
    tot = f.groupby("date")[["scheduled", "cancelled"]].sum()
    wide = f.pivot_table(index="date", columns="airport", values=["scheduled", "cancelled"])
    out = pd.DataFrame(index=tot.index)
    out["all_cancel_pct"] = 100 * tot["cancelled"] / tot["scheduled"]
    out["all_scheduled"] = tot["scheduled"]
    for a in C.AIRPORTS:
        if ("scheduled", a) in wide:
            out[f"{a}_cancel_pct"] = 100 * wide[("cancelled", a)] / wide[("scheduled", a)]
    full = pd.date_range(out.index.min(), out.index.max(), freq="D")
    return out.reindex(full).rename_axis("date")


def load_monthly(path):
    """Port Authority monthly files: sum to one total per month.

    The column names differ between datasets, so this finds the year/month
    (or date) columns and a total column, and prints what it chose so you can
    check it against the dataset's data dictionary.
    """
    if not Path(path).exists():
        return None
    df = pd.read_csv(path, low_memory=False)
    cols = {c: c.strip().lower() for c in df.columns}
    df = df.rename(columns=cols)
    # drop subtotal rows if a text column marks them
    for c in df.select_dtypes(exclude="number").columns:
        vals = df[c].astype(str).str.lower()
        sub = vals.str.contains(r"\btotal\b|\ball\b")
        if sub.any() and not sub.all() and df[c].nunique() < 30:
            print(f"  {Path(path).name}: keeping only rows where '{c}' is a total")
            df = df[sub]
    year = next((c for c in df.columns if "year" in c), None)
    month = next((c for c in df.columns if "month" in c), None)
    if year and month:
        mon = pd.to_numeric(df[month], errors="coerce")
        if mon.isna().all():
            mon = pd.to_datetime(df[month].astype(str).str[:3], format="%b", errors="coerce").dt.month
        df["month_start"] = pd.to_datetime(dict(year=pd.to_numeric(df[year], errors="coerce"),
                                                month=mon, day=1), errors="coerce")
    else:
        dcol = next(c for c in df.columns if "date" in c or "period" in c)
        df["month_start"] = pd.to_datetime(df[dcol], errors="coerce").dt.to_period("M").dt.to_timestamp()
    skip = {year, month, "month_start"}
    numeric = {c: pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce")
               for c in df.columns if c not in skip}
    numeric = {c: s for c, s in numeric.items() if s.notna().mean() > 0.8}
    val = next((c for c in numeric if "total" in c), None) or max(numeric, key=lambda c: numeric[c].sum())
    print(f"  {Path(path).name}: using '{val}' summed by month")
    df["value"] = numeric[val]
    return df.groupby("month_start")["value"].sum(min_count=1).dropna()


# =============================================================== processing
def process(raw=C.RAW_DIR, processed=C.PROCESSED_DIR):
    """Clean the raw downloads into tidy daily tables in data/processed/.

    Raw files come in each source's own format (MTA is one row per day per
    mode, NOAA is one row per station per day, flights are per airport).
    The processed files are all one row per date, ready for analysis.
    """
    processed = Path(processed)
    processed.mkdir(parents=True, exist_ok=True)
    weather = load_weather(raw)
    mta = load_mta(raw)
    flights = load_flights(raw)
    storms = pick_storms(weather)
    weather.to_csv(processed / "weather_daily.csv")
    mta.to_csv(processed / "mta_daily.csv")
    storms.to_csv(processed / "storms.csv", index=False)
    if flights is not None:
        flights.to_csv(processed / "flights_daily.csv")
    print(f"Saved processed tables to {processed}")
    return weather, mta, flights, storms


def load_processed(processed=C.PROCESSED_DIR):
    processed = Path(processed)
    read = lambda name: pd.read_csv(processed / name, index_col="date", parse_dates=["date"])
    weather, mta = read("weather_daily.csv"), read("mta_daily.csv")
    flights = read("flights_daily.csv") if (processed / "flights_daily.csv").exists() else None
    storms = pd.read_csv(processed / "storms.csv", parse_dates=["date"]).fillna({"name": ""})
    return weather, mta, flights, storms


# =============================================================== baselines
def holidays(start="2019-01-01", end="2027-12-31"):
    h = set(USFederalHolidayCalendar().holidays(start, end))
    for y in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        h |= set(pd.date_range(f"{y}-12-23", f"{y + 1}-01-02"))     # holiday season
        thanks = [d for d in h if d.year == y and d.month == 11 and d.day >= 22]
        h |= {d + pd.Timedelta(days=1) for d in thanks}            # day after Thanksgiving
    return pd.DatetimeIndex(sorted(h))


def baseline(series, exclude):
    """Median of the same weekday 1..N weeks before and after, skipping excluded days."""
    s = series.copy()
    clean = s.where(~s.index.isin(exclude))
    shifts = [clean.shift(7 * k) for k in range(1, C.BASELINE_WEEKS + 1)] + \
             [clean.shift(-7 * k) for k in range(1, C.BASELINE_WEEKS + 1)]
    stack = pd.concat(shifts, axis=1)
    base = stack.median(axis=1)
    base[stack.notna().sum(axis=1) < C.MIN_BASELINE_DAYS] = np.nan
    return base


def anomalies(mta, weather, flights=None):
    wet = weather.index[(weather["rain_max_in"] >= C.WET_DAY_RAIN_IN) |
                        (weather["snow_in"] >= C.WET_DAY_SNOW_IN)]
    excl = holidays().union(wet)
    out = mta.copy()          # the daily counts themselves
    for col in mta.columns:
        b = baseline(mta[col], excl)
        out[f"{col}_base"] = b
        out[f"{col}_pct"] = 100 * (mta[col] / b - 1)
    if flights is not None:
        for col in [c for c in flights.columns if c.endswith("_cancel_pct")]:
            b = baseline(flights[col], excl)
            out = out.join(pd.DataFrame({f"{col}_base": b,
                                         f"{col}_excess": flights[col] - b}), how="outer")
    out = out.join(weather, how="left")
    out["holiday"] = out.index.isin(holidays())
    out["weekday"] = out.index.dayofweek < 5
    return out[out.index >= C.DATA_START]


# =============================================================== tables
def storm_table(storms, anom, modes):
    rows = []
    for _, s in storms.iterrows():
        r = {"date": s["date"].date(), "label": s["label"], "name": s["name"],
             "kind": s["kind"], "rain_max_in": s["rain_max_in"],
             "wettest_station": s["wettest_station"], "snow_in": s["snow_in"]}
        for m in modes:
            r[f"{m}_pct"] = anom.at[s["date"], f"{m}_pct"] if s["date"] in anom.index else np.nan
            # next day too: some storms hit overnight or late in the day
            nd = s["date"] + pd.Timedelta(days=1)
            r[f"{m}_next_day_pct"] = anom.at[nd, f"{m}_pct"] if nd in anom.index else np.nan
        if "all_cancel_pct_excess" in anom:
            r["flights_cancel_excess_pts"] = anom["all_cancel_pct_excess"].get(s["date"], np.nan)
            r["flights_cancel_pct"] = anom["all_cancel_pct"].get(s["date"], np.nan) \
                if "all_cancel_pct" in anom else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


RAIN_BINS = [0, 0.1, 0.5, 1.0, 2.0, 99]
RAIN_BIN_LABELS = ["Dry\n(<0.1\")", "0.1-0.5\"", "0.5-1\"", "1-2\"", "2\"+"]


def dose_response(anom, modes):
    d = anom[(anom.index >= C.STORM_START) & anom["weekday"] & ~anom["holiday"] &
             (anom["snow_in"].fillna(0) < C.WET_DAY_SNOW_IN)].copy()
    d["rain_bin"] = pd.cut(d["rain_max_in"], RAIN_BINS, right=False, labels=RAIN_BIN_LABELS)
    tab = d.groupby("rain_bin", observed=False)[[f"{m}_pct" for m in modes]].median()
    tab["n_days"] = d.groupby("rain_bin", observed=False).size().astype(int)
    slopes = {}
    for m in modes:
        x = d["rain_max_in"].clip(upper=4)
        y = d[f"{m}_pct"]
        ok = x.notna() & y.notna()
        if ok.sum() > 30:
            slopes[m] = np.polyfit(x[ok], y[ok], 1)[0]
    return tab, slopes


# =============================================================== figures
def style():
    plt.rcParams.update({
        "figure.dpi": 150, "savefig.dpi": 200, "savefig.bbox": "tight",
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.edgecolor": C.GRID,
        "axes.labelcolor": C.TEXT_2, "xtick.color": C.TEXT_2, "ytick.color": C.TEXT_2,
        "text.color": C.TEXT, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": C.GRID, "grid.linewidth": 0.6,
        "legend.frameon": False,
    })


PLOT_MODES = [("subway", "Subway"), ("bus", "Bus"),
              ("commuter_rail", "LIRR + Metro-North"),
              ("bridges_tunnels", "MTA bridges & tunnels (cars, trucks)")]
PLOT_COLORS = ["#257de0", "#f47230", "#00b894", "#ee7fac"]


def fig_timeline(anom, storms, out):
    d = anom[anom.index >= C.STORM_START]
    fig, ax = plt.subplots(figsize=(10, 4))
    normal = d[d["weekday"] & ~d["holiday"]]
    ax.scatter(normal.index, normal["subway_pct"], s=4, color="#c8c8c8", lw=0, label="Other weekdays")
    sd = d.loc[d.index.isin(storms["date"])]
    ax.scatter(sd.index, sd["subway_pct"], s=40, color=C.COLORS["subway"],
               edgecolor="white", lw=1.5, zorder=3, label="Storm days")
    for date, v in sd["subway_pct"].nsmallest(4).items():
        ax.annotate(f"{date:%b %-d, %Y}", (date, v), xytext=(6, -3), textcoords="offset points",
                    fontsize=8, color=C.TEXT)
    ax.axhline(0, color=C.TEXT_2, lw=0.8)
    ax.set_ylabel("Subway ridership vs. a normal\nday like it (%)")
    ax.set_title("Storm days stand out from ordinary day-to-day noise in subway ridership", pad=26)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, markerscale=1.5, borderaxespad=0.2)
    fig.savefig(out / "fig1_subway_timeline.png")
    plt.close(fig)


def fig_storm_impacts(table, out):
    t = table.sort_values("date", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 0.45 * len(t) + 1.6))
    offsets = np.linspace(-0.27, 0.27, len(PLOT_MODES))
    for (m, lab), col, off in zip(PLOT_MODES, PLOT_COLORS, offsets):
        if f"{m}_pct" not in t:
            continue
        ax.scatter(t[f"{m}_pct"], t.index + off, s=48, color=col, edgecolor="white",
                   lw=1.5, zorder=3, label=lab)
    ax.axvline(0, color=C.TEXT_2, lw=0.8)
    ax.set_yticks(t.index, t["label"] + np.where(t["name"] != "", "\n" + t["name"], ""))
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Change vs. the same weekday in the surrounding 4 weeks (%)")
    ax.set_title("How much each recent storm cut travel on the day it hit", pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=4, fontsize=9,
              handletextpad=0.2, columnspacing=1.2, borderaxespad=0.2)
    fig.savefig(out / "fig2_storm_impacts.png")
    plt.close(fig)


def fig_dose_response(tab, out):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(tab))
    for (m, lab), col in zip(PLOT_MODES, PLOT_COLORS):
        if f"{m}_pct" not in tab:
            continue
        y = tab[f"{m}_pct"].values
        ax.plot(x, y, color=col, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=lab)
    ax.legend(loc="lower left", fontsize=9)
    ax.axhline(0, color=C.TEXT_2, lw=0.8)
    ax.set_xticks(x, [f"{l}\n{n} days" for l, n in zip(tab.index, tab["n_days"])])
    ax.set_xlabel("Rain that day at the wettest NYC-area weather station (weekdays, 2022 onward)")
    ax.set_ylabel("Median change vs. a normal day (%)")
    ax.set_title("Travel dips a little on rainy weekdays and more on 2-inch days")
    fig.savefig(out / "fig3_rain_vs_travel.png")
    plt.close(fig)


def fig_biggest_storm(anom, mta, storms, out):
    if storms.empty:
        return None
    rain_storms = storms[storms["kind"] == "rain"]
    big = (rain_storms if len(rain_storms) else storms).sort_values("score").iloc[-1]
    d0 = big["date"]
    win = anom.loc[d0 - pd.Timedelta(days=10): d0 + pd.Timedelta(days=10)]
    fig, axes = plt.subplots(len(PLOT_MODES) + 1, 1, figsize=(8, 9), sharex=True,
                             gridspec_kw={"height_ratios": [0.7] + [1] * len(PLOT_MODES)})
    axes[0].bar(win.index, win["rain_max_in"], color=C.RAIN, width=0.8)
    axes[0].set_ylabel("Rain (in)")
    axes[0].set_title(f"A closer look: {big['label']}")
    for ax, (m, lab), col in zip(axes[1:], PLOT_MODES, PLOT_COLORS):
        if m not in mta:
            continue
        ax.plot(win.index, mta.loc[win.index, m] / 1e6, color=col, lw=2, marker="o", ms=4,
                label="Actual")
        ax.plot(win.index, win[f"{m}_base"] / 1e6, color=C.TEXT_2, lw=1.2, ls="--",
                label="Normal for that weekday")
        pct = win.at[d0, f"{m}_pct"]
        ax.set_ylabel("Millions")
        ax.set_title(f"{lab}: {pct:+.0f}% on the storm day", fontsize=10, fontweight="normal")
        ax.axvline(d0, color=C.GRID, lw=6, zorder=0)
    h, l = axes[1].get_legend_handles_labels()
    axes[0].legend(h, l, loc="upper left", fontsize=8)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    fig.tight_layout()
    fig.savefig(out / "fig4_biggest_storm_closeup.png")
    plt.close(fig)
    return big


def fig_flights(table, out):
    if "flights_cancel_excess_pts" not in table or table["flights_cancel_excess_pts"].isna().all():
        return
    t = table.dropna(subset=["flights_cancel_excess_pts"]).sort_values("date", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(t) + 1.4))
    ax.barh(t["label"], t["flights_cancel_excess_pts"], color=C.COLORS["flights"], height=0.55)
    for y, v in enumerate(t["flights_cancel_excess_pts"]):
        ax.text(v + 0.3, y, f"{v:+.0f} pts", va="center", fontsize=8)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Extra share of departures cancelled vs. a normal day (percentage points)")
    ax.set_title("Flight cancellations at JFK, LaGuardia and Newark on storm days")
    fig.savefig(out / "fig5_airport_cancellations.png")
    plt.close(fig)


def fig_monthly(series_by_name, storms, out):
    series_by_name = {k: v for k, v in series_by_name.items()
                      if v is not None and len(v) and v.index.max() >= pd.Timestamp(C.STORM_START)}
    if not series_by_name:
        return
    fig, axes = plt.subplots(len(series_by_name), 1, figsize=(9, 3 * len(series_by_name)),
                             sharex=True, squeeze=False)
    storm_months = storms["date"].dt.to_period("M").dt.to_timestamp().unique()
    for ax, (name, s) in zip(axes[:, 0], series_by_name.items()):
        s = s[s.index >= "2019-01-01"]
        ax.plot(s.index, s / 1e6, color=C.TEXT_2, lw=1.6)
        sm = s[s.index.isin(storm_months)]
        ax.scatter(sm.index, sm / 1e6, color=C.COLORS["subway"], s=36, zorder=3,
                   edgecolor="white", lw=1.5, label="Month with a big storm")
        ax.set_ylabel("Millions per month")
        ax.set_title(name)
    axes[0, 0].legend(loc="upper left")
    fig.savefig(out / "fig7_port_authority_monthly.png")
    plt.close(fig)


def heavy_rain_history(raw):
    p = Path(raw) / "central_park_precip_long.csv"
    if not p.exists():
        return None
    w = pd.read_csv(p)
    w.columns = [c.strip().upper() for c in w.columns]
    w["DATE"] = pd.to_datetime(w["DATE"])
    w["PRCP"] = pd.to_numeric(w["PRCP"], errors="coerce")
    w = w.dropna(subset=["PRCP"])
    w["decade"] = (w["DATE"].dt.year // 10) * 10
    g = w.groupby("decade").agg(days=("PRCP", "size"),
                                ge1=("PRCP", lambda s: (s >= 1).sum()),
                                ge2=("PRCP", lambda s: (s >= 2).sum()))
    g["years_of_data"] = g["days"] / 365.25
    g["ge1_per_year"] = g["ge1"] / g["years_of_data"]
    g["ge2_per_year"] = g["ge2"] / g["years_of_data"]
    return g


def fig_heavy_rain(g, out):
    if g is None:
        return
    fig, ax = plt.subplots(figsize=(9, 4))
    labels = [f"{d}s" for d in g.index]
    ax.bar(labels, g["ge2_per_year"], color=C.RAIN, width=0.7)
    if g["years_of_data"].iloc[-1] < 9.5:
        ax.text(len(g) - 1, g["ge2_per_year"].iloc[-1], f"{g['years_of_data'].iloc[-1]:.0f} yrs\nso far",
                ha="center", va="bottom", fontsize=8, color=C.TEXT_2)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Days per year with 2\"+ of rain")
    ax.set_title("Central Park: how often a 2-inch rain day happens, by decade")
    fig.savefig(out / "fig6_central_park_heavy_rain.png")
    plt.close(fig)


# =============================================================== summary
def fmt(v, unit="%", plus=True):
    if pd.isna(v):
        return "n/a"
    return f"{v:+.0f}{unit}" if plus else f"{v:.0f}{unit}"


def write_summary(out, storms, table, dose, slopes, big, monthly, history, flights_on):
    L = ["# Results (written by analyze.py)", "",
         "Every number here comes straight from the data in `data/raw/`. "
         "Re-run `python src/analyze.py` after new data comes in.", ""]
    L += [f"## {len(storms)} storms picked", "",
          f"Days since {C.STORM_START} with at least {C.STORM_RAIN_IN}\" of rain at one of "
          f"{len(C.STATIONS)} NOAA stations, or {C.STORM_SNOW_IN}\"+ of snow in Central Park. "
          "Back-to-back days count as one storm; the worst day is shown.", ""]
    head = "| Storm | Subway | Bus | LIRR + MNR | Bridges & tunnels |" + \
           (" Flights cancelled (extra pts) |" if flights_on else "")
    L += [head, "|" + "---|" * (head.count("|") - 1)]
    for _, r in table.iterrows():
        row = f"| {r['label']}{' — ' + r['name'] if r['name'] else ''} | " + " | ".join(
            fmt(r.get(f"{m}_pct")) for m in ["subway", "bus", "commuter_rail", "bridges_tunnels"]) + " |"
        if flights_on:
            row += f" {fmt(r.get('flights_cancel_excess_pts'), ' pts')} |"
        L.append(row)
    L.append("")
    weekday = table[pd.to_datetime(table["date"]).dt.dayofweek < 5]
    if len(weekday):
        L += [f"On the {len(weekday)} storms that hit on a weekday, subway ridership was a median "
              f"{fmt(weekday['subway_pct'].median())} and bridge and tunnel traffic "
              f"{fmt(weekday['bridges_tunnels_pct'].median())} vs. a normal day.", ""]
    L += ["## Rain vs. travel on every weekday", "",
          "| Rain that day | Days | Subway | Bus | LIRR + MNR | Bridges & tunnels |",
          "|---|---|---|---|---|---|"]
    for lab, r in dose.iterrows():
        L.append(f"| {lab.replace(chr(10), ' ')} | {int(r['n_days'])} | " + " | ".join(
            fmt(r.get(f"{m}_pct")) for m in ["subway", "bus", "commuter_rail", "bridges_tunnels"]) + " |")
    L += ["", "Straight-line fit, % change per inch of rain (rain capped at 4\"): " +
          ", ".join(f"{C.MODE_LABELS.get(m, m)} {v:+.1f}%" for m, v in slopes.items()), ""]
    if big is not None:
        L += [f"## Closest look: {big['label']}", "",
              f"Wettest station: {big['wettest_station']} ({big['rain_max_in']:.2f}\")."]
    stale = {k: v for k, v in (monthly or {}).items()
             if v is not None and v.index.max() < pd.Timestamp(C.STORM_START)}
    if stale:
        L += ["", "## Port Authority monthly totals", ""]
        for name, s in stale.items():
            L.append(f"- {name}: the public dataset ends in {s.index.max():%B %Y}, before any "
                     "storm studied here, so it is not used. The Port Authority's airports are "
                     "covered with daily BTS flight records instead.")
        monthly = {k: v for k, v in monthly.items() if k not in stale}
    if monthly:
        drop = weekday["bridges_tunnels_pct"].median() if len(weekday) else np.nan
        L += ["", "## Port Authority monthly totals", "",
              f"A storm day is one day out of about 30. A {fmt(drop)} one-day drop (the median "
              f"weekday storm for MTA bridges and tunnels) moves a monthly total by about "
              f"{fmt(drop / 30 if pd.notna(drop) else np.nan, '%')}. Compare that with how much "
              "these monthly totals normally move from one year to the next:", ""]
        for name, s in monthly.items():
            if s is None:
                continue
            yoy = (s / s.shift(12) - 1) * 100
            yoy = yoy[yoy.index >= C.STORM_START]
            L.append(f"- {name}: {len(s)} months, {s.index.min():%b %Y} to {s.index.max():%b %Y}. "
                     f"Typical change vs. the same month a year earlier since {C.STORM_START[:4]}: "
                     f"{yoy.abs().median():.1f}% (median, either direction).")
    if history is not None:
        L += ["", "## Central Park heavy-rain days by decade", "",
              "| Decade | Years of data | 1\"+ days per year | 2\"+ days per year |", "|---|---|---|---|"]
        for d, r in history.iterrows():
            L.append(f"| {d}s | {r['years_of_data']:.1f} | {r['ge1_per_year']:.1f} | {r['ge2_per_year']:.2f} |")
    (out / "summary.md").write_text("\n".join(L) + "\n")


# =============================================================== main
def main(raw, out):
    raw, out = Path(raw), Path(out)
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    style()
    processed = C.PROCESSED_DIR if out == Path(C.RESULTS_DIR) else out / "processed"
    weather, mta, flights, storms = process(raw, processed)
    print(f"{len(storms)} storms picked:")
    print(storms[["label", "wettest_station", "event_days"]].to_string(index=False))
    anom = anomalies(mta, weather, flights)
    if flights is not None:
        anom["all_cancel_pct"] = flights["all_cancel_pct"]
    modes = [m for m in ["subway", "bus", "commuter_rail", "lirr", "metro_north", "bridges_tunnels"]
             if m in mta]
    table = storm_table(storms, anom, modes)
    table.to_csv(out / "storm_impacts.csv", index=False)
    dose, slopes = dose_response(anom, ["subway", "bus", "commuter_rail", "bridges_tunnels"])
    dose.to_csv(out / "rain_vs_travel.csv")
    anom.to_csv(out / "daily_anomalies.csv")
    monthly = {
        "Port Authority eastbound bridge and tunnel crossings":
            load_monthly(raw / "panynj_crossings_monthly.csv"),
        "Port Authority airport passengers":
            load_monthly(raw / "panynj_air_passengers_monthly.csv"),
    }
    history = heavy_rain_history(raw)
    fig_timeline(anom, storms, fig_dir)
    fig_storm_impacts(table, fig_dir)
    fig_dose_response(dose, fig_dir)
    big = fig_biggest_storm(anom, mta, storms, fig_dir)
    fig_flights(table, fig_dir)
    fig_monthly(monthly, storms, fig_dir)
    fig_heavy_rain(history, fig_dir)
    write_summary(out, storms, table, dose, slopes, big, monthly, history, flights is not None)
    print(f"Done. See {out / 'summary.md'} and {fig_dir}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=C.RAW_DIR)
    ap.add_argument("--out", default=C.RESULTS_DIR)
    a = ap.parse_args()
    main(a.raw, a.out)
