"""Kits from reference songs: one kit folder of 16 slots, filled with the library sounds that
sound most like the hits in a few songs.

The songs are only references. They're read, split into stems with ingest's Demucs code, and
their single hits cut into a cache of their own (`<work_dir>/reference/<sha256>/`); none of
it goes into a library, a master, a render or the device. Each hit is matched against the
library with Fourier's CLAP index (`fourier search --json --like-file ...`, our patch 0015),
and each library sound found is traced back to its file in the render through the master's
manifest. Each hit votes for its closest sounds among the categories its stem can fill, and
slots take the sounds of their role with the most votes, weighted by likeness.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import wave
from collections import defaultdict
from pathlib import Path
from typing import Callable

from sample_shepherd.export import kits
from sample_shepherd.ingest import split as splitting
from sample_shepherd.ingest.slicing import peak_db
from sample_shepherd.organize import fourier
from sample_shepherd.sync.projects import sha256

TOP = "ARTISTS"            # the device folder, next to GENRES
HIT_S = 0.6                # longest hit cut from a stem; the next onset cuts it sooner
MIN_HIT_S = 0.05           # shorter than this is a flam or noise, not a hit
STEMS = ("drums", "bass", "other", "vocals")
#: the categories a stem's hits may fill: a kick bleeding into the bass stem, or a breath in the
#: vocals, never lands in a drum slot
STEM_CATEGORIES = {
    "drums": {"KICKS", "SNARES", "CLAPS", "HATS", "PERC", "TOMS"},
    "bass": {"SUB"},
    "vocals": {"VOX"},
    "other": {"STABS", "FX"},
}
PER_HIT = 10    # a hit votes for its closest sounds only, so a sound that's
                # vaguely like everything can't add up a score from far matches
SEARCH_TOP = 300         # library matches read per hit; most are outside the master

Onsets = Callable[[Path], list[float]]          # a WAV's onset times in seconds
Search = Callable[[list[Path], int], list[list[tuple[str, float]]]]   # (hits, top) -> per hit: (path, sim)


def stems_for(song: Path, cache: Path, *, model: str, runner: str, split=splitting.split) -> dict[str, Path]:
    """The song's stems, split once and kept in `cache/<sha256>/stems`; a rerun reuses them
    when all of them are there (a split stopped midway leaves only some)."""
    out = cache / sha256(song) / "stems"
    found = {s: out / f"{s}.wav" for s in STEMS if (out / f"{s}.wav").exists()}
    if len(found) == len(STEMS):
        return found
    if out.exists():
        shutil.rmtree(out)
    return {s: p for s, p in split(song, out, model=model, runner=runner).items() if s in STEMS}


def cut_hits(stem: Path, out_dir: Path, onsets: list[float], keep: int) -> list[Path]:
    """The `keep` loudest hits of a stem as WAVs in out_dir, each from its onset to the next
    one (at most HIT_S). Written once: a rerun with the same files reuses them."""
    with wave.open(str(stem), "rb") as w:
        rate, width, chans = w.getframerate(), w.getsampwidth(), w.getnchannels()
        frames = w.readframes(w.getnframes())
    step = width * chans
    total = len(frames) // step
    spans = []
    times = sorted(t for t in onsets if 0 <= t * rate < total)
    for i, t in enumerate(times):
        end = min(t + HIT_S, times[i + 1] if i + 1 < len(times) else t + HIT_S)
        a, b = int(t * rate), min(int(end * rate), total)
        if (b - a) / rate >= MIN_HIT_S:
            spans.append((peak_db(frames[a * step:b * step], width), a, b))
    spans.sort(key=lambda s: (-s[0], s[1]))
    out = []
    for peak, a, b in sorted(spans[:keep], key=lambda s: s[1]):
        if peak == float("-inf"):
            continue
        dst = out_dir / f"{stem.stem}-{a}.wav"
        if not dst.exists():
            out_dir.mkdir(parents=True, exist_ok=True)
            with wave.open(str(dst), "wb") as w:
                w.setnchannels(chans), w.setsampwidth(width), w.setframerate(rate)
                w.writeframes(frames[a * step:b * step])
        out.append(dst)
    return out


def sources(master: Path) -> dict[str, tuple[str, str]]:
    """Each library file the master took, by its absolute path, to (category, file stem): what
    a render keeps of it (see kits.render_samples)."""
    try:
        m = json.loads((master / "manifest.json").read_text())
        roots = [Path(r).expanduser() for r in m.get("src_roots", [])]
        out = {}
        for cat, c in m.get("categories", {}).items():
            for e in c.get("entries", []):
                root = roots[e.get("src_root", 0)] if roots else Path("/")
                out[str(root / e["src"])] = (cat, Path(e["out"]).stem)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        raise ValueError(f"{master}: no readable Fourier master manifest.json ({e!r})") from None
    return out


def stem_of(hit: Path) -> str:
    """The stem a hit was cut from: cut_hits names it <stem>-<frame>.wav."""
    return hit.name.rsplit("-", 1)[0]


def role_of(s: kits.Sample) -> tuple[str, str]:
    """The kit role a sample can fill, as (category, the words its path must hold): an open
    hat and a closed hat are different roles in one category (kits.ROLES)."""
    words = next((w for _r, c, w, _n in kits.ROLES if c == s.category and w and w in s.rel.lower()), "")
    return s.category, words


def _matches(results, stems, by_source, samples):
    """Per hit, each render one-shot it matched (in a category its stem can fill) and its best
    likeness. Library sounds the render left out (or the master never took) don't count."""
    by_key = {(s.category, Path(s.rel).stem): s for s in samples}
    for hit, stem in zip(results, stems):
        allowed = STEM_CATEGORIES.get(stem, set())
        found: dict[str, float] = {}
        for path, sim in hit:
            s = by_key.get(by_source.get(path, ("", "")))
            if s and s.category in allowed and sim > found.get(s.rel, -1.0):
                found[s.rel] = sim
        yield found


def _vote(total, found_votes):
    for sim, rel in sorted(found_votes, key=lambda x: (-x[0], x[1]))[:PER_HIT]:
        total[rel] += sim


def scores(results: list[list[tuple[str, float]]], stems: list[str], by_source: dict[str, tuple[str, str]],
           samples: list[kits.Sample]) -> dict[str, float]:
    """Each render one-shot's likeness summed over the hits it's among the PER_HIT closest
    sounds of, by render path: a sound like many hits in the songs beats one like a single hit.
    A hit only counts for the categories its stem can fill (STEM_CATEGORIES)."""
    total: dict[str, float] = defaultdict(float)
    for found in _matches(results, stems, by_source, samples):
        _vote(total, [(sim, rel) for rel, sim in found.items()])
    return {rel: round(v, 4) for rel, v in total.items()}


def fill_scores(results: list[list[tuple[str, float]]], stems: list[str], by_source: dict[str, tuple[str, str]],
                samples: list[kits.Sample]) -> dict[str, float]:
    """Like `scores`, but a hit votes for its PER_HIT closest sounds of each role, so roles
    that are rarely a hit's very closest match (open hats, toms) get candidates. Only used to
    fill slots `scores` leaves empty: here a kick hit votes for snares too, so it would muddy
    the main ranking."""
    by_rel = {s.rel: s for s in samples}
    total: dict[str, float] = defaultdict(float)
    for found in _matches(results, stems, by_source, samples):
        by_role: dict[tuple[str, str], list[tuple[float, str]]] = defaultdict(list)
        for rel, sim in found.items():
            by_role[role_of(by_rel[rel])].append((sim, rel))
        for votes in by_role.values():
            _vote(total, votes)
    return {rel: round(v, 4) for rel, v in total.items()}


def traced(results: list[list[tuple[str, float]]], by_source: dict[str, tuple[str, str]],
           samples: list[kits.Sample]) -> tuple[int, int, int]:
    """(library sounds Fourier matched, how many of them the master took, how many are in the
    render): so a kit that comes out empty says where the trail broke."""
    in_render = {(s.category, Path(s.rel).stem) for s in samples}
    found = {path for hit in results for path, _sim in hit}
    keys = [by_source[p] for p in found if p in by_source]
    return len(found), len(keys), sum(k in in_render for k in keys)


def pick(name: str, samples: list[kits.Sample], score: dict[str, float], choices: int,
         fill: dict[str, float] | None = None) -> list[kits.Pick]:
    """16 slots of `choices` each, the closest sounds of each role first (by `score`), then
    any sounds only `fill` voted for, so a role `score` gives too few candidates still fills."""
    if not 1 <= choices <= 26:
        raise ValueError("choices must be 1 to 26")
    fill = fill or {}
    picks, slot = [], 0
    for role, cat, words, n in kits.ROLES:
        cands = sorted((s for s in samples if (s.rel in score or s.rel in fill)
                        and s.category == cat and words in s.rel.lower()),
                       key=lambda s: (-score.get(s.rel, 0.0), -fill.get(s.rel, 0.0), s.rel))
        for _ in range(n):
            slot += 1
            for c in range(choices):
                picks.append(kits.Pick(name, slot, role, c, cands.pop(0) if cands else None, choices, TOP))
    return picks


def essentia_onsets(wav: Path) -> list[float]:
    try:
        import essentia.standard as es
    except ImportError:
        raise RuntimeError(f"finding hits needs Essentia: {splitting.INSTALL}") from None
    mono = es.MonoLoader(filename=str(wav), sampleRate=44100)()
    onsets, _rate = es.OnsetRate()(mono)
    return [float(t) for t in onsets]


def check_fourier(cfg, run=subprocess.run) -> None:
    """Fail now, not after splitting every song, when Fourier is missing or has no `search
    --json` (patch 0015)."""
    if fourier.resolve_command(cfg) is None:
        raise RuntimeError(f"fourier not found ({cfg.fourier_command!r}); see `sample-shepherd organize doctor`")
    r = run(fourier.command(cfg, "search", "--help"), env=fourier.env_for(cfg), capture_output=True,
            text=True, stdin=subprocess.DEVNULL)
    if "--json" not in r.stdout:
        raise RuntimeError("this Fourier has no `search --json` (patch 0015): install the patched "
                           "build, see docs/fourier-patches.md")


def fourier_search(cfg, run=subprocess.run) -> Search:
    """Search Fourier's CLAP index for each hit, all in one run (the model loads once)."""
    def search(hits: list[Path], top: int) -> list[list[tuple[str, float]]]:
        if not hits:
            return []
        args = [a for h in hits for a in ("--like-file", str(h))]
        r = run(fourier.command(cfg, "search", "--json", "--top", str(top), *args),
                env=fourier.env_for(cfg), capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            hint = (" (this Fourier has no `search --json`: install the patched build, "
                    "see docs/fourier-patches.md)") if "--json" in r.stderr else ""
            raise RuntimeError(f"fourier search failed{hint}: {r.stderr.strip()[-500:]}")
        found = {}
        for line in r.stdout.splitlines():
            if line.startswith("{"):
                q = json.loads(line)
                found[q["query"]] = [(x["path"], float(x["sim"])) for x in q["results"]]
        missing = [str(h) for h in hits if str(h) not in found]
        if missing:
            raise RuntimeError(f"fourier search gave no results line for {len(missing)} hits, e.g. {missing[0]}")
        return [found[str(h)] for h in hits]
    return search
