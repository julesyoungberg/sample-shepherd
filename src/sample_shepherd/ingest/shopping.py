"""`shopping-list`: which of a playlist's tracks are split into stems, in the inbox, or still
to buy. Reads names only: meta.json in stems_dir, and tags and file names in the inbox.

A track matches when both its title and one of its artists do. A near miss counts as still to
buy, since a wrong "you have it" would hide a track.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable, Iterator
from urllib.parse import quote, urlencode

from sample_shepherd.ingest import pipeline
from sample_shepherd.ingest.identify import artist_names, norm, strip_mix
from sample_shepherd.ingest.spotify import Track

SPLIT, INBOX, TO_BUY = STATUSES = ("split", "inbox", "to-buy")

#: "Title - Remastered 2011", "Title (2009 Remaster)": Spotify says it, stores often don't
_REMASTER = re.compile(r"\s*[-(\[]\s*(\d{4}\s+)?(digital(ly)?\s+)?remaster(ed)?(\s+version)?(\s+\d{4})?\s*[)\]]?\s*$",
                       re.I)
_TRACK_NUMBER = re.compile(r"^\d{1,3}([-.]\d{1,3})?[\s._-]+(?=\S)")

#: normalized title -> the (artist names, where) of each track that has it
Owned = dict[str, list[tuple[set[str], str]]]


#: curly quotes and long dashes, which norm() would drop rather than read as ' and -
_PLAIN = str.maketrans({"\u2018": "'", "\u2019": "'", "\u2010": "-", "\u2011": "-", "\u2013": "-", "\u2014": "-"})


def _key(text: str) -> str:
    text = text.translate(_PLAIN)
    # norm() keeps ASCII only, so a title in another script needs its own spelling to compare
    return norm(text) or text.strip().casefold()


def title_key(title: str) -> str:
    return _key(strip_mix(_REMASTER.sub("", title)))


def names(artists: Iterable[str]) -> set[str]:
    """Each artist as credited ("Earth, Wind & Fire"), and each name in a joint credit."""
    return {n for a in artists for n in (_key(a), *artist_names(a.translate(_PLAIN))) if n}


def _add(owned: Owned, title: str, artists: Iterable[str], where: str) -> None:
    owned.setdefault(title_key(title), []).append((names(artists), where))


def _from_file_name(rel: Path) -> Iterator[tuple[str, list[str]]]:
    """Every (title, possible artists) a purchase's path can mean. Stores name files
    `Artist - Album - 01 Title`, `01 Title` in an `Artist - Album` folder, and so on, so the
    title is the end of the name and an artist anything before it or a folder."""
    folders = [p for folder in rel.parts[:-1] for p in folder.split(" - ")]
    parts = rel.stem.split(" - ")
    for i in range(len(parts)):
        title, before = " - ".join(parts[i:]), [*folders, *parts[:i]]
        artists = [*before, *(_TRACK_NUMBER.sub("", b) for b in before)]
        yield title, artists
        if _TRACK_NUMBER.match(title):
            yield _TRACK_NUMBER.sub("", title), artists


def _tags(source: Path) -> dict:
    from sample_shepherd.ingest import tags
    try:
        return tags.read_tags(source)
    except Exception:       # no [ingest] extra (mutagen), or a file it can't read: go by the file name
        return {}


def split_tracks(stems_dir: Path) -> tuple[Owned, list[str]]:
    """The tracks ingest has filed, and the meta.json files that couldn't be read."""
    owned: Owned = {}
    damaged = []
    for meta in sorted(stems_dir.glob("[!.]*/*/meta.json")):
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
            identity, source = data["identity"], Path(data["source"]["path"])
        except (ValueError, KeyError, TypeError):
            damaged.append(str(meta))
            continue
        if identity.get("artist") and identity.get("title"):
            _add(owned, identity["title"], [identity["artist"]], str(meta.parent))
        else:
            # an unidentified track: only the name of the file it came from says what it is
            for title, artists in _from_file_name(Path(source.parent.name) / source.name):
                _add(owned, title, artists, str(meta.parent))
    return owned, damaged


def inbox_tracks(inbox: Path, read_tags=_tags) -> Owned:
    owned: Owned = {}
    for source in pipeline.find_sources([inbox]):
        t = read_tags(source)
        if t.get("artist") and t.get("title"):
            _add(owned, t["title"], [t["artist"]], str(source))
        for title, artists in _from_file_name(source.relative_to(inbox)):
            _add(owned, title, artists, str(source))
    return owned


def _find(owned: Owned, track: Track) -> str | None:
    wanted = names(track.artists)
    return next((where for have, where in owned.get(title_key(track.title), []) if have & wanted), None)


#: the Canadian store: Qobuz has one per country, with its own catalogue and prices
QOBUZ_STORE = "https://www.qobuz.com/ca-en"


def store_links(track: Track) -> dict[str, str]:
    """A search page per store. Nothing is looked up, so the track may not be sold there."""
    query = " ".join([*track.artists[:1], strip_mix(_REMASTER.sub("", track.title))])
    return {"bandcamp": "https://bandcamp.com/search?" + urlencode({"q": query, "item_type": "t"}),
            "qobuz": f"{QOBUZ_STORE}/search/tracks/{quote(query, safe='')}"}


def rows(tracks: list[Track], split: Owned, inbox: Owned) -> list[dict]:
    """One row per playlist track, in the playlist's order."""
    out = []
    for t in tracks:
        status, path = SPLIT, _find(split, t)
        if path is None:
            status, path = INBOX, _find(inbox, t)
        if path is None:
            status = TO_BUY
        links = store_links(t) if status == TO_BUY else {"bandcamp": None, "qobuz": None}
        out.append({"artist": ", ".join(t.artists), "title": t.title, "status": status, "path": path,
                    "spotify": t.url, **links})
    return out
