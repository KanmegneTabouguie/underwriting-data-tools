#!/bin/sh
set -eu
base=http://127.0.0.1:8000
# Keep the fixture local even when a host HTTP proxy is configured.
local_request() {
    curl -q --noproxy '*' --fail --silent --show-error --max-time 60 "$@"
}
local_request "$base/healthz" >/dev/null
local_request "$base/readyz" >/dev/null
catalog=$(local_request "$base/catalog")
version=$(printf '%s' "$catalog" | jq -er '
    .datasets[] | select(.name == "default") | .index_version | strings | select(length > 0)')
response=$(local_request -H 'Content-Type: application/json' --data \
    '{"queries":{"fixture":{"schema":"Person","properties":{"name":["Vladimir Putin"],"birthDate":["1952-10-07"]}}}}' \
    "$base/match/default")
hit=$(printf '%s' "$response" | jq -ec '
    first(.responses.fixture.results[] |
        select(.id == "Q7747" and (.score | type == "number") and .score > 0) |
        {id, score}) // error("expected listed fixture Q7747 with a positive score")')
printf 'dataset_version=%s\nhit=%s\n' "$version" "$hit"
