"""Tags: words that describe a sample, kept in the library index as `source:value`, for
example `genre:UKG`, `sound:clicky`, `kind:oneshot`, `ableton:vibraphone`, `pack:<folder>`.

They come from a Fourier master's manifest.json, plus a genres file for genres:
- `pack`: the first folder of the sample's source path.
- `genre`: the pack's genres (see `Genres`).
- `kind`: Fourier's labels, `class.oneshot` as `oneshot`, `class.loop` as `loop`, and the
  others as they are (`pad`, `stab`).
- `ableton`: the Ableton tags Fourier read from the file.
- `sound`: the words of Fourier's family name, such as `clicky-snappy-gated`.

A genres file says which packs belong to which genre:

    [genres.UKG]
    keywords = ["garage", "2step"]     # matched, ignoring case, at the start of a word in pack folder names

    [packs]
    "Some Artist Pack" = ["UKG", "LEFTFIELD"]   # for packs whose name doesn't say
"""
from __future__ import annotations

import difflib
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from sample_shepherd.export.check import ELEKTRON_NAME_MAX as NAME_MAX   # a genre names a kit's device folder

_WORD_START = re.compile(r"(?<=[^A-Za-z0-9])[A-Za-z0-9]|(?<=[a-z])[A-Z]")
# shortcut: family names split on "-", so only these two-word descriptors stay whole; add to it
# when another one reads wrong apart.
_PAIRS = {("long", "tail"), ("low", "tuned"), ("gated", "reverb"), ("drum", "machine"), ("hand", "drums")}


@dataclass
class Genres:
    keywords: dict[str, list[str]]     # genre -> lowercase words to find in pack names
    packs: dict[str, list[str]]        # pack name -> genres

    def of(self, pack: str) -> set[str]:
        low = pack.lower()
        # Only at a word start, so "amen" finds "Amen Breaks" but not "Flamenco". A capital
        # after a small letter starts a word too: "AtmosphericGarage".
        starts = {0} | {m.start() for m in _WORD_START.finditer(pack)}
        found = {g for g, words in self.keywords.items()
                 if any(low.startswith(w, i) for w in words for i in starts)}
        return found | set(self.packs.get(pack, ()))


def load_genres(path: Path) -> Genres:
    try:
        data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ValueError(f"{path}: can't read it as TOML ({e})") from None
    for key in set(data) - {"genres", "packs"}:
        raise ValueError(f"{path}: unknown section [{key}] (known: [genres.NAME], [packs])")
    keywords: dict[str, list[str]] = {}
    for name, g in (data.get("genres") or {}).items():
        if not isinstance(g, dict) or set(g) - {"keywords"}:
            raise ValueError(f"{path}: [genres.{name}] takes only `keywords`, a list of words")
        words = g.get("keywords", [])
        if not isinstance(words, list) or not all(isinstance(w, str) and w.strip() for w in words):
            raise ValueError(f"{path}: [genres.{name}] keywords must be a list of words")
        if not name.strip() or "/" in name or len(name) > NAME_MAX:
            raise ValueError(f"{path}: genre {name!r} must be 1 to {NAME_MAX} characters "
                             f"with no '/', since it names a device folder")
        keywords[name] = [w.lower() for w in words]
    packs: dict[str, list[str]] = {}
    for pack, gs in (data.get("packs") or {}).items():
        if not isinstance(gs, list) or not all(isinstance(g, str) for g in gs):
            raise ValueError(f"{path}: [packs] {pack!r} must be a list of genres")
        for g in gs:
            if g not in keywords:
                close = difflib.get_close_matches(g, keywords, n=1)
                hint = f"; did you mean {close[0]!r}?" if close else ""
                raise ValueError(f"{path}: [packs] {pack!r} names genre {g!r}, which has no "
                                 f"[genres.{g}] section{hint}")
        packs[pack] = gs
    return Genres(keywords, packs)


def _sound_words(family: str) -> list[str]:
    words = [w for w in family.lower().split("-") if w and not w.isdigit()]
    out, i = [], 0
    while i < len(words):
        if i + 1 < len(words) and (words[i], words[i + 1]) in _PAIRS:
            out.append(f"{words[i]}-{words[i + 1]}")
            i += 2
        else:
            out.append(words[i])
            i += 1
    return out


def packs(man: dict) -> set[str]:
    """Every source pack a master's manifest names."""
    return {e["src"].split("/", 1)[0] for c in man["categories"].values() for e in (c or {}).get("entries") or []
            if isinstance(e, dict) and e.get("src")}


def from_manifest(man: dict, genres: Genres | None = None) -> dict[str, set[str]]:
    """{path in the master (CATEGORY/out): its tags} for each entry of a master's manifest.
    shortcut: keyed by Fourier's master layout, CATEGORY/out; a master laid out otherwise gets
    no tags, which the index's "N tagged" count shows."""
    out: dict[str, set[str]] = {}
    for cat, c in man["categories"].items():
        for e in (c or {}).get("entries") or []:
            if not isinstance(e, dict) or not e.get("src") or not e.get("out"):
                continue
            pack = e["src"].split("/", 1)[0]
            tags = {f"pack:{pack}"}
            tags |= {f"genre:{g}" for g in (genres.of(pack) if genres else ())}
            for label in e.get("labels") or []:
                tags.add(f"kind:{label.removeprefix('class.')}")
            tags |= {f"ableton:{t.lower()}" for t in e.get("ableton") or [] if isinstance(t, str)}
            tags |= {f"sound:{w}" for w in _sound_words(e.get("family") or "")}
            out.setdefault(f"{cat}/{e['out']}", set()).update(tags)
    return out


def matches(tags: list[str], wanted: str) -> bool:
    """`wanted` is a whole tag (`genre:UKG`) or only its value (`UKG`), in any case."""
    w = wanted.lower()
    return any(t.lower() == w or t.split(":", 1)[-1].lower() == w for t in tags)
