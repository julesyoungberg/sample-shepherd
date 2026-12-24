"""Reference kits: a kit of library one-shots that sound like the hits in one or more songs.

The songs are only read. Each is split into stems (ingest's Demucs step), the loudest hits of
each stem are cut short, and Fourier finds the library samples whose CLAP embedding (a vector
that describes how a sound sounds) is nearest each hit (`fourier search --json --like-file`,
patch 0015). A library sample's score is the sum of its similarity to every hit it was near,
and the best scorers of each category fill the same 16 slots as the genre kits (kits.ROLES).

Stems and hits live in a temporary folder the caller deletes, so no song audio is ever kept.
Reads the render and the master's manifest; writes only the output folder.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import wave
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from sample_shepherd.export.kits import NAME_MAX, ROLES
from sample_shepherd.ingest.slicing import _samples
from sample_shepherd.organize import manifest
from sample_shepherd.organize.library import category_of
from sample_shepherd.util import AUDIO, write_csv

TOP = "REFS"          # the device folder, beside GENRES
HIT_S = 0.5           # each hit is cut this long: enough for CLAP to hear a drum's body and tail
FRAME_S = 0.01
GAP_S = 0.08          # two hits closer than this are one
#: the categories a hit in each stem may match: a kick bleeding into the bass stem stays out
STEM_CATEGORIES = {
    "drums": {"KICKS", "SNARES", "CLAPS", "HATS", "PERC", "TOMS"},
    "bass": {"SUB"},
    "vocals": {"VOX"},
    "other": {"STABS", "FX"},
}


def hits(stem: Path, out_dir: Path, name: str, most: int = 24, floor_db: float = -30.0) -> list[Path]:
    """Cut the `most` loudest hits of a PCM WAV stem into out_dir as `name`-NN.wav, HIT_S long
    each. A hit is a 10 ms frame whose peak jumps to at least twice the frame before, within
    floor_db of the stem's peak, and GAP_S after the last hit. Standard library only."""
    with wave.open(str(stem), "rb") as w:
        params, width, ch, rate = w.getparams(), w.getsampwidth(), w.getnchannels(), w.getframerate()
        frames = w.readframes(w.getnframes())
    a = _samples(frames, width)
    step = max(1, round(rate * FRAME_S)) * ch
    peaks = [max(abs(max(a[i:i + step])), abs(min(a[i:i + step]))) for i in range(0, len(a), step)]
    if not peaks or max(peaks) == 0:
        return []
    floor = max(peaks) * 10 ** (floor_db / 20)
    gap = round(GAP_S / FRAME_S)
    onsets, last = [], -gap
    for i in range(1, len(peaks)):
        if peaks[i] >= floor and peaks[i] >= 2 * peaks[i - 1] and i - last >= gap:
            onsets.append(i)
            last = i
    onsets = sorted(sorted(onsets, key=lambda i: -peaks[i])[:most])
    out_dir.mkdir(parents=True, exist_ok=True)
    bytes_per_frame = width * ch
    length = round(HIT_S * rate) * bytes_per_frame
    out = []
    for n, i in enumerate(onsets):
        start = max(0, (i - 1) * (step // ch)) * bytes_per_frame     # a frame early: keep the attack
        p = out_dir / f"{name}-{n:02d}.wav"
        with wave.open(str(p), "wb") as w:
            w.setparams(params)
            w.writeframes(frames[start:start + length])
        out.append(p)
    return out


def search(command: list[str], files: list[Path], top: int, env=None, run=subprocess.run) -> dict[str, list[tuple[str, float]]]:
    """Each file's nearest library samples, (absolute source path, cosine score), from one
    `fourier search --json` run (one CLAP model load for all of them)."""
    args = [*command, "search", "--json", "--top", str(top), "--max-dur", "3"]
    for f in files:
        args += ["--like-file", str(f)]
    r = run(args, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"fourier search failed (exit {r.returncode}): {(r.stderr or r.stdout).strip()[-500:]}")
    try:
        got = json.loads(r.stdout)
        return {g["file"]: [(m["path"], float(m["score"])) for m in g["matches"]] for g in got}
    except (ValueError, KeyError, TypeError) as e:
        raise RuntimeError(f"fourier search --json printed something else ({e}); "
                           f"is patch 0015 applied? `sample-shepherd organize install-fourier`") from None


def render_by_source(master: Path, render: Path) -> dict[str, str]:
    """Absolute source path -> the render file Fourier made from it. The master's manifest maps
    a source to CATEGORY/out; a render keeps the file name in the same category."""
    src_out, roots = manifest.load(master)
    in_render: dict[tuple[str, str], list[str]] = defaultdict(list)
    for p in render.rglob("*"):
        if p.suffix.lower() in AUDIO and not p.name.startswith(".") and p.is_file():
            rel = p.relative_to(render).as_posix()
            in_render[(category_of(rel), p.stem)].append(rel)
    out = {}
    for src, cat_out in src_out.items():
        cat, _, rest = cat_out.partition("/")
        found = in_render.get((cat, Path(rest).stem), [])
        if len(found) == 1:     # a name two files share can't be told apart: left out
            for root in roots or [""]:
                out[str(Path(root) / src)] = found[0]
    return out


@dataclass
class Pick:
    slot: int
    role: str
    choice: int           # 0 for the first choice of a slot
    rel: str | None       # path in the render; None: nothing in the songs matched this role
    score: float = 0.0    # summed similarity to the hits it was near
    hits: int = 0         # how many hits it was near


def pick(matches: dict[str, list[tuple[str, float]]], stem_of: dict[str, str],
         to_render: dict[str, str], choices: int = 3) -> list[Pick]:
    """16 slots of `choices` picks: per slot, the render files of its category with the highest
    summed score over the hits whose stem allows that category."""
    score: dict[str, float] = defaultdict(float)
    count: dict[str, int] = defaultdict(int)
    for hit, found in matches.items():
        allowed = STEM_CATEGORIES.get(stem_of.get(hit, ""), set())
        for src, s in found:
            rel = to_render.get(src)
            if rel and category_of(rel) in allowed:
                score[rel] += s
                count[rel] += 1
    ranked = sorted(score, key=lambda r: (-score[r], r))
    picks, slot, used = [], 0, set()
    for role, cat, words, n in ROLES:
        cands = [r for r in ranked if r not in used and category_of(r) == cat and words in r.lower()]
        for _ in range(n):
            slot += 1
            for c in range(choices):
                r = cands.pop(0) if cands else None
                if r:
                    used.add(r)
                picks.append(Pick(slot, role, c, r, round(score[r], 4) if r else 0.0, count[r] if r else 0))
    return picks


def file_name(kit: str, p: Pick, choices: int) -> str:
    """REFS/<kit>/<slot> <role> <letter> <sample name>, cut to the device's 32 characters."""
    letter = f" {'abcdefghijklmnopqrstuvwxyz'[p.choice]}" if choices > 1 else ""
    stem = f"{p.slot:02d} {p.role}{letter} {Path(p.rel).stem}"[:NAME_MAX]
    return f"{TOP}/{kit}/{stem}{Path(p.rel).suffix}"


def write(kit: str, picks: list[Pick], choices: int, songs: list[Path], render: Path, out: Path) -> int:
    """Copy the picks into out/REFS/<kit>/ and list them in out/<kit>.csv. Returns bytes copied.
    out/REFS/<kit> must not exist yet, so a rerun never mixes old and new picks."""
    dest = out / TOP / kit
    if dest.exists():
        raise ValueError(f"{dest} exists; give another --name or --out (kits are never written over)")
    done = 0
    for p in picks:
        if p.rel:
            to = out / file_name(kit, p, choices)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(render / p.rel, to)
            done += to.stat().st_size
    write_csv(out / f"{kit}.csv", ["slot", "role", "choice", "file", "render_path", "score", "hits", "songs"],
              [(p.slot, p.role, p.choice + 1, file_name(kit, p, choices) if p.rel else "", p.rel or "",
                p.score, p.hits, "; ".join(s.name for s in songs)) for p in picks])
    return done
