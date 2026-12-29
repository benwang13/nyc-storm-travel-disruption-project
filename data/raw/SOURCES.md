# Where each raw file came from

All files were downloaded on December 29, 2026 and are saved here exactly as the source provided them, except `flights_daily_nyc.csv` (see below). `src/download_data.py` holds the code that fetched them, in case you want to refresh the data later.

| File | Source | Link |
|---|---|---|
| `weather_daily.csv` | NOAA NCEI, GHCN-Daily: daily rain, snow and wind at Central Park (USW00094728), JFK (USW00094789), LaGuardia (USW00014732) and Newark (USW00014734), Oct 1, 2021 onward | https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries&stations=USW00094728,USW00094789,USW00014732,USW00014734&startDate=2021-10-01&endDate=2026-12-29&dataTypes=PRCP,SNOW,SNWD,AWND,WSF2&format=csv&units=standard&includeAttributes=false |
| `central_park_precip_long.csv` | NOAA NCEI, GHCN-Daily: daily rain at Central Park since 1900 | https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries&stations=USW00094728&startDate=1900-01-01&endDate=2026-12-29&dataTypes=PRCP&format=csv&units=standard&includeAttributes=false |
| `mta_daily.csv` | MTA Daily Ridership and Traffic: Beginning 2020, NY Open Data (id `sayj-mze2`) | https://data.ny.gov/d/sayj-mze2 |
| `panynj_crossings_monthly.csv` | Port Authority of NY & NJ, Eastbound Tunnel and Bridge Traffic Monthly Volume, NY Open Data (id `5uvq-7ebw`). Ends December 2015. | https://data.ny.gov/d/5uvq-7ebw |
| `panynj_air_passengers_monthly.csv` | Port Authority of NY & NJ, Air Passenger Traffic per Month, NY Open Data (id `8pkr-4b7t`). Ends December 2015. | https://data.ny.gov/d/8pkr-4b7t |
| `flights_daily_nyc.csv` | Bureau of Transportation Statistics, Reporting Carrier On-Time Performance, one zip per month | https://www.transtats.bts.gov/DatabaseInfo.asp?QO_VQ=EFD |

## Why the flight file is a summary

The government's flight files cover every US flight and are about 30 MB per month, roughly 800 MB for the 26 months used here. That is too large for GitHub. `src/download_data.py` downloaded each month, kept only departures from JFK, LaGuardia and Newark, and saved one row per airport per day: flights scheduled, flights cancelled, and average departure delay.
