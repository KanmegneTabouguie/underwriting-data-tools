"""Local index of immutable, quarter-hour GDELT GKG 2.1 standard-feed archives."""

import calendar
import hashlib
import html
import math
import re
import sqlite3
import unicodedata
import uuid
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import BinaryIO
from urllib.parse import urlsplit
from zipfile import ZipFile

from underwriting_tools.domain.adverse_media import TONE_THRESHOLD, Article

SLOT = timedelta(minutes=15)
STAMP = "%Y%m%d%H%M%S"
DEFAULT_INDEX = Path("var/gdelt.sqlite3")


def name_key(name: str) -> str:
    normalized = " ".join(unicodedata.normalize("NFKC", name).casefold().split())
    return hashlib.sha256(normalized.encode()).hexdigest()


def window(end: date, months: int) -> tuple[datetime, datetime]:
    year, month = divmod(end.year * 12 + end.month - 1 - months, 12)
    start = end.replace(
        year=year, month=month + 1, day=min(end.day, calendar.monthrange(year, month + 1)[1])
    )
    return utc_midnight(start), utc_midnight(end)


def utc_midnight(day: date) -> datetime:
    return datetime.combine(day, datetime.min.time(), UTC)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS metadata (id INTEGER PRIMARY KEY CHECK(id=1), instance TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS slots (stamp INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS articles (id INTEGER PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL,
    published INTEGER NOT NULL, tone REAL NOT NULL, domain TEXT NOT NULL, slot INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS mentions (name_hash TEXT NOT NULL, article INTEGER NOT NULL,
    PRIMARY KEY (name_hash, article)) WITHOUT ROWID;
"""


# Preserve valid UTF-8 within mixed-encoding publisher metadata. Only isolated
# undecodable bytes get the Windows-1252 fallback (e.g. 0xF1 becomes ñ).
_LEGACY_BYTES = {
    0xDC00 + byte: bytes([byte]).decode("cp1252", errors="replace") for byte in range(0x80, 0x100)
}


def _decode_record(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="surrogateescape").translate(_LEGACY_BYTES)


def ingest(db: Path, slot: datetime, archive: BinaryIO) -> None:
    if slot.utcoffset() != timedelta(0) or slot.minute % 15 or slot.second or slot.microsecond:
        raise ValueError("archive slot must be a UTC quarter hour")
    stamp = slot.strftime(STAMP)
    db.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db, timeout=60)) as conn, ZipFile(archive) as zipped:
        conn.executescript(_SCHEMA)
        with conn:
            conn.execute("INSERT OR IGNORE INTO metadata VALUES (1, ?)", (uuid.uuid4().hex,))
            inserted = conn.execute(
                "INSERT OR IGNORE INTO slots VALUES (?)", (int(slot.timestamp()),)
            )
            if not inserted.rowcount:
                return
            with zipped.open(f"{stamp}.gkg.csv") as rows:
                count = 0
                for raw in rows:
                    fields = _decode_record(raw).rstrip("\r\n").split("\t")
                    if len(fields) != 27 or not fields[0].startswith(stamp + "-"):
                        raise ValueError("unexpected GKG record or archive slot")
                    count += 1
                    if fields[2] != "1":  # Web documents only
                        continue
                    names = {
                        name_key(n)
                        for column in (fields[11], fields[13])
                        for n in column.split(";")
                        if n.strip()
                    }
                    for column in (fields[12], fields[14]):
                        for occurrence in column.split(";"):
                            name, sep, offset = occurrence.rpartition(",")
                            if sep and offset.isdecimal() and name.strip():
                                names.add(name_key(name))
                    if not names:
                        continue
                    tone = float(fields[15].split(",")[0])
                    if not math.isfinite(tone) or not -100 <= tone <= 100:
                        raise ValueError("invalid GKG tone")
                    if tone >= TONE_THRESHOLD:
                        continue
                    title = re.search(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", fields[26], re.S)
                    if not title or not title[1].strip():
                        continue
                    precise = re.search(
                        r"<PAGE_PRECISEPUBTIMESTAMP>(\d{14})</PAGE_PRECISEPUBTIMESTAMP>", fields[26]
                    )
                    published = datetime.strptime(
                        precise[1] if precise else fields[1], STAMP
                    ).replace(tzinfo=UTC)
                    article = Article(
                        title=html.unescape(title[1]),
                        url=fields[4],
                        published=published,
                        tone=tone,
                        domain=urlsplit(fields[4]).hostname or "",
                    )
                    row = conn.execute(
                        "INSERT INTO articles(title,url,published,tone,domain,slot) "
                        "VALUES(?,?,?,?,?,?)",
                        (
                            article.title,
                            article.url,
                            int(published.timestamp()),
                            tone,
                            article.domain,
                            int(slot.timestamp()),
                        ),
                    )
                    conn.executemany(
                        "INSERT INTO mentions VALUES (?,?)", ((n, row.lastrowid) for n in names)
                    )
                if not count:
                    raise ValueError("empty GKG archive")


class CoverageError(Exception):
    pass


class NewsIndex:
    def __init__(self, path: Path = DEFAULT_INDEX):
        self.path = path

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)

    def coverage(self, start: datetime, end: datetime) -> str:
        with closing(self._connect()) as conn:
            covered = conn.execute(
                "SELECT COUNT(*) FROM slots WHERE stamp >= ? AND stamp < ?",
                (int(start.timestamp()), int(end.timestamp())),
            ).fetchone()[0]
            if covered != (end - start) // SLOT:
                raise CoverageError
            return str(conn.execute("SELECT instance FROM metadata WHERE id=1").fetchone()[0])

    def search(self, key: str, start: datetime, end: datetime) -> list[Article]:
        bounds = (int(start.timestamp()), int(end.timestamp()))
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT title,url,published,tone,domain FROM mentions
                JOIN articles ON articles.id=mentions.article
                WHERE name_hash=? AND slot>=? AND slot<? AND published>=? AND published<?
                """,
                (key, *bounds, *bounds),
            )
            return [
                Article(title=t, url=u, published=datetime.fromtimestamp(p, UTC), tone=s, domain=d)
                for t, u, p, s, d in rows
            ]
