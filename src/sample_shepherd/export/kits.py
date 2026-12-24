"""Genre kits: one folder per genre of 16 slots of one-shots, copied from a render, for loading
onto a drum machine's 16 tracks. Each slot can hold a few choices to pick from by ear.

Genres come from the library index's tags (`genre:...`, see organize/tags.py), so index the
master the render came from with a genres file first. Each render file is matched to its index
row by category and file name, since a render keeps the master's file names but moves them into
its own folders. Reads the render and the index only; writes only the output folder.
"""
from __future__ import annotations

import hashlib
import re
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from sample_shepherd.organize.library import category_of
from sample_shepherd.export.check import ELEKTRON_NAME_MAX as NAME_MAX
from sample_shepherd.util import AUDIO, write_csv

# (name in the file, category, words the render path must contain, how many). 16 in all, one
# per track of a Digitakt II.
ROLES = (
    ("KICK", "KICKS", "", 2), ("SNARE", "SNARES", "", 2), ("CLAP", "CLAPS", "", 1),
    ("HAT CL", "HATS", "closed", 1), ("HAT OP", "HATS", "open", 1), ("PERC", "PERC", "", 4),
    ("TOM", "TOMS", "", 1), ("BASS", "SUB", "", 1), ("STAB", "STABS", "", 1),
    ("VOX", "VOX", "", 1), ("FX", "FX", "", 1),
)
TOP = "GENRES"    # the device folder; DRUMS/00_KITS is already Fourier's per-pack kits


@dataclass
class Sample:
    rel: str        # path in the render
    category: str
    pack: str
    genres: set[str]
    size: int


def render_samples(render: Path, rows) -> tuple[list[Sample], int]:
    """Each one-shot in the render with its pack and genres from the index rows (as
    `library.samples` gives them), and how many render files couldn't be matched to exactly
    one row (left out)."""
    by_name: dict[tuple[str | None, str], list[dict]] = defaultdict(list)
    for r in rows:
        by_name[(r["category"], Path(r["path"]).stem)].append(r)
    out, unmatched = [], 0
    for p in sorted(render.rglob("*")):
        if p.suffix.lower() not in AUDIO or p.name.startswith(".") or not p.is_file():
            continue
        rel = p.relative_to(render).as_posix()
        cat = category_of(rel)
        found = by_name.get((cat, p.stem), []) if cat else []
        if len(found) != 1:
            unmatched += 1
            continue
        tags = found[0]["tags"]
        if "kind:loop" in tags:
            continue
        pack = next((t[5:] for t in tags if t.startswith("pack:")), "")
        out.append(Sample(rel, cat, pack, {t[6:] for t in tags if t.startswith("genre:")},
                          p.stat().st_size))
    return out, unmatched


@dataclass
class Pick:
    genre: str
    slot: int
    role: str
    choice: int               # 0 for the first choice of a slot
    sample: Sample | None     # None: no sample of this role in the genre's packs
    choices: int = 1          # choices per slot in this kit, for the name
    top: str = TOP            # the device folder the kit goes in

    @property
    def name(self) -> str:
        """The kit file's name: slot, role and choice letter first, then the sample's own
        name, cut so the device's 32 characters still show the slot and role."""
        letter = f" {'abcdefghijklmnopqrstuvwxyz'[self.choice]}" if self.choices > 1 else ""
        head = f"{self.slot:02d} {self.role}{letter} "
        stem = _middle_cut(Path(self.sample.rel).stem, NAME_MAX - len(head))
        return f"{self.top}/{self.genre}/{head}{stem}{Path(self.sample.rel).suffix}"


def _middle_cut(stem: str, room: int) -> str:
    """`stem` in `room` characters, cut from the middle so its last two words survive: the
    library puts a sample's BPM, key or note there ("Bass_Loop_03_124_Dm")."""
    if len(stem) <= room:
        return stem
    for words in (2, 1):
        tail = "".join(re.split(r"([_ \-])", stem)[-2 * words:])
        if len(tail) <= room // 2:
            return stem[:room - len(tail)].rstrip("_ -") + tail    # no doubled separator
    return stem[:room]


def _order(genre: str, rel: str) -> str:
    # A stable shuffle: the same render and index always give the same kits, and different
    # genres don't all start from the same file.
    return hashlib.sha1(f"{genre}/{rel}".encode()).hexdigest()


def genres_of(samples: list[Sample]) -> list[str]:
    return sorted({g for s in samples for g in s.genres})


def pick(samples: list[Sample], choices: int = 1) -> list[Pick]:
    """For each genre, 16 slots of `choices` picks each. Each pick takes from the pack used
    least so far in that kit, so a kit isn't all one pack."""
    if not 1 <= choices <= 26:
        raise ValueError("choices must be 1 to 26")
    picks = []
    for genre in genres_of(samples):
        pool = [s for s in samples if genre in s.genres]
        used: Counter[str] = Counter()
        slot = 0
        for role, cat, words, n in ROLES:
            cands = sorted((s for s in pool if s.category == cat and words in s.rel.lower()),
                           key=lambda s: _order(genre, s.rel))
            for _ in range(n):
                slot += 1
                for c in range(choices):
                    s = min(cands, key=lambda s: used[s.pack], default=None)   # min keeps the first of ties
                    if s:
                        cands.remove(s)
                        used[s.pack] += 1
                    picks.append(Pick(genre, slot, role, c, s, choices))
    return picks


def write(picks: list[Pick], render: Path, out: Path) -> int:
    """Copy each picked file into `out` and list the picks in `out`/kits.csv. Returns bytes
    copied. `out` must be new or empty, so a rerun never mixes old and new picks."""
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} isn't empty; give a new folder (kits are never written over)")
    done = 0
    for p in picks:
        if p.sample:
            dst = out / p.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(render / p.sample.rel, dst)
            done += p.sample.size
    write_csv(out / "kits.csv", ["kit", "slot", "role", "choice", "file", "pack", "render_path"],
              [(p.genre, p.slot, p.role, p.choice + 1, p.name if p.sample else "",
                p.sample.pack if p.sample else "", p.sample.rel if p.sample else "") for p in picks])
    return done
