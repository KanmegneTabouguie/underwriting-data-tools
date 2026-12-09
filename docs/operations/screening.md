# Local screening engine (yente + OpenSanctions) — Story 1.4

From this project directory, start the opt-in profile on a Docker host:

```sh
docker compose --profile screening up -d
docker compose --profile screening logs -f yente
```

OpenSearch defaults to the 512 MiB JVM heap used in the successful local smoke test.
Set `SCREENING_HEAP` to tune it for another host. Allow additional Docker memory
for yente, native allocations and filesystem cache. Initial indexing downloads the
OpenSanctions default dataset and can take an hour or more. The named volume
persists between runs. OpenSearch has no published port. yente listens on host
loopback at port 8000 and downloads list updates over its outbound network.
Use a trusted local machine: processes on that machine can query the API.

This profile uses the bundled civic manifest for eligible non-commercial use.
Commercial screening requires an OpenSanctions data licence and the commercial
delivery configuration. [Data licensing](https://www.opensanctions.org/licensing/)
and [yente deployment](https://yente.followthemoney.tech/).

Once indexing finishes, run `./scripts/check-screening.sh` (requires curl and jq).
It checks local health and readiness, reads the default dataset's indexed version
from the catalog, and verifies a scored match for public fixture Q7747. All
matching requests use loopback. Keep the application setting
`SCREENING_ENABLED=false` until the local engine is ready for Story 2.6.

While running, yente checks for a dataset refresh daily at 03:17 UTC.
Use `./scripts/refresh-screening.sh` for an immediate reindex check and rerun
the smoke check to read the indexed version. To stop the profile and retain
the index, run `docker compose --profile screening down`.
