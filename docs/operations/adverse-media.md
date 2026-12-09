# Local adverse-media screening (GDELT) — Story 2.8

The importer fetches timestamped standard-feed GDELT GKG archives. Both person
and organization lookups run against SQLite on this host. A lookup never sends
a name to GDELT or opens a publisher URL. Keep the injected short-lived cache
inside the same perimeter, or use the existing NullCache adapter.

From the project directory, backfill the default one-calendar-month window
through the last complete UTC day with the project Python environment:

```sh
START=$(.venv/bin/python -c 'from datetime import UTC, datetime; from underwriting_tools.infrastructure.gdelt_index import window; print(window(datetime.now(UTC).date(), 1)[0].date())')
.venv/bin/python -m underwriting_tools.infrastructure.gdelt_ingest "$START" "$(date -u +%F)"
```

The end date is exclusive. A 30-day window reads 2,880 quarter-hour archives.
Rerun the same command after an interruption or daily to keep coverage current.
Use `--archives DIRECTORY` for predownloaded ZIPs and `--db PATH` for an alternate
database (pass the same path to `NewsIndex` when screening). The default is
`var/gdelt.sqlite3`. Each archive commits atomically. Missing or corrupt archives
leave a coverage gap, and a query spanning a gap returns a typed error.

The index retains named, titled web reports with tone below −5 and matches exact
normalized GKG person and organization mentions. Results use the newest
qualifying report per publisher host. The publication timestamp comes from page
metadata when present, otherwise from the GKG document date. A `none` result
means no qualifying indexed mention in the requested window. Coverage excludes
the separate translation feed, articles without titles, and aliases GDELT did
not extract. Article tone concerns the whole article. A reviewer determines
whether it refers to the same entity and whether the reporting is relevant.
[Source and coverage](https://www.gdeltproject.org/data.html)
