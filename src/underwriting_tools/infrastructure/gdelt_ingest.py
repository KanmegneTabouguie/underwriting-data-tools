"""Import standard GKG bulk archives for an inclusive-exclusive UTC date range."""

import argparse
import sqlite3
import time
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryFile

import httpx

from underwriting_tools.infrastructure.gdelt_index import (
    DEFAULT_INDEX,
    SLOT,
    STAMP,
    ingest,
    utc_midnight,
)


def import_slot(db: Path, slot: datetime, client: httpx.Client, archives: Path | None) -> None:
    filename = slot.strftime(STAMP) + ".gkg.csv.zip"
    if archives is not None:
        with (archives / filename).open("rb") as stream:
            ingest(db, slot, stream)
        return
    for attempt in range(3):
        try:
            with TemporaryFile() as tmp:
                with client.stream(
                    "GET", "https://data.gdeltproject.org/gdeltv2/" + filename
                ) as resp:
                    resp.raise_for_status()
                    for chunk in resp.iter_bytes():
                        tmp.write(chunk)
                tmp.seek(0)
                ingest(db, slot, tmp)
            return
        except (httpx.TransportError, httpx.HTTPStatusError) as exc:
            if attempt == 2 or (
                isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code < 500
            ):
                raise
            time.sleep(0.5 * 2**attempt)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("end", type=date.fromisoformat)
    parser.add_argument("--db", type=Path, default=DEFAULT_INDEX)
    parser.add_argument("--archives", type=Path, help="directory of previously downloaded ZIPs")
    args = parser.parse_args()
    if args.start >= args.end:
        parser.error("end must follow start")
    slot, end = utc_midnight(args.start), utc_midnight(args.end)
    completed: set[int] = set()
    if args.db.exists():
        with closing(sqlite3.connect(args.db)) as conn:
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='slots'").fetchone():
                completed.update(
                    r[0]
                    for r in conn.execute(
                        "SELECT stamp FROM slots WHERE stamp>=? AND stamp<?",
                        (slot.timestamp(), end.timestamp()),
                    )
                )
    with httpx.Client(timeout=60) as client:
        while slot < end:
            if int(slot.timestamp()) not in completed:
                import_slot(args.db, slot, client, args.archives)
            slot += SLOT


if __name__ == "__main__":
    main()
