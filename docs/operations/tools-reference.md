# Tool reference

Per-tool behaviour notes. Contracts: [architecture.md](../architecture.md) §6.5 ·
risk/scopes: [permissions-matrix.md](../permissions-matrix.md).

## Weather exposure indicator — `get_peril_exposure`

`get_peril_exposure(lat, lon, peril, *, http)` returns a rough weather indicator
for a location. It reports the largest daily precipitation total (flood, mm),
peak 10 m gust (storm, km/h), or peak 2 m temperature (heat, °C) across seven
UTC days ending six days before the lookup. The result includes the inclusive
date range and fetch timestamp. Incomplete daily data yields a typed error.

This is a coarse historical signal. It cannot estimate a site's probability of
flooding, storm damage, or heat-related loss and should not serve as an actuarial
peril model. [Open-Meteo daily variables](https://open-meteo.com/en/docs/historical-weather-api#daily_parameter_definition)
