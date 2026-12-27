"""The library index: a SQLite cache of a curated library (a Fourier master, or any folder of
samples) that the desktop app's browser queries. One row per audio file: path, folder,
category, duration, sample rate, channels, size, content hash, when given Fourier's
ratings, the review verdict and, when given tags (organize/tags.py), its tags.

The library is only read. The index is incremental: a file whose size and modification time
match its row is not read again, so a rerun after a small change is quick.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

from sample_shepherd.evaluate import CATEGORIES
from sample_shepherd.sync.projects import sha256
from sample_shepherd.util import AUDIO, StopRequested, wav_info

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS samples (
    path        TEXT PRIMARY KEY,   -- relative to the library root, forward slashes
    folder      TEXT NOT NULL,      -- the path's folder ('' at the top)
    category    TEXT,               -- e.g. KICKS, from the folder names; NULL if none matches
    duration    REAL,               -- seconds; NULL when the header doesn't say (non-WAV)
    sample_rate INTEGER,
    channels    INTEGER,
    size        INTEGER NOT NULL,
    mtime_ns    INTEGER NOT NULL,
    sha256      TEXT NOT NULL,
    rating      TEXT                -- Fourier's review verdict (keep, drop, misfiled); NULL if unrated
);
CREATE TABLE IF NOT EXISTS tags (
    path TEXT NOT NULL,                 -- a samples row
    tag  TEXT NOT NULL,                 -- source:value, e.g. genre:UKG (organize/tags.py)
    PRIMARY KEY (path, tag)
);
CREATE INDEX IF NOT EXISTS tags_tag ON tags (tag);
CREATE INDEX IF NOT EXISTS samples_folder ON samples (folder);
CREATE INDEX IF NOT EXISTS samples_category ON samples (category);
"""

_NUMBERED = re.compile(r"^\d+_")      # a render numbers category folders: 01_KICKS


def category_of(rel: str) -> str | None:
    """The category a file is in. Both layouts work: KICKS/... and, at four levels,
    DRUMS/01_KICKS/.... A numbered folder wins over a bare one: FX and VOX are section
    folders as well as categories, so FX/18_BLIPS/... is BLIPS and FX/impacts/... is FX."""
    parts = rel.split("/")[:-1]
    for numbered in (True, False):
        for part in parts:
            if bool(_NUMBERED.match(part)) == numbered and _NUMBERED.sub("", part).upper() in CATEGORIES:
                return _NUMBERED.sub("", part).upper()
    return None


@dataclass
class Changes:
    """What an index run does: files to read (new or changed) and rows to drop."""
    add: list[str] = field(default_factory=list)
    update: list[str] = field(default_factory=list)
    unchanged: int = 0
    remove: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)   # unreadable: "path: reason"
    bytes_to_read: int = 0
    stats: dict[str, os.stat_result] = field(default_factory=dict)

    def counts(self) -> dict[str, int]:
        return {"added": len(self.add), "updated": len(self.update),
                "unchanged": self.unchanged, "removed": len(self.remove), "skipped": len(self.skipped)}


def _check_paths(root: Path, db: Path) -> None:
    if not root.is_dir():
        raise ValueError(f"not a folder: {root}")
    if root.resolve() in db.resolve().parents:
        raise ValueError(f"{db} is inside the library {root}; the library is read-only, "
                         f"so put the index somewhere else")


def _connect_ro(db: Path) -> sqlite3.Connection | None:
    return sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True) if db.exists() else None


def _check_root(con: sqlite3.Connection, root: Path, db: Path) -> None:
    try:
        row = con.execute("SELECT value FROM meta WHERE key = 'root'").fetchone()
    except sqlite3.DatabaseError as e:
        raise ValueError(f"{db} isn't a library index ({e}); pass another --db") from None
    if row and row[0] != str(root.resolve()):
        raise ValueError(f"{db} already indexes {row[0]}; pass another --db for {root}")


def _walk(root: Path, skipped: list[str]):
    """(relative path, stat) for each audio file. A file that can't be read (a broken
    symlink, no permission) goes in `skipped`: one bad file in a big library shouldn't stop
    the rest being indexed."""
    for dp, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for f in sorted(files):
            if f.lower().endswith(AUDIO) and not f.startswith("."):
                p = Path(dp) / f
                rel = p.relative_to(root).as_posix()
                try:
                    yield rel, p.stat()
                except OSError as e:
                    skipped.append(f"{rel}: {e.strerror or e}")


def scan(root: Path, db: Path) -> Changes:
    """Compare the library with the index. Reads only; doesn't create the index."""
    root, db = Path(root), Path(db)
    _check_paths(root, db)
    known: dict[str, tuple[int, int]] = {}
    con = _connect_ro(db)
    if con:
        with con:
            _check_root(con, root, db)
            known = {p: (s, m) for p, s, m in con.execute("SELECT path, size, mtime_ns FROM samples")}
        con.close()
    ch = Changes()
    for rel, st in _walk(root, ch.skipped):
        ch.stats[rel] = st
        old = known.pop(rel, None)
        if old == (st.st_size, st.st_mtime_ns):
            ch.unchanged += 1
            continue
        (ch.add if old is None else ch.update).append(rel)
        ch.bytes_to_read += st.st_size
    ch.remove = sorted(known)
    return ch


def samples(db: Path) -> Iterator[dict]:
    """Each indexed sample, by path, as the library browser shows it, with its sorted tags."""
    con = _connect_ro(db)
    if con is None:
        raise ValueError(f"no index at {db}; run `sample-shepherd library index` first")
    con.row_factory = sqlite3.Row
    with closing(con):
        try:
            has_tags = con.execute("SELECT 1 FROM sqlite_master WHERE name = 'tags'").fetchone()
            tags = ("(SELECT group_concat(tag, char(31)) FROM (SELECT tag FROM tags t "
                    "WHERE t.path = s.path ORDER BY tag))") if has_tags else "NULL"
            cur = con.execute("SELECT path, folder, category, duration, sample_rate, channels, size, "
                              f"sha256, rating, {tags} AS tags FROM samples s ORDER BY path")
        except sqlite3.DatabaseError as e:
            raise ValueError(f"{db} isn't a library index ({e})") from None
        for r in cur:
            d = dict(r)
            d["tags"] = d["tags"].split("\x1f") if d["tags"] else []
            yield d


def root(db: Path) -> str:
    """The folder the index was built from, so a caller can find each sample's file.
    Call after `samples`, which reports a missing or invalid index."""
    with closing(_connect_ro(db)) as con:
        return con.execute("SELECT value FROM meta WHERE key = 'root'").fetchone()[0]


def load_ratings(path: Path) -> dict[str, str]:
    """{master path: verdict} from Fourier's ratings.json. Each rating records `out`, the
    file's path in the master, so it matches index rows without the manifest."""
    store = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(store, dict) or not isinstance(store.get("ratings"), dict):
        raise ValueError(f"{path}: not a Fourier ratings file (no 'ratings')")
    return {r["out"]: r["verdict"].lower() for r in store["ratings"].values()
            if isinstance(r, dict) and r.get("out") and isinstance(r.get("verdict"), str)}


def _eta(t0: float, read: int, to_read: int) -> int | None:
    return round((to_read - read) * (time.monotonic() - t0) / read) if read else None


def index(root: Path, db: Path, changes: Changes | None = None,
          ratings: dict[str, str] | None = None, tags: dict[str, set[str]] | None = None,
          keep_genres: bool = False,
          progress=lambda done, total, read, eta_s: None, stop=lambda: False) -> dict[str, int]:
    """Bring the index at `db` up to date with the library at `root`. Returns counts.
    `ratings` (from `load_ratings`) replaces every row's rating, and `tags` (path -> tags) every
    row's tags (but the `genre:` ones when `keep_genres`); without them they're kept.
    `progress` is called after each file read with files done and to read, bytes read, and
    the estimated seconds left (None until something is read). When `stop()` turns true it
    raises StopRequested between files, after saving what it read and dropping files that
    are gone: the next run goes on from there. Ctrl-C does the same."""
    root, db = Path(root), Path(db)
    ch = changes or scan(root, db)
    todo = ch.add + ch.update
    t0, read, to_read = time.monotonic(), 0, ch.bytes_to_read
    db.parent.mkdir(parents=True, exist_ok=True)
    fresh = not db.exists() or db.stat().st_size == 0
    con = sqlite3.connect(db)
    stopped = False
    try:
        with con:
            if not fresh:   # before SCHEMA, so a db that isn't an index gets no tables
                _check_root(con, root, db)
            con.executescript(SCHEMA)
            con.execute("INSERT OR REPLACE INTO meta VALUES ('root', ?)", (str(root.resolve()),))
            try:
                for n, rel in enumerate(todo, 1):
                    if stop():
                        stopped = True
                        break
                    try:
                        digest = sha256(root / rel)
                    except OSError as e:          # unreadable, or gone since the scan
                        ch.skipped.append(f"{rel}: {e.strerror or e}")
                        (ch.add if rel in ch.add else ch.update).remove(rel)
                        to_read -= ch.stats[rel].st_size   # so the estimate still reaches 0
                        progress(n, len(todo), read, _eta(t0, read, to_read))
                        continue
                    st, info = ch.stats[rel], wav_info(root / rel)
                    folder = rel.rpartition("/")[0]
                    con.execute(
                        "INSERT OR REPLACE INTO samples VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, "
                        "(SELECT rating FROM samples WHERE path = ?))",
                        (rel, folder, category_of(rel), info and info.seconds, info and info.rate,
                         info and info.channels, st.st_size, st.st_mtime_ns, digest, rel))
                    read += st.st_size
                    progress(n, len(todo), read, _eta(t0, read, to_read))
            except KeyboardInterrupt:   # Ctrl-C: keep what was read, as Stop does, not roll it all back
                stopped = True
            # Files gone from the library go even on a stop: the scan already saw they're gone.
            con.executemany("DELETE FROM samples WHERE path = ?", [(p,) for p in ch.remove])
            con.executemany("DELETE FROM tags WHERE path = ?", [(p,) for p in ch.remove])
            if not stopped:
                if ratings is not None:
                    con.execute("UPDATE samples SET rating = NULL")
                    con.executemany("UPDATE samples SET rating = ? WHERE path = ?", [(v, p) for p, v in ratings.items()])
                if tags is not None:
                    # Without genres (keep_genres), the genre tags of an earlier run stay: the
                    # app's Index button re-indexes without a genres file.
                    con.execute("DELETE FROM tags" + (" WHERE tag NOT LIKE 'genre:%'" if keep_genres else ""))
                    con.executemany("INSERT OR IGNORE INTO tags SELECT path, ? FROM samples WHERE path = ?",
                                    [(t, p) for p, ts in tags.items() for t in ts])
    finally:
        con.close()
    if stopped:   # after the `with` committed the files read so far
        raise StopRequested
    return ch.counts()
