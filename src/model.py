"""Step 3: can weather predict how far ridership falls below normal?

Uses the combined daily table (results/daily_anomalies.csv) made in step 2.
Trains on 2022-2025, tests on 2026, and compares four models:
predict-no-change, linear regression, random forest and gradient boosting.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

import config as C
import analyze as A

MODES = {"subway": "Subway", "bus": "Bus", "commuter_rail": "LIRR + Metro-North",
         "bridges_tunnels": "MTA bridges & tunnels"}
TEST_YEAR = 2026
FEATURES = ["rain_max_in", "rain_cp_in", "snow_in", "gust_max_mph",
            "rain_yesterday_in", "snow_yesterday_in", "snow_last_3_days_in",
            "day_of_week", "month", "holiday"]
FEATURE_LABELS = {
    "rain_max_in": "Rain today (wettest station)", "rain_cp_in": "Rain today (Central Park)",
    "snow_in": "Snow today", "gust_max_mph": "Strongest wind gust",
    "rain_yesterday_in": "Rain yesterday", "snow_yesterday_in": "Snow yesterday",
    "snow_last_3_days_in": "Snow in the last 3 days", "day_of_week": "Day of the week",
    "month": "Month", "holiday": "Holiday",
}
MODEL_COLORS = {"No change": "#c8c8c8", "Linear regression": "#f2a600",
                "Random forest": "#00b894", "Gradient boosting": "#257de0"}


def load_combined(path=C.RESULTS_DIR / "daily_anomalies.csv"):
    return pd.read_csv(path, index_col="date", parse_dates=["date"])


def past_only_baseline(series, exclude):
    """Median of the same weekday 1-4 weeks EARLIER only (what a forecaster would know)."""
    clean = series.where(~series.index.isin(exclude))
    stack = pd.concat([clean.shift(7 * k) for k in range(1, C.BASELINE_WEEKS + 1)], axis=1)
    base = stack.median(axis=1)
    base[stack.notna().sum(axis=1) < 2] = np.nan
    return base


def build_features(df):
    """Add the model's inputs and a forecast-fair target for each mode."""
    d = df.copy()
    d["rain_yesterday_in"] = d["rain_max_in"].shift(1)
    d["snow_yesterday_in"] = d["snow_in"].shift(1)
    d["snow_last_3_days_in"] = d["snow_in"].shift(1).rolling(3, min_periods=1).sum()
    d["day_of_week"] = d.index.dayofweek
    d["month"] = d.index.month
    d["holiday"] = d["holiday"].astype(int)
    d["gust_max_mph"] = d["gust_max_mph"].fillna(d["gust_max_mph"].median())
    wet = d.index[(d["rain_max_in"] >= C.WET_DAY_RAIN_IN) | (d["snow_in"] >= C.WET_DAY_SNOW_IN)]
    exclude = A.holidays().union(wet)
    for m in MODES:
        base = past_only_baseline(d[m], exclude)
        d[f"{m}_target"] = 100 * (d[m] / base - 1)
    return d


def make_models():
    return {
        "No change": DummyRegressor(strategy="constant", constant=0.0),
        "Linear regression": LinearRegression(),
        "Random forest": RandomForestRegressor(n_estimators=500, min_samples_leaf=3,
                                               random_state=0, n_jobs=-1),
        "Gradient boosting": GradientBoostingRegressor(n_estimators=400, learning_rate=0.05,
                                                       max_depth=3, subsample=0.8, random_state=0),
    }


def split(d, mode):
    data = d[(d.index >= C.STORM_START)].dropna(subset=FEATURES + [f"{mode}_target"])
    train = data[data.index.year < TEST_YEAR]
    test = data[data.index.year == TEST_YEAR]
    return train, test


def evaluate(d, storms):
    """Fit every model for every mode. Returns scores, fitted models and test predictions."""
    storm_days = set(pd.to_datetime(storms["date"]))
    rows, fitted, preds = [], {}, {}
    for m in MODES:
        train, test = split(d, m)
        X_tr, y_tr = train[FEATURES], train[f"{m}_target"]
        X_te, y_te = test[FEATURES], test[f"{m}_target"]
        wet = (test["rain_max_in"] >= 1) | (test["snow_in"] >= 1)
        storm = test.index.isin(storm_days)
        p = pd.DataFrame({"actual": y_te})
        for name, model in make_models().items():
            model.fit(X_tr, y_tr)
            yhat = model.predict(X_te)
            p[name] = yhat
            fitted[(m, name)] = model
            rows.append({"mode": m, "model": name,
                         "train_days": len(train), "test_days": len(test),
                         "mae_all_days": mean_absolute_error(y_te, yhat),
                         "mae_wet_days": mean_absolute_error(y_te[wet], yhat[wet.values]),
                         "mae_storm_days": mean_absolute_error(y_te[storm], yhat[storm])
                         if storm.any() else np.nan,
                         "storm_days_in_test": int(storm.sum())})
        preds[m] = p
    return pd.DataFrame(rows), fitted, preds


def importance(d, model, mode):
    _, test = split(d, mode)
    r = permutation_importance(model, test[FEATURES], test[f"{mode}_target"],
                               n_repeats=20, random_state=0, scoring="neg_mean_absolute_error")
    return pd.Series(r.importances_mean, index=FEATURES).rename(FEATURE_LABELS).sort_values()


# ------------------------------------------------------------------ charts
def fig_scores(scores, out):
    s = scores.pivot(index="model", columns="mode", values="mae_wet_days").loc[list(MODEL_COLORS)]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(MODES))
    w = 0.2
    for i, (name, col) in enumerate(MODEL_COLORS.items()):
        ax.bar(x + (i - 1.5) * w, s.loc[name, list(MODES)], width=w - 0.02, color=col, label=name)
    ax.set_xticks(x, list(MODES.values()))
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Average error (percentage points)")
    ax.set_title(f"Prediction error on rainy and snowy days in {TEST_YEAR} (lower is better)", pad=26)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=4, fontsize=9, borderaxespad=0.2)
    fig.savefig(out / "fig7_model_comparison.png")
    plt.close(fig)


def fig_importance(imp, mode, model_name, out):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(imp.index, imp.values, color="#257de0", height=0.6)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("How much worse predictions get when this input is scrambled (points)")
    ax.set_title(f"What drives the {MODES[mode].lower()} forecast ({model_name.lower()})")
    fig.savefig(out / "fig8_feature_importance.png")
    plt.close(fig)


def fig_pred_vs_actual(p, storms, mode, model_names, out):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(p.index, p["actual"], color="#c8c8c8", lw=1.4, label="Actual")
    for name in model_names:
        ax.plot(p.index, p[name], color=MODEL_COLORS[name], lw=1.4, label=f"Predicted: {name.lower()}")
    for d in pd.to_datetime(storms["date"]):
        if d in p.index:
            ax.annotate(f"{d:%b %-d}", (d, p.at[d, "actual"]), xytext=(4, -10),
                        textcoords="offset points", fontsize=8)
    ax.axhline(0, color="#666666", lw=0.8)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylabel(f"{MODES[mode]} vs. normal (%)")
    ax.set_title(f"{TEST_YEAR}, a year the models never saw: predicted vs. actual", pad=26)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, borderaxespad=0.2, fontsize=9)
    fig.savefig(out / "fig9_predicted_vs_actual.png")
    plt.close(fig)


def write_summary(scores, best, imp, preds, storms, out):
    L = ["# Model results (written by 03_model.ipynb)", "",
         f"Trained on {scores['train_days'].iloc[0]} days from 2022-2025, tested on "
         f"{scores['test_days'].iloc[0]} days in {TEST_YEAR}. Error is the average gap between "
         "predicted and actual % change vs. normal, in percentage points (lower is better).", "",
         "| Mode | Model | All days | Rainy/snowy days | Storm days |", "|---|---|---|---|---|"]
    for _, r in scores.iterrows():
        L.append(f"| {MODES[r['mode']]} | {r['model']} | {r['mae_all_days']:.1f} | "
                 f"{r['mae_wet_days']:.1f} | {r['mae_storm_days']:.1f} |")
    L += ["", f"Best model for each mode on rainy/snowy days: " +
          ", ".join(f"{MODES[m]}: {b}" for m, b in best.items()), "",
          "## Most important inputs (subway, gradient boosting)", ""]
    for name, v in imp.sort_values(ascending=False).head(5).items():
        L.append(f"- {name}: {v:.2f} points")
    p = preds["subway"]
    L += ["", f"## {TEST_YEAR} storm days, subway", "",
          "| Storm | Actual | Linear | Random forest | Gradient boosting |", "|---|---|---|---|---|"]
    for _, s in storms.iterrows():
        d = pd.Timestamp(s["date"])
        if d in p.index:
            L.append(f"| {s['label']} | {p.at[d, 'actual']:+.0f}% | "
                     f"{p.at[d, 'Linear regression']:+.0f}% | {p.at[d, 'Random forest']:+.0f}% | "
                     f"{p.at[d, 'Gradient boosting']:+.0f}% |")
    (out / "model_summary.md").write_text("\n".join(L) + "\n")
