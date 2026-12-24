# Where Christmas is white, and where it is hot

Snow on the ground and the day's high on every 25 December from 1940 to 2025, all over the world, and this Christmas as
NOAA forecasts it. Made in [Plotlay](https://www.getplotlay.com/showcase/world-christmas-weather/).

- **New York** (Central Park) had an inch or more of snow on the ground on 11 of 80 Christmas Days: 14%.
  **Montreal**: 75%. **Oslo**: 58%. **London**: 1 of 86.
- The hottest Christmas Day in the ERA5 record since 1940 is 48.5 °C, inland from Onslow in Western Australia in 2011. The coldest is
  −61.0 °C, in Yakutia, Siberia, in 1964.

Open the [example in Plotlay](https://app.plotlay.io/?example=world-christmas-weather) (no account needed).

![The chance of a white Christmas and the average high](visuals/world_16x9.jpg)

## What is here

| Path | What |
|---|---|
| `grids/christmas-snow-chance.tif` | The share of 86 Christmas Days with snow on the ground, per cent, 0.25 degree |
| `grids/christmas-average-high.tif` | The average high on Christmas Day, °C |
| `grids/forecast-snow-2026.tif`, `forecast-high-2026.tif` | Snow depth at midday (cm) and the high (°C) on 25 December 2026: the median of 31 GEFS runs issued 24 December 2026, 00:00 UTC |
| `grids/styles.json` | The colours, ends and fade each map uses in Plotlay |
| `data/city_years.csv` | 27 cities, every Christmas: snow depth, high and low from ERA5, and the station's snow depth where there is one |
| `data/cities.csv` | One row a city: white Christmases, average high, the forecast |
| `data/station_check.csv`, `threshold.json` | ERA5 against weather stations |
| `data/countries.json` | Each city's country code, for the flags |
| `data/numbers.json` | The headline numbers |
| `python/world_christmas_weather.ipynb` | Works the city figures out again from `city_years.csv` |
| `scripts/` | Reads ERA5, GEFS and the stations, and makes the tables and grids |
| `visuals/` | Maps and charts from Plotlay |

## Method

**The day.** Each place has its own 25 December, by the sun. Snow is read at local solar noon. The high and low are the highest
and lowest of the 24 hourly values.

**What counts as white.** At a weather station, 1 inch (2.5 cm) of snow on the ground, as NOAA counts it. In ERA5, 4.5 cm. Over
86 Christmases and 673,842 station readings below 1,200 m, stations had an inch or more 33% of the time, and ERA5 gives the same
share at 4.5 cm, agreeing with the station on 89% of readings. ERA5 takes in some stations' snow depths, so the check is not
fully independent. The forecast uses 2.5 cm.

**Cities.** Snow figures come from the station where it kept 50 or more Christmases, otherwise from the nearest ERA5 land cell.
Average highs are ERA5's.

**The forecast.** NOAA runs its global model 31 times from slightly different starts. The maps and city figures are the median of
the 31, as issued. They are NOAA's figures, not a forecast of ours. Check your national weather service on the day.

**Which cities are called white this year.** A city gets the words "snow on the ground" only when most of NOAA's 31 runs and at least one
independent model (ECMWF IFS, DWD ICON or Canada's GEM, read through Open-Meteo, CC BY 4.0) have 2.5 cm or more there. NOAA gives snow
depth in whole centimetres, so one centimetre can change the count a lot. `scripts/snow_check.py`; the figures are `second_snow` in `data/numbers.json`.

**No then and now.** ERA5's snow has steps in 1977 to 1980, 1991 to 1992 and 2003 to 2004, as new observations were fed in
([Urraca and Gobron, 2023](https://doi.org/10.5194/tc-17-1023-2023)), so a map of change would show those as well as the weather.

`scripts/threshold.py` downloads every station's year from NOAA (about 15 GB read, only 25 December kept). `scripts/grids.py` also
needs `land.png`, a grey land mask of the world from Natural Earth's 1:50m land.

## Sources and licences

- ERA5 hourly data on single levels, Copernicus Climate Change Service (C3S) at ECMWF, CC BY 4.0, read from the public
  ARCO-ERA5 copy on Google Cloud. Contains modified Copernicus Climate Change Service information 2026. Neither the European
  Commission nor ECMWF is responsible for any use made of it.
- NOAA GEFS, public domain. Global Historical Climatology Network daily, NOAA NCEI.
- Land and relief in the pictures: Natural Earth, public domain.
- Flags in the pictures: circle-flags, HatScripts, MIT.
- The grids and tables here are CC BY 4.0, crediting the sources above. The code is MIT.
