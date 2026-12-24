"""Genre kits: one folder of 16 one-shots per genre, copied from a render, for loading onto a
drum machine's 16 tracks.

A sample's genre comes from the pack it was taken from (the first folder of its source path in
the master's manifest). A genres file says which packs belong to which genre:

    [genres.UKG]
    keywords = ["garage", "2step"]     # matched, ignoring case, at the start of a word in pack folder names

    [packs]
    "Some Artist Pack" = ["UKG", "LEFTFIELD"]   # for packs whose name doesn't say

Each render file is matched to its manifest entry by category and file name, since a render
keeps the master's file names but moves them into its own folders. Reads the render and the
master only; writes only the output folder.
"""
from __future__ import annotations

import difflib
import hashlib
import re
import shutil
import tomllib
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from sample_shepherd.export.check import ELEKTRON_NAME_MAX
from sample_shepherd.organize.library import category_of
from sample_shepherd.util import AUDIO

# (name in the file, category, words the render path must contain, how many). 16 in all, one
# per track of a Digitakt II.
ROLES = (
    ("KICK", "KICKS", "", 2), ("SNARE", "SNARES", "", 2), ("CLAP", "CLAPS", "", 1),
    ("HAT CL", "HATS", "closed", 1), ("HAT OP", "HATS", "open", 1), ("PERC", "PERC", "", 4),
    ("TOM", "TOMS", "", 1), ("BASS", "SUB", "", 1), ("STAB", "STABS", "", 1),
    ("VOX", "VOX", "", 1), ("FX", "FX", "", 1),
)
_WORD_START = re.compile(r"(?<=[^A-Za-z0-9])[A-Za-z0-9]|(?<=[a-z])[A-Z]")
TOP = "GENRES"    # the device folder; DRUMS/00_KITS is already Fourier's per-pack kits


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
        if not name.strip() or "/" in name or len(name) > ELEKTRON_NAME_MAX:
            raise ValueError(f"{path}: genre {name!r} must be 1 to {ELEKTRON_NAME_MAX} characters "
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


@dataclass
class Sample:
    rel: str        # path in the render
    category: str
    pack: str
    size: int


def render_samples(render: Path, man: dict) -> tuple[list[Sample], int]:
    """Each one-shot in the render with its source pack, and how many render files couldn't be
    matched to exactly one manifest entry (left out)."""
    entries: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for cat, c in man["categories"].items():
        for e in (c or {}).get("entries") or []:
            if isinstance(e, dict) and e.get("src") and e.get("out"):
                entries[(cat, Path(e["out"]).stem)].append(e)
    out, unmatched = [], 0
    for p in sorted(render.rglob("*")):
        if p.suffix.lower() not in AUDIO or p.name.startswith(".") or not p.is_file():
            continue
        rel = p.relative_to(render).as_posix()
        cat = category_of(rel)
        found = entries.get((cat, p.stem), []) if cat else []
        if len(found) != 1:
            unmatched += 1
            continue
        if "class.loop" in (found[0].get("labels") or []):
            continue
        out.append(Sample(rel, cat, found[0]["src"].split("/", 1)[0], p.stat().st_size))
    return out, unmatched


@dataclass
class Pick:
    genre: str
    slot: int
    role: str
    sample: Sample | None     # None: no sample of this role in the genre's packs

    @property
    def name(self) -> str:
        """The kit file's name: slot and role first, then the sample's own name, cut so the
        device's 32 characters still show the slot and role."""
        stem = f"{self.slot:02d} {self.role} {Path(self.sample.rel).stem}"[:ELEKTRON_NAME_MAX]
        return f"{TOP}/{self.genre}/{stem}{Path(self.sample.rel).suffix}"


def _order(genre: str, rel: str) -> str:
    # A stable shuffle: the same render and genres file always give the same kits, and
    # different genres don't all start from the same file.
    return hashlib.sha1(f"{genre}/{rel}".encode()).hexdigest()


def pick(samples: list[Sample], genres: Genres) -> list[Pick]:
    """16 picks per genre, in genre order. Each pick takes from the pack used least so far in
    that kit, so a kit isn't all one pack."""
    pack_genres = {s.pack: genres.of(s.pack) for s in samples}
    picks = []
    for genre in genres.keywords:
        pool = [s for s in samples if genre in pack_genres[s.pack]]
        used: Counter[str] = Counter()
        slot = 0
        for role, cat, words, n in ROLES:
            cands = sorted((s for s in pool if s.category == cat and words in s.rel.lower()),
                           key=lambda s: _order(genre, s.rel))
            for _ in range(n):
                slot += 1
                s = min(cands, key=lambda s: used[s.pack], default=None)   # min keeps the first of ties
                if s:
                    cands.remove(s)
                    used[s.pack] += 1
                picks.append(Pick(genre, slot, role, s))
    return picks


def write(picks: list[Pick], render: Path, out: Path) -> int:
    """Copy each picked file into `out` and list the picks in `out`/kits.csv. Returns bytes
    copied. `out` must be new or empty, so a rerun never mixes old and new picks."""
    from sample_shepherd.util import write_csv
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} isn't empty; give a new folder (kits are never written over)")
    done = 0
    for p in picks:
        if p.sample:
            dst = out / p.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(render / p.sample.rel, dst)
            done += p.sample.size
    write_csv(out / "kits.csv", ["genre", "slot", "role", "file", "pack", "render_path"],
              [(p.genre, p.slot, p.role, p.name if p.sample else "", p.sample.pack if p.sample else "",
                p.sample.rel if p.sample else "") for p in picks])
    return done
