# Analyzing recent storms and travel disruption in the New York region

How much do big rain and snow storms cut travel around New York City, and which ways of getting around are hit hardest? This project measures it day by day for every major storm since 2022, using only free public data from NOAA, the MTA and the Port Authority of New York and New Jersey. The raw data was downloaded on December 29, 2026 and is saved in `data/raw/`, with every source link in [`data/raw/SOURCES.md`](data/raw/SOURCES.md).

## Why it matters

Heavy rain is becoming more frequent in the Northeast. NOAA's adaptation of a figure from the Fifth National Climate Assessment shows the frequency of extreme precipitation in the region significantly rising from 1958 to 2022, with the largest rises for the most intense events ([climate.gov](https://www.climate.gov/media/16333)). New York's transit and road network was largely built for an older rainfall climate, so the agencies that run it such as the MTA, the Port Authority, NYC DOT and DEP, need to know how much each storm disrupts travel, on which systems, and how quickly travel comes back.

This project does not claim that any single storm was caused by climate change. It just measures what recent storms did to travel, and puts that next to the long-term record of heavy-rain days in Central Park.

## Questions

1. On the day a major storm hits, how far below normal are subway, bus, commuter rail and bridge and tunnel trips?
2. Does travel fall steadily as rain gets heavier, or only past some threshold?
3. How many extra flights are cancelled at the Port Authority's three airports (JFK, LaGuardia, Newark)?
4. Can the Port Authority's public monthly totals show these storms, or is daily data needed? (Its public series turned out to end in 2015.)
5. How often does Central Park get a 2-inch rain day now compared with past decades?

## Data

| Source | What it gives | Resolution |
|---|---|---|
| NOAA NCEI, GHCN-Daily (Central Park, JFK, LaGuardia, Newark) | Rain, snow, wind gusts | Daily, Central Park back to 1900 |
| MTA Daily Ridership and Traffic, NY Open Data (`sayj-mze2`) | Subway, bus, LIRR, Metro-North, Access-A-Ride, MTA bridges and tunnels | Daily, from March 2020 |
| Port Authority of NY & NJ, NY Open Data | Eastbound bridge and tunnel crossings; airport passengers | Monthly, but the public series ends in 2015 |
| Bureau of Transportation Statistics, on-time performance (optional) | Every scheduled departure from JFK, LGA, EWR and whether it was cancelled | Per flight, summed to daily |

All of it is public and free. The files are saved in `data/raw/` exactly as downloaded, and [`data/raw/SOURCES.md`](data/raw/SOURCES.md) lists the link and date for each one. The flight file is the one exception: the full government files are too large for GitHub, so it holds daily totals for the three airports.

## Method

1. **Pick the storms from the weather data.** We define a storm day as any day since January 1, 2022 until when this project is made (December 29, 2026) with at least 2 inches of rain at one of the four NOAA stations, or at least 4 inches of snow in Central Park. The wettest station is used because flash floods are local. Back-to-back storm days are merged into one storm, and the 12 biggest are kept. (Thresholds are in `src/config.py`.)
2. **Define "normal" for each day.** For each day, the baseline is the median of the same weekday 1 to 4 weeks before and after. Holidays, the Christmas to New Year week, and other wet or snowy days are left out of the baseline, so one storm does not lower the baseline for the next.
3. **Measure the drop.** Change = actual ÷ baseline − 1. For flights, the measure is the extra share of departures cancelled, in percentage points.
4. **Rain vs. travel.** Every non-holiday weekday since 2022 is grouped by how much rain fell, and the median change is computed for each group, plus a simple straight-line fit.
5. **Monthly check.** The script checks whether the Port Authority's monthly totals cover the study period. They currently end in 2015, so they are left out; if newer months are published, the script plots them with storm months marked.
6. **Long-term context.** Days per year with 1 and 2 inches of rain at Central Park, by decade since 1900.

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

### Key findings

- **Snow disrupted travel far more than rain.** The three big snowstorms (Jan 29, 2022; Jan 25, 2026; Feb 23, 2026) cut subway ridership 44% to 79% and MTA bridge and tunnel traffic 57% to 87%. On Feb 23, 2026, all 1,019 scheduled departures from JFK, LaGuardia and Newark were cancelled.
- **Most heavy-rain days were a modest dent.** On weekdays, rain storms cut subway ridership 5% to 10%. The exception was the Sep 29, 2023 flash flood (8.05" at JFK): subway down 32%, bus 22%, LIRR and Metro-North 24%, and 19% of departures cancelled.
- **Buses are the most rain-sensitive mode.** On weekdays with 2"+ of rain, bus ridership fell a median 12%, against 6% for the subway and bridges and tunnels.
- **The Port Authority's public monthly datasets end in December 2015,** so its three airports are measured with daily BTS flight records instead.
- **Long-term context:** Central Park averaged about 15 days a year with 1"+ of rain in the 2010s, against 8.5 in the 1950s. Days with 2"+ show no clear trend at this single station (2.6 a year in both the 2010s and 2020s so far).

## Limits

- **Daily totals hide timing.** A storm that peaks at 3 a.m. and one that peaks at rush hour look the same in daily data, and some storms do most of their damage the next day (the storm table includes the next day too).
- **Rain at four stations is not rain everywhere.** Very local cloudbursts can miss all four gauges.
- **Ridership falls for several reasons at once.** Service suspensions, people choosing to stay home, school closures and remote work all show up together. This project measures the total effect, not the cause.
- **MTA figures are estimates.** The MTA estimates daily ridership from fare data, and its methods change over time.
- **2022 and later only.** Earlier years are dominated by the pandemic.
- **The Central Park record is one station.** It shows how often heavy rain days happen there; it is not by itself proof of a climate trend or of what caused any storm.

## How to run it

```bash
pip install -r requirements.txt
```

**In VS Code or Jupyter:** open the two notebooks in order and click **Run All** in each.

1. `01_process_data.ipynb` reads the raw data in `data/raw/`, cleans it into tidy daily tables in `data/processed/`, and picks the storms.
2. `02_analysis.ipynb` measures each storm's effect, draws the charts, and writes `results/summary.md`.

**From a terminal:** `python src/analyze.py` runs both steps at once.

**To refresh the raw data later:** `python src/download_data.py --flights` downloads newer copies from the same sources.

To test the pipeline on made-up numbers (never use these in the write-up):

```bash
python tests/make_fake_data.py tests/fake_raw
python src/analyze.py --raw tests/fake_raw --out tests/fake_results
```

## Repository layout

```
01_process_data.ipynb    step 1: clean raw data into daily tables, pick storms
02_analysis.ipynb        step 2: storm effects, charts, summary
data/raw/                data as downloaded, plus SOURCES.md with every link
data/processed/          cleaned daily tables (weather, MTA, flights, storms)
results/                 charts, tables and summary.md
src/config.py            thresholds, stations, download links, colors
src/analyze.py           the cleaning, analysis and chart code the notebooks use
src/download_data.py     how the raw data was downloaded, for refreshing it
tests/make_fake_data.py  fake data with the same layout as the real files
```

## Ideas for a next step

- Add NYC 311 street-flooding complaints and FloodNet sensor data to show where in the city the flooding happened.
- Use hourly subway entries (MTA hourly ridership) to see exactly when travel stopped and when it recovered.
- Estimate the recovery time: how many days until each mode is back within 5% of normal.
