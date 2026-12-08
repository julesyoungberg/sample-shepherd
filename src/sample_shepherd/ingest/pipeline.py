"""Run each source file through identify, analyze, split, slice and file, resumably.

Progress for a source lives in <stems_dir>/.ingest/<sha256>.json and its work files in
<stems_dir>/.ingest/<sha256>/ until filing renames them into place. Fourier skips folders
whose names start with a dot, so half-done work never reaches a build. A stage that crashed
midway reruns from its own start; finished stages are read back from the state file.

The tools that need the `[ingest]` extra (or the network) come in as a Tools value, so tests
pass fakes and `--dry-run` needs none of them.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from sample_shepherd.ingest import slicing, split
from sample_shepherd.ingest.analyze import same_tempo
from sample_shepherd.sync.projects import sha256
from sample_shepherd.util import wav_info

#: what ingest reads; anything else in a folder is ignored
SOURCES = (".wav", ".aif", ".aiff", ".flac", ".mp3")
#: hint files next to a source: <source stem>.txt or .json
HINTS = (".json", ".txt")
STAGES = ("identify", "analyze", "split", "slice", "file")
META_VERSION = 1
UNSORTED = "Unsorted"


@dataclass
class Tools:
    """The real work, passed in. Each returns plain JSON-able values (paths excepted)."""
    #: source -> its tags: any of artist, title, album, year, label, genre, bpm, key
    read_tags: Callable[[Path], dict]
    #: (source, tags, hint or None) -> the meta.json "identity" object, with "flagged": [reasons]
    identify: Callable[[Path, dict, dict | None], dict]
    #: (source, tags) -> {bpm, bpm_source, key, key_source, lufs, grid_start_s, duration_s};
    #: bpm and key may be None (no loops without a tempo)
    analyze: Callable[[Path, dict], dict]
    #: (source, out_dir) -> {stem name: WAV path in out_dir}, PCM 44.1 kHz 24-bit
    split: Callable[[Path, Path], dict[str, Path]]
    #: (source, dest) -> the full mix as PCM WAV 44.1 kHz 24-bit
    to_wav: Callable[[Path, Path], None]
    #: (wav, tags) -> None: writes artist, title, album, year, label, genre, bpm, key
    write_tags: Callable[[Path, dict], None]


def real_tools(cfg) -> Tools:
    """The tools behind a real run. Imports the `[ingest]` extra, so only call it then."""
    from functools import partial
    try:
        from sample_shepherd.ingest import analyze, identify, split, tags
    except ImportError as e:
        raise ImportError(f"ingest needs the [ingest] extra ({e.name} is missing): "
                          f"pip install 'sample-shepherd[ingest]'") from e
    ing = cfg.ingest
    # Our modules import their libraries lazily; check them here so a missing extra fails
    # once, up front, not once per file.
    import importlib
    for lib in ("mutagen", "essentia", "acoustid", "discogs_client", *(["modal"] if ing.runner == "modal" else [])):
        try:
            importlib.import_module(lib)
        except ImportError as e:
            raise ImportError(f"ingest needs the [ingest] extra ({lib} is missing): "
                              f"pip install 'sample-shepherd[ingest]'") from e
    return Tools(
        read_tags=tags.read_tags,
        identify=partial(identify.identify, fpcalc=ing.fpcalc, min_confidence=ing.min_confidence),
        analyze=analyze.analyze,
        split=partial(split.split, model=ing.model, runner=ing.runner),
        to_wav=split.to_wav,
        write_tags=tags.write_tags,
    )


# ----------------------------------------------------------------------------- finding sources

def find_sources(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if p.is_dir():
            out += sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in SOURCES
                          and not any(part.startswith(".") for part in f.relative_to(p).parts))
        elif p.is_file() and p.suffix.lower() in SOURCES:
            out.append(p)
        elif p.exists():
            raise ValueError(f"not an audio file ingest reads ({', '.join(SOURCES)}): {p}")
        else:
            raise FileNotFoundError(f"no such file or folder: {p}")
    return out


def read_hint(source: Path) -> dict | None:
    """The sidecar next to a source: JSON as is, or text whose first URL is the Samplette link
    and whose other lines are notes. A hint only helps identify; it's never trusted alone."""
    for ext in HINTS:
        p = source.with_suffix(ext)
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if ext == ".json":
            try:
                data = json.loads(text)
            except ValueError as e:
                raise ValueError(f"{p}: not valid JSON ({e})") from None
            if not isinstance(data, dict):
                raise ValueError(f"{p}: must be a JSON object")
            return {**data, "file": p.name}
        url = re.search(r"https?://\S+", text)
        notes = re.sub(r"https?://\S+", "", text).strip()
        return {"samplette_url": url.group(0) if url else None, "notes": notes or None, "file": p.name}
    return None


# ----------------------------------------------------------------------------- estimates

#: Demucs seconds per second of audio, by where it runs (a local device, or modal); for --dry-run only.
#: htdemucs_ft on mps was measured on an M5 Pro (24 s for a 146 s track, startup included).
#: shortcut: the rest are guessed from published benchmarks; replace with timings from real runs.
SPLIT_SPEED = {("htdemucs_ft", "cpu"): 1.5, ("htdemucs_6s", "cpu"): 0.5,
               ("htdemucs_ft", "mps"): 0.17, ("htdemucs_6s", "mps"): 0.06,
               ("htdemucs_ft", "cuda"): 0.15, ("htdemucs_6s", "cuda"): 0.08,
               ("htdemucs_ft", "modal"): 0.15, ("htdemucs_6s", "modal"): 0.08}
STEM_COUNT = {"htdemucs_ft": 4, "htdemucs_6s": 6}
OUT_RATE, OUT_BYTES, OUT_CHANNELS = 44100, 3, 2
#: bytes per second for a compressed source with no header to read (FLAC about 60% of CD, MP3 320k)
_COMPRESSED_BPS = {".flac": 176400 * 0.6, ".mp3": 40000, ".aif": 176400, ".aiff": 176400}


def duration_guess(source: Path) -> float:
    info = wav_info(source) if source.suffix.lower() == ".wav" else None
    if info and info.seconds:
        return info.seconds
    return source.stat().st_size / _COMPRESSED_BPS.get(source.suffix.lower(), 176400)


def estimate(source: Path, model: str, runner: str) -> tuple[float, int]:
    """(seconds, bytes written) for a whole ingest of one source. Loops of each length cover
    the track once, so they add one stem's worth per stem per length."""
    dur = duration_guess(source)
    stems = STEM_COUNT[model]
    per_file = dur * OUT_RATE * OUT_BYTES * OUT_CHANNELS
    files = 1 + stems + stems * len(slicing.BARS)
    where = split.local_device() if runner == "local" else runner
    return dur * SPLIT_SPEED[(model, where)] + 20, round(per_file * files)


# ----------------------------------------------------------------------------- state

class State:
    """One source's progress: <stems_dir>/.ingest/<sha256>.json, rewritten after every stage."""

    def __init__(self, stems_dir: Path, source: Path, digest: str):
        self.dir = stems_dir / ".ingest"
        self.path = self.dir / f"{digest}.json"
        self.work = self.dir / digest
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        except ValueError:
            raise ValueError(f"{self.path} is damaged: delete it to redo this track from the start") from None
        self.data.update(source=str(source), sha256=digest)

    def done(self, stage: str) -> bool:
        return stage in self.data

    def pending(self) -> list[str]:
        return [s for s in STAGES if s not in self.data]

    def save(self, stage: str | None = None, value=None) -> None:
        if stage:
            self.data[stage] = value
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".part")
        tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)


def state_for(stems_dir: Path, source: Path) -> State:
    return State(stems_dir, source, sha256(source))


# ----------------------------------------------------------------------------- names

_UNSAFE = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')


def safe(name: str) -> str:
    """A folder or file name that works on macOS, Windows and the Digitakt's FAT drive."""
    return re.sub(r"\s+", " ", _UNSAFE.sub(" ", name)).strip(" .") or "Untitled"


def fmt_bpm(bpm: float | None) -> str | None:
    if not bpm:
        return None
    return str(int(round(bpm))) if abs(bpm - round(bpm)) < 0.05 else f"{bpm:.1f}"


def track_name(identity: dict, source: Path) -> str:
    artist, title = identity.get("artist"), identity.get("title")
    return safe(f"{artist} - {title}" if artist and title else (title or source.stem))


def folder_name(identity: dict, analysis: dict, source: Path) -> str:
    """`Artist - Title [124 Am]`: Fourier reads the key from the nearest folder that names one."""
    tag = " ".join(x for x in (fmt_bpm(analysis.get("bpm")), analysis.get("key")) if x)
    return safe(f"{track_name(identity, source)} [{tag}]" if tag else track_name(identity, source))


def genre(identity: dict, tags: dict) -> str:
    """The first Discogs style (set only from a confirmed match), else the file's genre tag
    when the track is identified, else Unsorted: an unidentified file's tags may be wrong."""
    styles = identity.get("styles") or []
    if styles:
        return safe(styles[0])
    if identity.get("artist") and identity.get("title") and tags.get("genre"):
        return safe(tags["genre"])
    return UNSORTED


# ----------------------------------------------------------------------------- the run

Report = Callable[[Path, str, str, str], None]   # (source, stage, status, detail)


def ingest_one(source: Path, stems_dir: Path, tools: Tools, model: str, drop_below_db: float,
               report: Report) -> Path:
    """Ingest one source; returns its track folder. A failed stage raises with its name in the
    exception's `stage`; the stages before it are kept."""
    st = state_for(stems_dir, source)
    try:
        return _run_stages(source, st, stems_dir, tools, model, drop_below_db, report)
    except Exception as e:
        e.stage = st.pending()[0] if st.pending() else "file"
        raise


def _run_stages(source: Path, st: State, stems_dir: Path, tools: Tools, model: str, drop_below_db: float,
                report: Report) -> Path:
    if st.done("file"):
        report(source, "file", "skipped", f"already filed in {st.data['file']['folder']}")
        return stems_dir / st.data["file"]["folder"]

    if not st.done("identify"):
        tags = tools.read_tags(source)
        identity = tools.identify(source, tags, read_hint(source))
        st.save("tags", tags)
        st.save("identify", identity)
        report(source, "identify", "flagged" if identity.get("flagged") else "done",
               f"{identity.get('artist') or '?'} - {identity.get('title') or '?'}")
    tags, identity = st.data["tags"], st.data["identify"]

    if not st.done("analyze"):
        st.save("analyze", tools.analyze(source, tags))
        a = st.data["analyze"]
        report(source, "analyze", "done", f"{fmt_bpm(a.get('bpm')) or '?'} BPM, key {a.get('key') or '?'}")
    analysis = st.data["analyze"]

    stems_work = st.work / "stems"
    if st.done("split") and st.data["split"]["model"] != model:
        # Start the work folder over and record that before splitting, so neither a failed
        # split nor stems of the old model can be filed under the new one.
        shutil.rmtree(st.work, ignore_errors=True)
        for stage in ("split", "slice"):
            st.data.pop(stage, None)
        st.save()
    if not st.done("split"):
        shutil.rmtree(stems_work, ignore_errors=True)
        stems = tools.split(source, stems_work)
        kept, dropped = {}, {}
        for name, path in sorted(stems.items()):
            peak = slicing.file_peak_db(path)
            if peak < drop_below_db:
                path.unlink()
                dropped[name] = round(peak, 1) if peak != float("-inf") else None
            else:
                kept[name] = path.name
        st.save("split", {"model": model, "kept": kept, "dropped": dropped})
        report(source, "split", "done", f"kept {', '.join(kept) or 'nothing'}"
               + (f"; dropped {', '.join(dropped)} (silent)" if dropped else ""))
    split = st.data["split"]

    loops_work = st.work / "loops"
    if not st.done("slice"):
        shutil.rmtree(loops_work, ignore_errors=True)
        counts = {}
        bpm = analysis.get("bpm")
        for name, file in split["kept"].items():
            if not bpm:
                break
            prefix = " ".join(x for x in (track_name(identity, source), name, fmt_bpm(bpm), analysis.get("key")) if x)
            counts[name] = len(slicing.cut_loops(stems_work / file, loops_work / name, safe(prefix), bpm,
                                                 analysis.get("grid_start_s") or 0.0, drop_below_db))
        st.save("slice", {"loops": counts})
        report(source, "slice", "done" if bpm else "flagged",
               f"{sum(counts.values())} loops" if bpm else "no tempo, so no loops")

    rel = file_track(source, st, tools, stems_dir)
    st.save("file", {"folder": rel})
    report(source, "file", "done", rel)
    return stems_dir / rel


def file_track(source: Path, st: State, tools: Tools, stems_dir: Path) -> str:
    """Convert the mix, tag every file, write meta.json, then rename the work folder into place.
    The rename is the commit: until it happens nothing under stems_dir's visible folders changes."""
    d = st.data
    identity, analysis, tags = d["identify"], d["analyze"], d["tags"]
    g = genre(identity, tags)
    folder = folder_name(identity, analysis, source)
    target = _free_folder(stems_dir / g, folder, st.data["sha256"])
    if (target / "meta.json").exists():          # renamed before a crash could record it
        return target.relative_to(stems_dir).as_posix()

    work = st.work
    stems_work = work / "stems"
    tools.to_wav(source, work / "mix.wav.part")
    os.replace(work / "mix.wav.part", work / "mix.wav")
    for f in sorted(stems_work.glob("*.wav")):
        os.replace(f, work / f.name)
    if stems_work.exists():
        stems_work.rmdir()

    file_tags = {
        "artist": identity.get("artist") or tags.get("artist"),
        "title": identity.get("title") or tags.get("title") or source.stem,
        "album": identity.get("release") or tags.get("album"),
        "year": identity.get("year") or tags.get("year"),
        "label": identity.get("label") or tags.get("label"),
        "genre": None if g == UNSORTED else g,
        "bpm": analysis.get("bpm"),
        "key": analysis.get("key"),
    }
    file_tags = {k: v for k, v in file_tags.items() if v not in (None, "")}
    for f in sorted(work.rglob("*.wav")):
        tools.write_tags(f, file_tags)

    flagged = list(identity.get("flagged") or [])
    detected = analysis.get("bpm_detected")
    if analysis.get("bpm_source") == "tags" and detected and analysis.get("bpm") \
            and not same_tempo(analysis["bpm"], detected):
        flagged.append(f"analysis: tagged tempo {fmt_bpm(analysis['bpm'])} but the audio sounds like "
                       f"{fmt_bpm(detected)}; check the loops start on the beat")
    if not analysis.get("bpm"):
        flagged.append("analysis: no tempo, so no loops")
    meta = {
        "version": META_VERSION,
        "source": {"path": str(source), "sha256": d["sha256"], "format": source.suffix.lstrip(".").lower(),
                   "duration_s": analysis.get("duration_s")},
        "hint": read_hint(source),
        "identity": {k: v for k, v in identity.items() if k != "flagged"},
        "analysis": analysis,
        "split": d["split"],
        "loops": d["slice"]["loops"],
        "flagged": flagged,
        "genre": g,
        "tool": f"sample-shepherd {_version()}",
    }
    (work / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    os.replace(work, target)
    return target.relative_to(stems_dir).as_posix()


def _free_folder(parent: Path, name: str, digest: str) -> Path:
    """parent/name, or `name (2)`... when another source already filed there."""
    n = 1
    while True:
        p = parent / (name if n == 1 else f"{name} ({n})")
        meta = p / "meta.json"
        if not p.exists():
            return p
        if meta.exists():
            try:
                if json.loads(meta.read_text(encoding="utf-8"))["source"]["sha256"] == digest:
                    return p
            except (ValueError, KeyError):
                pass
        n += 1


def _version() -> str:
    from sample_shepherd import __version__
    return __version__
