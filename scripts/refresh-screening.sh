#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec docker compose --profile screening exec -T yente yente reindex
