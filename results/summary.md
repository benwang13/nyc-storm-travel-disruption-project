# Results (written by analyze.py)

Every number here comes straight from the data in `data/raw/`. Re-run `python src/analyze.py` after new data comes in.

## 12 storms picked

Days since 2022-01-01 with at least 2.0" of rain at one of 4 NOAA stations, or 4.0"+ of snow in Central Park. Back-to-back days count as one storm; the worst day is shown.

| Storm | Subway | Bus | LIRR + MNR | Bridges & tunnels | Flights cancelled (extra pts) |
|---|---|---|---|---|---|
| Jan 7, 2022 (Fri), 6" snow | -25% | -31% | -31% | -35% | +32 pts |
| Jan 29, 2022 (Sat), 7" snow | -44% | -62% | -75% | -65% | +96 pts |
| Apr 30, 2023 (Sun), 3.1" rain | -11% | -18% | -24% | -11% | +12 pts |
| Sep 29, 2023 (Fri), 8.1" rain — Flash flood (Ophelia remnants) | -32% | -22% | -24% | -14% | +19 pts |
| Dec 18, 2023 (Mon), 2.8" rain | -8% | -15% | -12% | -11% | +10 pts |
| Mar 23, 2024 (Sat), 3.7" rain | -26% | -29% | -30% | -17% | +4 pts |
| Aug 18, 2024 (Sun), 3.0" rain | -10% | -11% | -16% | -6% | +33 pts |
| Jan 25, 2026 (Sun), 11" snow | -59% | -69% | -64% | -57% | +89 pts |
| Feb 23, 2026 (Mon), 11" snow | -79% | -84% | -96% | -87% | +99 pts |
| Aug 3, 2026 (Mon), 2.8" rain | -5% | -11% | -18% | -8% | +10 pts |
| Aug 20, 2026 (Thu), 2.9" rain | -10% | -11% | -10% | -2% | +15 pts |
| Nov 12, 2026 (Thu), 3.6" rain | -5% | -12% | -3% | -6% | n/a |

On the 7 storms that hit on a weekday, subway ridership was a median -10% and bridge and tunnel traffic -11% vs. a normal day.

## Rain vs. travel on every weekday

| Rain that day | Days | Subway | Bus | LIRR + MNR | Bridges & tunnels |
|---|---|---|---|---|---|
| Dry (<0.1") | 911 | +0% | +1% | +0% | +0% |
| 0.1-0.5" | 181 | -1% | -2% | -1% | -1% |
| 0.5-1" | 62 | -2% | -4% | -2% | -2% |
| 1-2" | 44 | -2% | -5% | -2% | -2% |
| 2"+ | 10 | -6% | -12% | -9% | -6% |

Straight-line fit, % change per inch of rain (rain capped at 4"): Subway -2.6%, Bus -4.1%, LIRR + Metro-North -2.7%, MTA bridges & tunnels -2.1%

## Closest look: Sep 29, 2023 (Fri), 8.1" rain

Wettest station: JFK Airport (8.05").

## Port Authority monthly totals

- Port Authority eastbound bridge and tunnel crossings: the public dataset ends in December 2015, before any storm studied here, so it is not used. The Port Authority's airports are covered with daily BTS flight records instead.
- Port Authority airport passengers: the public dataset ends in December 2015, before any storm studied here, so it is not used. The Port Authority's airports are covered with daily BTS flight records instead.

## Central Park heavy-rain days by decade

| Decade | Years of data | 1"+ days per year | 2"+ days per year |
|---|---|---|---|
| 1900s | 10.0 | 12.4 | 2.80 |
| 1910s | 10.0 | 12.1 | 2.10 |
| 1920s | 10.0 | 11.9 | 1.50 |
| 1930s | 10.0 | 11.0 | 2.40 |
| 1940s | 10.0 | 10.1 | 1.70 |
| 1950s | 10.0 | 8.5 | 1.20 |
| 1960s | 10.0 | 9.7 | 1.90 |
| 1970s | 10.0 | 13.9 | 3.40 |
| 1980s | 10.0 | 14.6 | 3.70 |
| 1990s | 10.0 | 11.2 | 2.60 |
| 2000s | 10.0 | 14.7 | 3.30 |
| 2010s | 10.0 | 15.2 | 2.60 |
| 2020s | 7.0 | 11.5 | 2.58 |
