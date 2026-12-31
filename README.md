# Analyzing recent storms and travel disruption in the New York region

How much do big rain and snow storms cut travel around New York City, and which ways of getting around are hit hardest? This project measures it day by day for every major storm since 2022, using only free public data from NOAA, the MTA and the Port Authority of New York and New Jersey. The raw data was downloaded on December 29, 2026 and is saved in `data/raw/`, with every source link in [`data/raw/SOURCES.md`](data/raw/SOURCES.md).

## Why it matters

Heavy rain is becoming more frequent in the Northeast. NOAA's adaptation of a figure from the Fifth National Climate Assessment shows the frequency of extreme precipitation in the region significantly rising from 1958 to 2022, with the largest rises for the most intense events ([climate.gov](https://www.climate.gov/media/16333)). New York's transit and road network was largely built for an older rainfall climate, so the agencies that run it such as the MTA, the Port Authority, NYC DOT and DEP, need to know how much each storm disrupts travel, on which systems, and how quickly travel comes back.

This project does not claim that any single storm was caused by climate change. It just measures what recent storms did to travel, and puts that next to the long-term record of heavy-rain days in Central Park.

## Questions

1. When a major storm hits New York, how much does travel drop on the subway, buses, commuter rail, bridges and tunnels, and at the airports?
2. Which storms disrupt travel more: heavy rain or snow?
3. Does travel fall steadily as rain gets heavier, and which way of getting around is hit hardest?

## Data

| Source | What it gives | Resolution | Link |
|---|---|---|---|
| NOAA NCEI, GHCN-Daily (Central Park, JFK, LaGuardia, Newark) | Rain, snow, wind gusts | Daily, Central Park back to 1900 | [GHCN-Daily](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily) · [download API docs](https://www.ncei.noaa.gov/support/access-data-service-api-user-documentation) |
| MTA Daily Ridership and Traffic, NY Open Data (`sayj-mze2`) | Subway, bus, LIRR, Metro-North, Access-A-Ride, MTA bridges and tunnels | Daily, from March 2020 | [data.ny.gov/d/sayj-mze2](https://data.ny.gov/d/sayj-mze2) |
| Port Authority of NY & NJ, NY Open Data | Eastbound bridge and tunnel crossings; airport passengers | Monthly, but the public series ends in 2015 | [Crossings](https://data.ny.gov/d/5uvq-7ebw) · [Air passengers](https://data.ny.gov/d/8pkr-4b7t) |
| Bureau of Transportation Statistics, Reporting Carrier On-Time Performance | Every scheduled departure from JFK, LGA, EWR and whether it was cancelled | Per flight, summed to daily | [BTS on-time data](https://www.transtats.bts.gov/DatabaseInfo.asp?QO_VQ=EFD) |

All of it is public and free. The files are saved in `data/raw/` exactly as downloaded, and [`data/raw/SOURCES.md`](data/raw/SOURCES.md) lists the link and date for each one. The flight file is the one exception: the full government files are too large for GitHub, so it holds daily totals for the three airports.

## Methodology

The project runs in four stages: **get the data** (`data/raw/`), **process it** into clean daily tables (`01_process_data.ipynb` → `data/processed/`), **analyze it** (`02_analysis.ipynb` → `results/`), and **model it** (`03_model.ipynb`). The code for every step is in `src/`, so each number in the results can be traced back to a raw file.

Here's the whole path at a glance:

```
1. GET      NOAA weather API, NY Open Data (MTA, Port Authority), BTS flight files
              │  src/download_data.py
              ▼
            data/raw/          6 files, each in its source's own layout
              │  01_process_data.ipynb
              ▼
2. PROCESS  data/processed/    4 clean tables, one row per day:
                               weather, MTA ridership, flights, list of storms
              │  02_analysis.ipynb
              ▼
3. COMBINE  results/daily_anomalies.csv   all tables joined on the date, plus
                                          each day's change vs. a normal day
              │
              ▼
4. RESULTS  storm table, rain vs. travel table, 6 charts, summary.md
              │  03_model.ipynb
              ▼
5. MODEL    machine learning models that predict each day's drop from the
            weather, scored on 2026; 3 more charts and model_summary.md
```

### 1. Getting the data

Every source is free and needs no account or API key. `src/download_data.py` fetched each one on December 29, 2026, and `data/raw/SOURCES.md` lists the exact links.

| Raw file | How it was downloaded | What one row is |
|---|---|---|
| `weather_daily.csv` | NOAA NCEI Access Data Service, a web API that returns a CSV for chosen stations, dates and variables (rain, snow, snow depth, wind, gusts) | One station on one day, Oct 1, 2021 to Dec 22, 2026 |
| `central_park_precip_long.csv` | Same NOAA service, rain only, Central Park since 1900 | One day at Central Park |
| `mta_daily.csv` | CSV export of the MTA's "Daily Ridership and Traffic" dataset on NY Open Data | One mode (subway, bus, LIRR...) on one day, Mar 2020 to Dec 27, 2026 |
| `panynj_crossings_monthly.csv`, `panynj_air_passengers_monthly.csv` | CSV exports of the Port Authority's datasets on NY Open Data | One facility, vehicle type or airport in one month; ends Dec 2015 |
| `flights_daily_nyc.csv` | The Bureau of Transportation Statistics posts one zip file per month with every US domestic flight. The script downloaded only the 24 months around the storms (Nov and Dec 2026 were not posted yet), kept departures from JFK, LaGuardia and Newark, and summed them to one row per airport per day | One airport on one day: flights scheduled, cancelled, average delay (795,370 departures in total) |

The flight file is the only raw file that was trimmed before saving, because the full monthly files total about 800 MB, too large for GitHub.

### 2. Processing

Each source arrives in a different shape, so `01_process_data.ipynb` (using `process()` in `src/analyze.py`) cleans each one into a table with **one row per calendar day**, then saves it to `data/processed/`:

- **Weather → `weather_daily.csv`.** The four stations' rows are pivoted side by side. For each day the table keeps the rain at the wettest of the four stations (flash floods are local), which station that was, Central Park's rain and snow, and the strongest wind gust.
- **MTA → `mta_daily.csv`.** The long table (date, mode, count) is reshaped so each mode becomes its own column. Counts stored as text like "3,612,345" are converted to numbers, and LIRR and Metro-North are added together as commuter rail.
- **Flights → `flights_daily.csv`.** Per-airport rows become a daily share of departures cancelled, for all three airports together and for each one.
- **Port Authority monthly.** Subtotal rows are removed and each file is summed by month. Both series end in December 2015, before the study period, so they are checked and then left out.
- **Storms → `storms.csv`.** From the daily weather table, a storm day is any day since January 1, 2022 with at least 2" of rain at one station or 4" of snow in Central Park. Back-to-back storm days are merged into one storm, and its worst day is kept. Storms are ranked by size (rain ÷ 2" or snow ÷ 4", whichever is bigger), and the 12 biggest are kept.

**Combining the datasets.** This is the most important part!! The tables are joined on the date. `02_analysis.ipynb` builds one combined daily table, `results/daily_anomalies.csv`, with one row per day from late 2021 to December 2026. **Each row holds that day's weather, the count for every MTA mode, the flight cancellation rate, and the comparison with a normal day described next**. Every later step reads from this table. This is the end of our data processing part, which honestly took the most time.

### 3. The actual analysis of comparing each day with a normal day

Ridership changes a lot by weekday and season, so each day is compared with similar days rather than with an overall average:

1. **Leave out unusual days.** Federal holidays, December 23 to January 2, the day after Thanksgiving, and any day with 0.5"+ of rain or 1"+ of snow are left out of other days' baselines.
2. **Baseline.** A day's "normal" is the median of the same weekday 1, 2, 3 and 4 weeks before and after, which is up to 8 days, and at least 4 are required.
3. **Change.** Percent change = actual ÷ baseline − 1, for each MTA mode. For flights, the measure is the cancellation rate minus its baseline, in percentage points.

### 4. Producing the results

- **Storm table** (`results/storm_impacts.csv`): the change for each mode on each of the 12 storm days, plus the following day.
- **Rain vs. travel** (`results/rain_vs_travel.csv`): every non-holiday weekday since 2022 without snow is grouped by rainfall (under 0.1", 0.1–0.5", 0.5–1", 1–2", 2"+), and the median change is computed for each group, plus a straight-line fit of change per inch.
- **Long-term context:** the days per year with 1"+ and 2"+ of rain at Central Park, by decade since 1900.
- **Charts and summary:** six figures in `results/figures/`, and `results/summary.md`, which `02_analysis.ipynb` writes with every number quoted below.

### 5. Modeling: can the weather predict the drop?

`03_model.ipynb` (code in `src/model.py`) trains models on the same combined daily table to predict how far each mode falls below normal on a given day.

- **Inputs:** only things you'd know ahead of time: today's rain and snow, yesterday's rain and snow, snow over the last 3 days, the strongest wind gust, the day of the week, the month, and whether it's a holiday.
- **A fair target:** the analysis above compares each day with the weeks before *and after* it, but a forecast can't see the future. So for the model, "normal" uses only the same weekday in the 4 weeks before.
- **Train and test:** the models learn from 2022–2025 (1,412 days) and are tested on 2026 (352 days), a year they never saw. 2026 is a hard test, because it has two 11-inch snowstorms, bigger than any storm in the training years.
- **Four models:** "no change" (always predicts a normal day, the floor to beat), linear regression, random forest, and gradient boosting. Each is scored by its average error in percentage points, on all days, on rainy or snowy days, and on the five 2026 storm days.

## Results

See [`results/summary.md`](results/summary.md) for every number, and `results/figures/`:

| Figure | What it shows |
|---|---|
| `fig1_subway_timeline.png` | Daily subway ridership vs. normal since 2022, storm days highlighted |
| `fig2_storm_impacts.png` | Each storm's drop for subway, bus, commuter rail and bridges and tunnels |
| `fig3_rain_vs_travel.png` | Median drop by amount of rain, weekdays only |
| `fig4_biggest_storm_closeup.png` | The three weeks around the biggest rain storm |
| `fig5_airport_cancellations.png` | Extra flight cancellations at JFK, LGA and EWR on storm days |
| `fig6_central_park_heavy_rain.png` | 2-inch rain days per year at Central Park, by decade |
| `fig7_model_comparison.png` | Each model's error on rainy and snowy days in 2026 |
| `fig8_feature_importance.png` | Which inputs matter most to the subway forecast |
| `fig9_predicted_vs_actual.png` | Predicted vs. actual subway ridership for every day of 2026 |

### Key findings

1. **Big snowstorms shut down travel; most rainstorms only dent it.** The three largest snowstorms since 2022 cut subway ridership by 44% to 79% and car traffic on MTA bridges and tunnels by 57% to 87%. On Feb 23, 2026, every one of the 1,019 flights scheduled to leave JFK, LaGuardia and Newark was cancelled. On a typical weekday rainstorm, subway ridership fell only 5% to 10%.

2. **The big exception is a flash flood during the workweek.** On Friday, Sep 29, 2023, more than 8 inches of rain fell at JFK. Subway ridership dropped 32%, bus ridership 22%, and 19% of flights were cancelled, three to six times the drop on other rainy weekdays.

3. **Buses feel rain the most.** On weekdays with 2 or more inches of rain, bus ridership fell twice as much as subway ridership (12% vs. 6%). Bus riders wait outside and buses get stuck in flooded streets, so rain hits them first.

### Modeling results

See [`results/model_summary.md`](results/model_summary.md) for every model's score.

1. **All three models beat guessing "normal," especially on bad-weather days.** On rainy and snowy days in 2026, guessing a normal day was off by 17 points on average for the subway. Linear regression cut that to 8 points, and gradient boosting to 10.

2. **The tree models couldn't predict a storm bigger than any they'd seen.** On Feb 23, 2026 (11 inches of snow), subway ridership fell 78%. Linear regression predicted −48%, gradient boosting −26% and random forest −18%. Tree models can only predict values like the ones they learned from, and the biggest snowstorm in the training years was 7 inches. The straight line keeps going, so it got closer. For everyday rain, all the models were close: on Aug 3 and Aug 20, 2026, every model came within 3 points.

3. **Holidays and time of year matter most day to day, and snow matters most among the weather inputs.** That fits the main finding that snow, not rain, is what really disrupts travel.

## Limits

- **Daily totals hide timing.** A storm that peaks at 3 a.m. and one that peaks at rush hour look the same in daily data, and some storms do most of their damage the next day (the storm table includes the next day too).
- **Rain at four stations is not rain everywhere.** Very local cloudbursts can miss all four gauges.
- **Ridership falls for several reasons at once.** Service suspensions, people choosing to stay home, school closures and remote work all show up together. This project measures the total effect, not the cause.
- **MTA figures are estimates.** The MTA estimates daily ridership from fare data, and its methods change over time.
- **2022 and later only.** Earlier years are dominated by the pandemic.
- **Few big storms to learn from.** The models trained on only two big snowstorms, so their storm-day predictions are rough. More years of data would help most.
- **The Central Park record is one station.** It shows how often heavy rain days happen there; it is not by itself proof of a climate trend or of what caused any storm.

## How to run it


**In VS Code or Jupyter:** open the three notebooks in order and click **Run All** in each.

1. `01_process_data.ipynb` reads the raw data in `data/raw/`, cleans it into tidy daily tables in `data/processed/`, and picks the storms.
2. `02_analysis.ipynb` measures each storm's effect, draws the charts, and writes `results/summary.md`.
3. `03_model.ipynb` trains and scores the prediction models and writes `results/model_summary.md`.

**From a terminal:** `python src/analyze.py` runs steps 1 and 2 at once. The modeling step runs in its notebook.


## Repository layout

```
01_process_data.ipynb    step 1: clean raw data into daily tables, pick storms
02_analysis.ipynb        step 2: storm effects, charts, summary
03_model.ipynb           step 3: machine learning models that predict the drop
data/raw/                data as downloaded, plus SOURCES.md with every link
data/processed/          cleaned daily tables (weather, MTA, flights, storms)
results/                 charts, tables and summary.md
src/config.py            thresholds, stations, download links, colors
src/analyze.py           the cleaning, analysis and chart code the notebooks use
src/model.py             the modeling code
src/download_data.py     how the raw data was downloaded, for refreshing it
tests/make_fake_data.py  fake data with the same layout as the real files
```

## Ideas for a next step (coming soon potentially...)

- Add NYC 311 street-flooding complaints and FloodNet sensor data to show where in the city the flooding happened.
- Use hourly subway entries (MTA hourly ridership) to see exactly when travel stopped and when it recovered.
- Estimate the recovery time: how many days until each mode is back within 5% of normal.
