"""Lay out a stems render by the kind of sound (DRUMS/BREAKS, BASS, KEYS, ...) instead of
Fourier's categories and BPM folders, for STEMS/ on a sampler. BPM and key stay in the file
names. The loops are Fourier's picks; this only decides where each one goes.

Fourier routes a vocal loop to VOX, which takes one-shots only, so few vocal loops reach its
master. VOCALS therefore also takes the loudest vocal loops of each track straight from the
stems folder (`vocal_loops`), converted to the render's format.

Drums, bass, vocals, guitar and piano come from the stem the loop was cut from. The drum
kinds and the instruments in "other" come from CLAP: the loop's sound compared with a text
description of each kind (`fourier search`). A loop no description clearly wins goes to OTHER.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import wave
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from sample_shepherd.export.kits import _middle_cut
from sample_shepherd.ingest import slicing
from sample_shepherd.util import write_csv

TOP = "STEMS"

# Every device folder name, in one place: kind -> folder under STEMS/.
FOLDERS = {
    "breaks": "DRUMS/BREAKS",
    "tops": "DRUMS/TOPS",
    "percussion": "DRUMS/PERCUSSION",
    "bass": "BASS",
    "vocals": "VOCALS",
    "keys": "KEYS",
    "guitar": "GUITAR",
    "horns": "HORNS-WINDS",
    "strings": "STRINGS",
    "synths": "SYNTHS",
    "fx": "TEXTURES-FX",
    "other": "OTHER",
}

# Stems that say the kind on their own (Demucs htdemucs_6s adds guitar and piano).
STEM_KIND = {"bass": "bass", "vocals": "vocals", "guitar": "guitar", "piano": "keys"}

# Text descriptions CLAP compares the loops with, per stem.
FX_PROMPT = "an impact, whoosh, riser or ambience"
DRUM_PROMPTS = {
    "fx": FX_PROMPT,
    "breaks": "a drum break with kick and snare",
    "tops": "hi-hats and cymbals only, no kick drum",
    "percussion": "hand percussion, congas, bongos and shakers",
}
OTHER_PROMPTS = {
    "fx": FX_PROMPT,
    "keys": "piano, electric piano or organ",
    "guitar": "electric or acoustic guitar",
    "horns": "saxophone, trumpet or flute",
    "strings": "string section, violins and cellos",
    "synths": "synthesizer",
}
# shortcut: thresholds picked by listening to the top matches on the Dec 2026 stems library;
# retune if a new library's OTHER folder gets too big or folders get wrong sounds.
MIN_SIM = 0.30      # a kind's description must match at least this well
MARGIN = 0.02       # and beat the next kind by this much

SPLIT_OVER = 40     # a folder with more files than this gets one subfolder per character
MIN_GROUP = 6       # characters with fewer files than this share a "mixed" subfolder
_NOT_CHARACTER = re.compile(r"^(\d+(-\d+)?bpm|bass|lead|chords|acid|live|tops|full|classic|\d+)$")

VOCALS_PER_TRACK = 2     # loudest 4-bar vocal loops taken from each track
NAME_MAX = 44            # as long as the render's own loop names

Search = Callable[[str, int], list[tuple[str, float]]]   # (text, top) -> [(path, sim)]


@dataclass
class Loop:
    src: str          # library-relative source path, from the manifest
    category: str     # Fourier's category
    family: str       # Fourier's folder name, e.g. "lead-120-135bpm-swelling"
    render: str       # path in the render


@dataclass
class Placed:
    loop: Loop
    kind: str
    rel: str          # path under the output folder: STEMS/<folder>[/<character>]/<name>


def stem_of(src: str) -> str:
    """The stem a loop was cut from: ingest writes loops to <track>/loops/<stem>/."""
    m = re.search(r"/loops/([^/]+)/", src)
    return m.group(1) if m else ""


def loops(manifest: dict, render: Path) -> tuple[list[Loop], int]:
    """The manifest's loops with their file in the render, and how many entries had none."""
    by_name: dict[str, list[str]] = defaultdict(list)
    for p in render.rglob("*.wav"):
        rel = p.relative_to(render).as_posix()
        if "_SLICE/" not in rel:
            by_name[p.name].append(rel)
    out, missing = [], 0
    for cat, v in manifest["categories"].items():
        for e in v.get("entries", []):
            found = by_name.get(Path(e["out"]).name, [])
            if len(found) != 1:
                missing += 1
                continue
            out.append(Loop(e["src"], cat, e.get("family", ""), found[0]))
    return out, missing


def fourier_text_search(cfg, run=subprocess.run) -> Search:
    """Search Fourier's CLAP index with a text description (`fourier search --json`, patch 0015)."""
    from sample_shepherd.organize import fourier

    def search(text: str, top: int) -> list[tuple[str, float]]:
        r = run(fourier.command(cfg, "search", "--json", "--top", str(top), text),
                env=fourier.env_for(cfg), capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            raise RuntimeError(f"fourier search failed: {r.stderr.strip()[-500:]}")
        for line in r.stdout.splitlines():
            if line.startswith("{"):
                return [(x["path"], float(x["sim"])) for x in json.loads(line)["results"]]
        raise RuntimeError(f"fourier search gave no results line for {text!r}")
    return search


def kinds(loops_: list[Loop], library: Path, search: Search) -> tuple[dict[str, str], int]:
    """src -> kind for every loop, and how many CLAP-sorted loops got no score at all. The
    stem decides first; Fourier's category never does (it partly comes from song titles).
    One `search` per description, over the whole library."""
    sims: dict[str, dict[str, float]] = defaultdict(dict)
    texts = {**{t: k for k, t in DRUM_PROMPTS.items()}, **{t: k for k, t in OTHER_PROMPTS.items()}}
    for text in texts:
        for path, sim in search(text, 100000):
            for kind in [k for k, t in {**DRUM_PROMPTS, **OTHER_PROMPTS}.items() if t == text]:
                sims[str(Path(path).resolve())][kind] = sim
    out, unscored, sorted_ = {}, 0, 0
    for lp in loops_:
        stem = stem_of(lp.src)
        if stem in STEM_KIND:
            out[lp.src] = STEM_KIND[stem]
            continue
        prompts = DRUM_PROMPTS if stem == "drums" else OTHER_PROMPTS
        sim = sims.get(str((library / lp.src).resolve()))
        sorted_ += 1
        if not sim:
            unscored += 1
        out[lp.src] = best(sim or {}, prompts, "breaks" if stem == "drums" else "other")
    if sorted_ and unscored == sorted_:
        raise RuntimeError(f"CLAP gave no score to any of {sorted_} loops: do the paths from "
                           f"`fourier search` lie under {library}?")
    return out, unscored


def best(sim: dict[str, float], prompts: dict[str, str], fallback: str) -> str:
    """The kind whose description matches clearly best, else `fallback`."""
    ranked = sorted(((sim.get(k, 0.0), k) for k in prompts), reverse=True)
    if not ranked or ranked[0][0] < MIN_SIM:
        return fallback
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < MARGIN:
        return fallback
    return ranked[0][1]


def character(family: str) -> str:
    """The sound words of a Fourier folder name, without its role and BPM:
    "lead-120-135bpm-swelling" -> "swelling", "075-080bpm" -> ""."""
    family = re.sub(r"\d+-\d+bpm|\d+bpm", "", family)
    words = [w for w in family.split("-") if w and not _NOT_CHARACTER.match(w)]
    return "-".join(words)


def place(loops_: list[Loop], kind_of: dict[str, str]) -> list[Placed]:
    """Each loop's path under STEMS/. Folders over SPLIT_OVER files split by character."""
    by_kind: dict[str, list[Loop]] = defaultdict(list)
    for lp in loops_:
        by_kind[kind_of[lp.src]].append(lp)
    out = []
    for kind, mine in sorted(by_kind.items()):
        folder = f"{TOP}/{FOLDERS[kind]}"
        counts = Counter(character(lp.family) for lp in mine)
        for lp in sorted(mine, key=lambda x: x.render):
            sub = ""
            if len(mine) > SPLIT_OVER:
                c = character(lp.family)
                sub = (c if c and counts[c] >= MIN_GROUP else "mixed") + "/"
            out.append(Placed(lp, kind, f"{folder}/{sub}{Path(lp.render).name}"))
    return out


def check_paths(placed: list[Placed], vocals: list[Path]) -> None:
    """Refuse before copying anything when two files would share a path, letter case aside
    (the Mac's disk and the device ignore case)."""
    rels = [p.rel for p in placed] + [vocal_rel(f) for f in vocals]
    taken = Counter(r.lower() for r in rels)
    if dup := [r for r in rels if taken[r.lower()] > 1]:
        raise ValueError(f"{len(dup)} files would share a path, e.g. {dup[0]}")


def write(placed: list[Placed], render: Path, out: Path) -> int:
    """Copy each loop to its place in `out` (new or empty) and list them in stems.csv.
    Returns bytes copied."""
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} isn't empty; give a new folder")
    check_paths(placed, [])
    done = 0
    for p in placed:
        dst = out / p.rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(render / p.loop.render, dst)
        done += dst.stat().st_size
    write_csv(out / "stems.csv", ["path", "kind", "category", "family", "source", "render_path"],
              [(p.rel, p.kind, p.loop.category, p.loop.family, p.loop.src, p.loop.render) for p in placed])
    return done


def _rms(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        a = slicing._samples(w.readframes(w.getnframes()), w.getsampwidth())
    return math.sqrt(sum(x * x for x in a[::64]) / max(1, len(a[::64])))


def _index(path: Path) -> int:
    m = re.search(r"(\d+)$", path.stem)
    return int(m.group(1)) if m else 0


def vocal_loops(stems_dir: Path, per_track: int = VOCALS_PER_TRACK, skip: set[str] = frozenset()) -> list[Path]:
    """The loudest 4-bar vocal loops of each track (more voice, less bleed), no two next to
    each other in the song. `skip`: library-relative paths already picked."""
    out = []
    for folder in sorted(stems_dir.glob("*/*/loops/vocals")):
        files = [f for f in folder.glob("* 4bar *.wav")
                 if f.relative_to(stems_dir).as_posix() not in skip]
        taken: list[Path] = []
        for f in sorted(files, key=_rms, reverse=True):
            if len(taken) == per_track:
                break
            if all(abs(_index(f) - _index(t)) > 1 for t in taken):
                taken.append(f)
        out += sorted(taken)
    return out


def vocal_name(path: Path) -> str:
    """The device name of a vocal loop: its file name with underscores for spaces, cut from
    the middle so the BPM, key and bar tags survive."""
    stem = re.sub(r"\s+", "_", path.stem)
    return _middle_cut(stem, NAME_MAX) + ".wav"


def vocal_rel(path: Path) -> str:
    return f"{TOP}/{FOLDERS['vocals']}/{vocal_name(path)}"


def ffmpeg_convert(src: Path, dst: Path) -> None:
    """src as 48 kHz 16-bit stereo WAV, the render's format."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-ac", "2",
                        "-ar", "48000", "-c:a", "pcm_s16le", str(dst)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg failed on {src.name}: {r.stderr.strip()[-300:]}")


def write_vocals(files: list[Path], stems_dir: Path, out: Path,
                 convert: Callable[[Path, Path], None] = ffmpeg_convert) -> list[tuple[str, str]]:
    """Convert each vocal loop into STEMS/VOCALS of `out`. Returns (path, source) pairs."""
    done = []
    for f in files:
        rel = vocal_rel(f)
        dst = out / rel
        if dst.exists():
            raise ValueError(f"{rel} is already there")
        dst.parent.mkdir(parents=True, exist_ok=True)
        convert(f, dst)
        done.append((rel, f.relative_to(stems_dir).as_posix()))
    return done
