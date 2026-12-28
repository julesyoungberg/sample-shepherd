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
import math
import shutil
import subprocess
import sys
import wave
from array import array
from collections import defaultdict
from pathlib import Path
from typing import Callable

from sample_shepherd.export import kits
from sample_shepherd.ingest import split as splitting
from sample_shepherd.ingest.slicing import _full_scale, _samples, peak_db
from sample_shepherd.organize import fourier
from sample_shepherd.sync.projects import sha256

TOP = "ARTISTS"            # the device folder, next to GENRES
HIT_S = 0.6                # longest drum hit cut from a stem; the next onset cuts it sooner
#: Bass, vocal and other hits are cut to TONAL_HIT_S whatever comes next: cut at the next
#: onset (a syllable, a note) they were ~0.35 s and matched clipped one-shots (picks about half
#: the library's length, vocals a tenth).
TONAL_STEMS = ("bass", "other", "vocals")
TONAL_HIT_S = 1.0
MIN_HIT_S = 0.05           # shorter than this is a flam or noise, not a hit
STEMS = ("drums", "bass", "other", "vocals")
#: the categories a stem's hits may fill: a kick bleeding into the bass stem, or a breath in the
#: vocals, never lands in a drum slot. Kick hits are drum hits cut as "kick-<frame>-<ms>ms.wav"
#: (cut_hits), and only they vote for kicks.
STEM_CATEGORIES = {
    "kick": {"KICKS"},
    "drums": {"SNARES", "CLAPS", "HATS", "PERC", "TOMS"},
    "bass": {"SUB"},
    "vocals": {"VOX"},
    "other": {"STABS", "FX"},
}
PER_HIT = 10    # a hit votes for its closest sounds only, so a sound that's
                # vaguely like everything can't add up a score from far matches
MAIN_TOP = 300           # library matches per hit the main score reads; most are outside the master
#: matches per hit the fill step reads: few long toms or open hats are in a hit's first
#: MAIN_TOP, so with only those, 14 of 31 kits had empty tom slots
SEARCH_TOP = 1000

# Kicks. A drum hit cut at the next onset is ~0.2 s, and matched short, gated, clicky library
# kicks; nothing judged a kick's quality, so the same few won every kit. So a kick hit is cut
# longer, and only clean kicks can fill a kick slot.
LOW_HZ = 150             # a kick's energy is mostly below this
KICK_HIT_SHARE = 0.6     # a drum hit with this share of its energy below LOW_HZ is a kick
KICK_HIT_S = 0.5         # a kick hit's length, past the next onset ...
KICK_TAIL_HZ = 200       # ... keeping only the part below this after it, so the drums that follow drop out
GOOD_KICK = {"share": 0.5, "min_s": 0.25, "decay_db": 30.0, "reattack_db": 3.0}
#: roles whose sounds ring out: a gated one shorter than LONG_MIN_S can't fill them
LONG_ROLES = {("HATS", "open"), ("TOMS", ""), ("SUB", ""), ("STABS", ""), ("VOX", ""), ("FX", "")}
LONG_MIN_S = 0.3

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
    one (at most HIT_S). A drums hit that's mostly low end is a kick: it's cut to KICK_HIT_S
    (see tail_cut). Bass, vocal and other hits are TONAL_HIT_S long. Both are named
    <stem or kick>-<frame>-<ms>ms.wav. Written once: a rerun with the same files reuses
    them."""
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
    tonal = stem.stem in TONAL_STEMS
    if tonal:       # a tonal hit is TONAL_HIT_S long: skip onsets inside a louder kept one's window
        kept, gap = [], TONAL_HIT_S * rate
        for sp in spans:
            if all(abs(sp[1] - k[1]) >= gap for k in kept):
                kept.append(sp)
        spans = kept
    out = []
    for peak, a, b in sorted(spans[:keep], key=lambda s: s[1]):
        if peak == float("-inf"):
            continue
        cut = frames[a * step:b * step]
        kick = stem.stem == "drums" and low_share(_mono(cut, width, chans), rate) >= KICK_HIT_SHARE
        # a longer cut is a new file name, so a rerun never reuses hits cut the old way
        dst = out_dir / (f"{stem.stem}-{a}-{round(TONAL_HIT_S * 1000)}ms.wav" if tonal else
                         f"kick-{a}-{round(KICK_HIT_S * 1000)}ms.wav" if kick else f"{stem.stem}-{a}.wav")
        if not dst.exists():
            if kick or tonal:
                end = min(a + int((TONAL_HIT_S if tonal else KICK_HIT_S) * rate), total)
                # a tonal hit keeps everything after the next onset (cut = its whole length)
                cut = tail_cut(frames[a * step:end * step], end - a if tonal else b - a, rate, width, chans)
            out_dir.mkdir(parents=True, exist_ok=True)
            with wave.open(str(dst), "wb") as w:
                w.setnchannels(chans), w.setsampwidth(width), w.setframerate(rate)
                w.writeframes(cut)
        out.append(dst)
    return out


def _channels(frames: bytes, width: int, chans: int) -> list[list[float]]:
    a, full = _samples(frames, width), _full_scale(width)
    return [[v / full for v in a[c::chans]] for c in range(chans)]


def _mono(frames: bytes, width: int, chans: int) -> list[float]:
    chs = _channels(frames, width, chans)
    return [sum(v) / chans for v in zip(*chs)]


def _pcm(chs: list[list[float]], width: int) -> bytes:
    full = _full_scale(width)
    ints = [max(-full, min(full - 1, round(v * full))) for frame in zip(*chs) for v in frame]
    if width == 3:      # _samples scaled 24-bit audio to 32 bits
        return b"".join((i >> 8).to_bytes(3, "little", signed=True) for i in ints)
    out = array({2: "h", 4: "i"}[width], ints)
    if sys.byteorder == "big":
        out.byteswap()
    return out.tobytes()


def _lowpass(x: list[float], rate: int, hz: float) -> list[float]:
    """4th-order Butterworth low-pass (two biquads, RBJ cookbook), one direction. Plain Python:
    hits and kicks are a fraction of a second, so it's quick enough without numpy."""
    for q in (0.5412, 1.3066):
        w0 = 2 * math.pi * hz / rate
        c, alpha = math.cos(w0), math.sin(w0) / (2 * q)
        a0 = 1 + alpha
        b0, b1, a1, a2 = (1 - c) / 2 / a0, (1 - c) / a0, -2 * c / a0, (1 - alpha) / a0
        y, x1, x2, y1, y2 = [], 0.0, 0.0, 0.0, 0.0
        for v in x:
            out = b0 * v + b1 * x1 + b0 * x2 - a1 * y1 - a2 * y2
            x2, x1, y2, y1 = x1, v, y1, out
            y.append(out)
        x = y
    return x


def low_share(x: list[float], rate: int) -> float:
    """The share of a sound's energy below LOW_HZ."""
    total = sum(v * v for v in x)
    return sum(v * v for v in _lowpass(x, rate, LOW_HZ)) / total if total else 0.0


def tail_cut(frames: bytes, cut: int, rate: int, width: int, chans: int) -> bytes:
    """A hit with its tail: full band up to `cut` (the next onset), then only below
    KICK_TAIL_HZ (10 ms crossfade, filtered both ways so the tail doesn't shift), and a 20 ms
    fade-out at the end."""
    chs = _channels(frames, width, chans)
    n = len(chs[0])
    fade, end = int(0.01 * rate), int(0.02 * rate)
    keep = [1.0 if i < cut else max(0.0, 1 - (i - cut) / fade) for i in range(n)]
    out = []
    for x in chs:
        low = _lowpass(_lowpass(x, rate, KICK_TAIL_HZ)[::-1], rate, KICK_TAIL_HZ)[::-1] if cut < n else x
        y = [v * k + lo * (1 - k) for v, lo, k in zip(x, low, keep)]
        for i in range(max(0, n - end), n):
            y[i] *= (n - i) / end
        out.append(y)
    return _pcm(out, width)


def _env_db(x: list[float], rate: int, ms: int = 20) -> list[float]:
    h = max(1, rate * ms // 1000)
    frames = [x[i:i + h] for i in range(0, len(x) - h + 1, h)] or [x]
    return [20 * math.log10(math.sqrt(sum(v * v for v in f) / max(1, len(f))) + 1e-9) for f in frames]


def good_kick(path: Path) -> bool:
    """A kick with a full low end (GOOD_KICK share below LOW_HZ), at least min_s long, that
    decays by decay_db from its loudest 20 ms to its last 60 ms without rising again by
    reattack_db (a double hit or a loop). 20 ms frames: shorter ones see a low kick's single
    cycles as re-attacks."""
    try:
        with wave.open(str(path), "rb") as w:
            rate, x = w.getframerate(), _mono(w.readframes(w.getnframes()), w.getsampwidth(), w.getnchannels())
    except (OSError, EOFError, ValueError, wave.Error):
        return False
    if len(x) < GOOD_KICK["min_s"] * rate or low_share(x, rate) <= GOOD_KICK["share"]:
        return False
    e = _env_db(x, rate)
    p = e.index(max(e))
    tail = e[p:]
    floor, reattack = tail[0], 0.0
    for v in tail:
        floor = min(floor, v)
        reattack = max(reattack, v - floor)
    return e[p] - sum(e[-3:]) / len(e[-3:]) >= GOOD_KICK["decay_db"] and reattack < GOOD_KICK["reattack_db"]


def _seconds(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / w.getframerate()
    except (OSError, EOFError, wave.Error):
        return 0.0


def usable(render: Path) -> Callable[[kits.Sample], bool]:
    """Which render sounds may fill a slot: a kick only if good_kick, a sound of a LONG_ROLES
    role only if at least LONG_MIN_S long, anything else. Each sound is checked once, when a
    hit first matches it."""
    seen: dict[str, bool] = {}

    def ok(s: kits.Sample) -> bool:
        if s.rel not in seen:
            if s.category == "KICKS":
                seen[s.rel] = good_kick(render / s.rel)
            else:
                seen[s.rel] = role_of(s) not in LONG_ROLES or _seconds(render / s.rel) >= LONG_MIN_S
        return seen[s.rel]
    return ok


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
    """The stem a hit was cut from: cut_hits names it <stem>-<frame>[-<ms>ms].wav."""
    return hit.name.split("-", 1)[0]


def role_of(s: kits.Sample) -> tuple[str, str]:
    """The kit role a sample can fill, as (category, the words its path must hold): an open
    hat and a closed hat are different roles in one category (kits.ROLES)."""
    words = next((w for _r, c, w, _n in kits.ROLES if c == s.category and w and w in s.rel.lower()), "")
    return s.category, words


def _matches(results, stems, by_source, samples, ok=None, hub=None):
    """Per hit, each render one-shot it matched (in a category its stem can fill, and `ok`) and
    its best likeness, less its `hub` penalty if any. Library sounds the render left out (or
    the master never took) don't count."""
    by_key = {(s.category, Path(s.rel).stem): s for s in samples}
    for hit, stem in zip(results, stems):
        allowed = STEM_CATEGORIES.get(stem, set())
        found: dict[str, float] = {}
        for path, sim in hit:
            s = by_key.get(by_source.get(path, ("", "")))
            if s and s.category in allowed and sim > found.get(s.rel, -1.0) and (ok is None or ok(s)):
                found[s.rel] = sim
        yield {rel: sim - hub.get(rel, 0.0) for rel, sim in found.items()} if hub else found


def _vote(total, found_votes):
    for sim, rel in sorted(found_votes, key=lambda x: (-x[0], x[1]))[:PER_HIT]:
        total[rel] += sim


def _main(results):
    return [sorted(hit, key=lambda m: -m[1])[:MAIN_TOP] for hit in results]


def hub_penalty(results: list[list[tuple[str, float]]], stems: list[str], by_source: dict[str, tuple[str, str]],
                samples: list[kits.Sample], categories: tuple[str, ...] = ("KICKS",)) -> dict[str, float]:
    """Each sound's mean likeness to every hit in the run that can fill its category (0 where a
    hit didn't match it), for sounds of `categories`. A kick that's like every kick wins every
    kit when kits are built from likeness alone, so `scores` and `fill_scores` take this off
    each hit's likeness for it when several kits are built together, so each artist gets
    sounds of its own."""
    category = {s.rel: s.category for s in samples}
    total: dict[str, float] = defaultdict(float)
    for c in categories:
        idx = [i for i, stem in enumerate(stems) if c in STEM_CATEGORIES.get(stem, ())]
        for found in _matches(_main([results[i] for i in idx]), [stems[i] for i in idx], by_source, samples):
            for rel, sim in found.items():
                if category[rel] == c:
                    total[rel] += sim / len(idx)
    return dict(total)


def scores(results: list[list[tuple[str, float]]], stems: list[str], by_source: dict[str, tuple[str, str]],
           samples: list[kits.Sample], ok: Callable[[kits.Sample], bool] | None = None,
           hub: dict[str, float] | None = None) -> dict[str, float]:
    """Each render one-shot's likeness summed over the hits it's among the PER_HIT closest
    sounds of, by render path: a sound like many hits in the songs beats one like a single hit.
    A hit only counts for the categories its stem can fill (STEM_CATEGORIES), and only sounds
    that pass `ok` (usable) get votes. Only a hit's MAIN_TOP closest library matches count.
    `hub` (hub_penalty) is taken off each likeness before a hit picks its closest."""
    total: dict[str, float] = defaultdict(float)
    for found in _matches(_main(results), stems, by_source, samples, ok, hub):
        _vote(total, [(sim, rel) for rel, sim in found.items()])
    return {rel: round(v, 4) for rel, v in total.items()}


def fill_scores(results: list[list[tuple[str, float]]], stems: list[str], by_source: dict[str, tuple[str, str]],
                samples: list[kits.Sample], ok: Callable[[kits.Sample], bool] | None = None,
                hub: dict[str, float] | None = None) -> dict[str, float]:
    """Like `scores`, but a hit votes for its PER_HIT closest sounds of each role, so roles
    that are rarely a hit's very closest match (open hats, toms) get candidates; it reads all
    of a hit's matches (up to SEARCH_TOP), not only MAIN_TOP. Only used to
    fill slots `scores` leaves empty: here a hat hit votes for toms too, so it would muddy
    the main ranking."""
    by_rel = {s.rel: s for s in samples}
    total: dict[str, float] = defaultdict(float)
    for found in _matches(results, stems, by_source, samples, ok, hub):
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
                       key=lambda s: (s.rel not in score, -score.get(s.rel, 0.0), -fill.get(s.rel, 0.0), s.rel))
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


#: hit paths passed to one `fourier search`: the command line has a size limit (1 MiB on
#: macOS, environment included), and a --kits run of 31 artists has ~8,000 hits
ARG_BYTES = 256 * 1024


def fourier_search(cfg, run=subprocess.run) -> Search:
    """Search Fourier's CLAP index for each hit, in as few runs as the command line allows (the
    model loads once a run)."""
    def batches(hits: list[Path]):
        batch, size = [], 0
        for h in hits:
            n = len(str(h).encode()) + len("--like-file") + 2
            if batch and size + n > ARG_BYTES:
                yield batch
                batch, size = [], 0
            batch.append(h)
            size += n
        if batch:
            yield batch

    def search(hits: list[Path], top: int) -> list[list[tuple[str, float]]]:
        found = {}
        for batch in batches(hits):
            args = [a for h in batch for a in ("--like-file", str(h))]
            r = run(fourier.command(cfg, "search", "--json", "--top", str(top), *args),
                    env=fourier.env_for(cfg), capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if r.returncode:
                hint = (" (this Fourier has no `search --json`: install the patched build, "
                        "see docs/fourier-patches.md)") if "--json" in r.stderr else ""
                raise RuntimeError(f"fourier search failed{hint}: {r.stderr.strip()[-500:]}")
            for line in r.stdout.splitlines():
                if line.startswith("{"):
                    q = json.loads(line)
                    found[q["query"]] = [(x["path"], float(x["sim"])) for x in q["results"]]
        missing = [str(h) for h in hits if str(h) not in found]
        if missing:
            raise RuntimeError(f"fourier search gave no results line for {len(missing)} hits, e.g. {missing[0]}")
        return [found[str(h)] for h in hits]
    return search
