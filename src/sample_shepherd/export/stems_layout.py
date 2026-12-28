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
import statistics
import subprocess
import wave
import zlib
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
    "breaks": "breakbeat drum loop",
    "tops": "hi-hat loop",
    "percussion": "conga and bongo percussion loop",
}
OTHER_PROMPTS = {
    "fx": FX_PROMPT,
    "keys": "piano, electric piano or organ",
    "guitar": "electric or acoustic guitar",
    "horns": "saxophone, trumpet or flute",
    "strings": "string section, violins and cellos",
    "synths": "synthesizer",
}
# Raw CLAP likeness isn't comparable across descriptions ("hi-hat loop" scores lower on
# everything than "breakbeat drum loop"), so each kind's scores are turned into z-scores
# among the loops of the same stem: how far above that stem's usual match a loop is.
# shortcut: thresholds picked from the top matches on the Dec 2026 6-stem library; retune if
# a new library's OTHER or BREAKS folder gets too big or folders get wrong sounds.
MIN_Z = 0.5         # a kind must match this many standard deviations above the stem's mean
MARGIN = 0.3        # and beat the next kind by this much
MIN_LIFT = 0.05     # and lie this far above the mean in raw likeness: z-scores rank loops even
                    # when none fits, so a kind no loop clearly matches sends them all to OTHER

FOLDER_MAX = 50     # files a folder, as the digitakt_2_50 profiles; a bigger one splits A to Z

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
    rel: str          # path under the output folder: STEMS/<folder>[/<A to Z part>]/<name>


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
    groups: dict[str, list[Loop]] = defaultdict(list)
    for lp in loops_:
        stem = stem_of(lp.src)
        if stem in STEM_KIND:
            out[lp.src] = STEM_KIND[stem]
        else:
            groups["drums" if stem == "drums" else "other"].append(lp)
    for group, members in groups.items():
        prompts = DRUM_PROMPTS if group == "drums" else OTHER_PROMPTS
        raw = [sims.get(str((library / lp.src).resolve()), {}) for lp in members]
        sorted_ += len(members)
        unscored += sum(not r for r in raw)
        z = _z_scores(raw, prompts)
        for lp, zz in zip(members, z):
            out[lp.src] = best(zz, prompts, "breaks" if group == "drums" else "other")
    if sorted_ and unscored == sorted_:
        raise RuntimeError(f"CLAP gave no score to any of {sorted_} loops: do the paths from "
                           f"`fourier search` lie under {library}?")
    return out, unscored


def _z_scores(raw: list[dict[str, float]], prompts: dict[str, str]) -> list[dict[str, float]]:
    """Each kind's likeness as a z-score among these loops. A loop gets none for a kind it has
    no score for, or matches less than MIN_LIFT above the mean."""
    out: list[dict[str, float]] = [{} for _ in raw]
    for k in prompts:
        vals = [r[k] for r in raw if k in r]
        if len(vals) < 2:
            continue
        mean, sd = statistics.fmean(vals), statistics.pstdev(vals)
        for r, o in zip(raw, out):
            if k in r and sd and r[k] - mean >= MIN_LIFT:
                o[k] = (r[k] - mean) / sd
    return out


def best(z: dict[str, float], prompts: dict[str, str], fallback: str) -> str:
    """The kind that matches clearly best (z-scores), else `fallback`."""
    ranked = sorted(((z.get(k, 0.0), k) for k in prompts), reverse=True)
    if not ranked or ranked[0][0] < MIN_Z:
        return fallback
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < MARGIN:
        return fallback
    return ranked[0][1]


# A big folder splits by brightness at fixed cut-offs (zero crossings a second), so a loop
# keeps its part as loops come and go, and "dark" means the same thing every run. Words go
# darkest first, one more than the cut-offs. A kind not listed here splits A to Z.
# shortcut: cut-offs are the even split points of each folder of the Dec 2026 6-stem library
# (rounded); refit if a new library piles most loops into one part.
BRIGHTNESS_WORDS = {2: ["dark", "bright"], 3: ["dark", "warm", "bright"],
                    4: ["deep", "dark", "warm", "bright"], 5: ["deep", "dark", "warm", "bright", "airy"]}
BRIGHTNESS_CUTS = {
    "breaks": [3530, 4850, 6020, 8080], "percussion": [3340, 5750], "tops": [10230],
    "bass": [170, 320], "keys": [780, 1200, 1890, 3990], "guitar": [770, 1460, 2500],
    "horns": [1500], "strings": [1700], "synths": [1800], "fx": [980, 3010],
    "other": [1250], "vocals": [1120, 1860, 2700, 4000],
}


def brightness(path: Path, seconds: float = 2.0) -> float:
    """Zero crossings a second in the middle `seconds` of a WAV's first channel: a cheap
    measure of how bright it sounds (hats, air and fizz cross zero far more often than a
    sub or a muted pad)."""
    with wave.open(str(path), "rb") as w:
        rate, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        take = min(n, int(rate * seconds))
        w.setpos((n - take) // 2)
        a = slicing._samples(w.readframes(take), w.getsampwidth())[::ch]
    crossings = sum((x < 0) != (y < 0) for x, y in zip(a, a[1:]))
    return crossings * rate / max(1, len(a))


def split(names: list[str], bright: dict[str, float] | None = None, kind: str = "") -> dict[str, str]:
    """name -> subfolder ("" when the names fit one folder). Over FOLDER_MAX, the names split
    by brightness at the kind's BRIGHTNESS_CUTS into parts named by how they sound, darkest
    first ("dark", "warm", "bright"). A part still over FOLDER_MAX, a kind with no cut-offs
    or names with no brightness split A to Z (split_az)."""
    if len(names) <= FOLDER_MAX:
        return {n: "" for n in names}
    cuts = BRIGHTNESS_CUTS.get(kind)
    if not cuts or not bright or any(n not in bright for n in names):
        return split_az(names)
    words = BRIGHTNESS_WORDS[len(cuts) + 1]
    parts: dict[str, list[str]] = defaultdict(list)
    for n in names:
        parts[words[sum(bright[n] >= c for c in cuts)]].append(n)
    out = {}
    for word, part in parts.items():
        out.update({n: "/".join(x for x in (word, sub) if x) for n, sub in split_az(part).items()})
    return out


def split_az(names: list[str]) -> dict[str, str]:
    """name -> subfolder ("" when the names fit one folder). Over FOLDER_MAX, the names split
    in file-name order (track names come first, so a track's loops stay together) into
    near-equal parts named by their first and last names: "01_Ama-Ben"."""
    if len(names) <= FOLDER_MAX:
        return {n: "" for n in names}
    order = sorted(names, key=str.lower)
    parts = -(-len(order) // FOLDER_MAX)
    size = -(-len(order) // parts)
    out = {}
    for i in range(parts):
        chunk = order[i * size:(i + 1) * size]
        label = f"{i + 1:02d}_{chunk[0][:3]}-{chunk[-1][:3]}"
        out.update({n: label for n in chunk})
    return out


def place(loops_: list[Loop], kind_of: dict[str, str], extra: dict[str, list[str]] | None = None,
          bright: dict[str, float] | None = None) -> list[Placed]:
    """Each loop's path under STEMS/: its kind's folder, split when it's too big (split). No
    folder says a BPM; Fourier's folder names aren't used, since they partly come from titles.
    `extra`: kind -> names of other files going in its folder (the vocal loops), split with it.
    `bright`: file name -> brightness."""
    by_kind: dict[str, list[Loop]] = defaultdict(list)
    for lp in loops_:
        by_kind[kind_of[lp.src]].append(lp)
    out = []
    for kind, mine in sorted(by_kind.items()):
        sub = split([Path(lp.render).name for lp in mine] + (extra or {}).get(kind, []), bright, kind)
        for lp in sorted(mine, key=lambda x: x.render):
            name = Path(lp.render).name
            out.append(Placed(lp, kind, "/".join(x for x in (TOP, FOLDERS[kind], sub[name], name) if x)))
    return out


def check_paths(placed: list[Placed], vocals: list[Path], bright: dict[str, float] | None = None) -> None:
    """Refuse before copying anything when two files would share a path as the device stores
    it (letter case aside, non-ASCII folded: sync.plan.norm)."""
    from sample_shepherd.sync.plan import norm
    rels = [p.rel for p in placed] + vocal_rels(vocals, [Path(p.rel).name for p in placed if p.kind == "vocals"], bright)
    taken = Counter(norm(Path(r).with_suffix("").as_posix()) for r in rels)
    if dup := [r for r in rels if taken[norm(Path(r).with_suffix("").as_posix())] > 1]:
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


def vocal_name(path: Path, mark: str = "") -> str:
    """The device name of a vocal loop, shaped like the render's loop names: the start of
    the track's name, "~", then the stem, BPM, key and bars ("Marcus_Fjell~vocals_90.4_Dm_4bar_01").
    `mark` goes before the "~", to tell apart two tracks whose names start the same."""
    stem = re.sub(r"\s+", "_", path.stem)
    head, sep, tags = stem.rpartition("_vocals_")
    if not sep:
        return _middle_cut(stem, NAME_MAX - len(mark)) + mark + ".wav"
    tags = "vocals_" + tags
    return head[:max(1, NAME_MAX - len(tags) - 1 - len(mark))].rstrip("_-") + mark + "~" + tags + ".wav"


def vocal_names(files: list[Path]) -> list[str]:
    """Device names for files, in order; names that would clash (letter case aside) get a
    short mark from their track's folder."""
    names = [vocal_name(f) for f in files]
    seen = Counter(n.lower() for n in names)
    # the mark hashes genre/track, not the whole path, so the library can move without renames
    names = [vocal_name(f, f"_{zlib.crc32('/'.join(f.parts[-5:-3]).encode()) & 0xfff:03x}")
             if seen[n.lower()] > 1 else n for f, n in zip(files, names)]
    return names


def vocal_rels(files: list[Path], others: list[str] = (), bright: dict[str, float] | None = None) -> list[str]:
    """STEMS/VOCALS paths for files, in order. `others`: names of the other files in VOCALS
    (Fourier's few vocal loops), split with these."""
    names = vocal_names(files)
    sub = split(names + list(others), bright, "vocals")
    return ["/".join(x for x in (TOP, FOLDERS["vocals"], sub[n], n) if x) for n in names]


def ffmpeg_convert(src: Path, dst: Path) -> None:
    """src as 48 kHz 16-bit stereo WAV, the render's format."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-ac", "2",
                        "-ar", "48000", "-c:a", "pcm_s16le", str(dst)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg failed on {src.name}: {r.stderr.strip()[-300:]}")


def write_vocals(files: list[Path], stems_dir: Path, out: Path,
                 convert: Callable[[Path, Path], None] = ffmpeg_convert, others: list[str] = (),
                 bright: dict[str, float] | None = None) -> list[tuple[str, str]]:
    """Convert each vocal loop into STEMS/VOCALS of `out` (`others` as in vocal_rels).
    Returns (path, source) pairs."""
    done = []
    for f, rel in zip(files, vocal_rels(files, others, bright)):
        dst = out / rel
        if dst.exists():
            raise ValueError(f"{rel} is already there")
        dst.parent.mkdir(parents=True, exist_ok=True)
        convert(f, dst)
        done.append((rel, f.relative_to(stems_dir).as_posix()))
    return done
