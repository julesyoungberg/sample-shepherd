"""Tempo, beat grid, key and loudness of a source, with Essentia (AGPL-3.0, `[ingest]` extra only).

Tags win over detection for BPM and key (Beatport writes both and they're usually right), but
beats are always detected, because slicing needs the time of the first beat.
"""
from __future__ import annotations

from pathlib import Path

from sample_shepherd.ingest.tags import normalize_key
from typing import Callable

#: Essentia's rhythm and key algorithms expect 44.1 kHz
RATE = 44100
#: how far tag and detected BPM may differ, as a fraction, and still count as the same tempo
BPM_TOLERANCE = 0.04


def analyze(source: Path, tags: dict, *, detect: Callable[[Path, bool], dict] | None = None) -> dict:
    """{bpm, bpm_source, key, key_source, lufs, grid_start_s, duration_s, bpm_detected}.
    `detect` is the audio analysis (Essentia by default); tests pass a fake."""
    d = (detect or _essentia_detect)(source, not tags.get("key"))
    return combine(tags, d)


def combine(tags: dict, d: dict) -> dict:
    """Merge the file's tags with what detection found. `d` holds bpm, ticks, key, scale, lufs
    and duration_s; key and scale are None when key detection was skipped."""
    detected_bpm = d["bpm"] if d.get("bpm") and d.get("ticks") else None
    tag_bpm = tags.get("bpm") or None
    if tag_bpm:
        bpm, bpm_source = float(tag_bpm), "tags"
    elif detected_bpm:
        bpm, bpm_source = round(float(detected_bpm), 2), "detected"
    else:
        bpm, bpm_source = None, None

    # The first detected beat starts the grid. When the tag tempo and the detected one disagree
    # (beyond half or double time), the tracker locked onto something else, so its first tick
    # may not be a beat: then the grid starts at the first tick that fits the tag tempo, i.e.
    # the first one whose next tick is a whole number of tag beats away. If none fits, the first
    # tick is still an onset, which beats guessing 0.0 for tracks that open with silence.
    # The tag BPM is kept either way, and bpm_detected goes into meta.json for checking by ear.
    ticks = d.get("ticks") or []
    grid_start = float(ticks[0]) if ticks else 0.0
    if tag_bpm and detected_bpm and not same_tempo(float(tag_bpm), detected_bpm):
        grid_start = _first_fitting_tick(ticks, 60 / float(tag_bpm), grid_start)

    if tags.get("key"):
        key, key_source = tags["key"], "tags"
    else:
        key = format_key(d.get("key"), d.get("scale"))
        key_source = "detected" if key else None

    return {
        "bpm": bpm, "bpm_source": bpm_source,
        "key": key, "key_source": key_source,
        "lufs": round(float(d["lufs"]), 1),
        "grid_start_s": round(grid_start, 4),
        "duration_s": round(float(d["duration_s"]), 3),
        "bpm_detected": round(float(detected_bpm), 2) if detected_bpm else None,
    }


def same_tempo(a: float, b: float) -> bool:
    """True when b is a, half a or double a, within BPM_TOLERANCE."""
    return any(abs(b - a * f) <= a * f * BPM_TOLERANCE for f in (0.5, 1, 2))


def _first_fitting_tick(ticks: list[float], beat_s: float, fallback: float) -> float:
    for a, b in zip(ticks, ticks[1:]):
        beats = (b - a) / beat_s
        if round(beats) >= 1 and abs(beats - round(beats)) <= BPM_TOLERANCE * round(beats):
            return float(a)
    return fallback


def format_key(key: str | None, scale: str | None) -> str | None:
    """Essentia's ("A", "minor") -> "Am"; ("Eb", "major") -> "D#": spelled as tags.normalize_key
    spells tag keys (sharps only), so a key reads the same whichever way it was found."""
    if not key or scale not in ("major", "minor"):
        return None
    return normalize_key(key + ("m" if scale == "minor" else ""))


def _essentia_detect(source: Path, want_key: bool) -> dict:
    try:
        import essentia.standard as es
    except ImportError:
        raise RuntimeError("analysis needs Essentia: pip install 'sample-shepherd[ingest]'") from None
    mono = es.MonoLoader(filename=str(source), sampleRate=RATE)()
    bpm, ticks, _confidence, _estimates, _intervals = es.RhythmExtractor2013(method="multifeature")(mono)
    key = scale = None
    if want_key:
        # edma: key profiles built from electronic dance music
        key, scale, _strength = es.KeyExtractor(profileType="edma", sampleRate=RATE)(mono)
    stereo, rate, *_ = es.AudioLoader(filename=str(source))()
    lufs = es.LoudnessEBUR128(sampleRate=rate)(stereo)[2]
    return {"bpm": float(bpm), "ticks": [float(t) for t in ticks], "key": key, "scale": scale,
            "lufs": float(lufs), "duration_s": len(mono) / RATE}
