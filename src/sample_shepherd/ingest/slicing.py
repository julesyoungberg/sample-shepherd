"""Cut a stem into bar-aligned loops and measure peaks, with the standard library only.

Works on PCM WAV (16, 24 or 32-bit integer), which is what split writes. Peaks are read with
array slicing in C, so a 5-minute stem takes well under a second.
"""
from __future__ import annotations

import math
import sys
import wave
from array import array
from pathlib import Path

#: loop lengths cut from each stem, in bars of 4 beats
BARS = (4, 8)
#: Fourier's loop folders take at most 20 s (PHRASE_DUR at fourier-samples 131ee62)
MAX_LOOP_S = 20.0


def _samples(frames: bytes, width: int) -> array:
    """Signed integer samples, scaled to 32 bits for 24-bit audio (only the peak ratio matters)."""
    if width == 3:
        wide = bytearray(len(frames) // 3 * 4)
        wide[1::4], wide[2::4], wide[3::4] = frames[0::3], frames[1::3], frames[2::3]
        frames, width = bytes(wide), 4
    a = array({2: "h", 4: "i"}[width], frames)
    if sys.byteorder == "big":
        a.byteswap()
    return a


def _full_scale(width: int) -> int:
    return 2 ** (15 if width == 2 else 31)


def peak_db(frames: bytes, width: int) -> float:
    """Sample peak in dBFS; -inf for silence."""
    if width not in (2, 3, 4):
        raise ValueError(f"unsupported WAV sample width: {width * 8} bits")
    a = _samples(frames, width)
    peak = max((max(a), -min(a))) if len(a) else 0
    return 20 * math.log10(peak / _full_scale(width)) if peak else float("-inf")


def file_peak_db(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return peak_db(w.readframes(w.getnframes()), w.getsampwidth())


def cut_loops(stem: Path, out_dir: Path, name: str, bpm: float, grid_start_s: float,
              drop_below_db: float) -> list[Path]:
    """Write `<name> <N>bar <i>.wav` loops of each length in BARS into out_dir, starting on the
    grid. Loops longer than MAX_LOOP_S, past the end, or quieter than drop_below_db are skipped.
    shortcut: the first beat is taken as a bar start (no downbeat detection); fine for most
    dance music, revisit if loops start mid-bar."""
    if bpm <= 0:
        raise ValueError(f"bad tempo {bpm}")
    out: list[Path] = []
    with wave.open(str(stem), "rb") as w:
        params, rate, width, ch = w.getparams(), w.getframerate(), w.getsampwidth(), w.getnchannels()
        audio = w.readframes(w.getnframes())
    frame_bytes = width * ch
    total = len(audio) // frame_bytes
    for bars in BARS:
        length_s = bars * 4 * 60.0 / bpm
        if length_s > MAX_LOOP_S:
            continue
        n = round(length_s * rate)
        start = round(grid_start_s * rate)
        i = 0
        while start + n <= total:
            chunk = audio[start * frame_bytes:(start + n) * frame_bytes]
            start += n
            if peak_db(chunk, width) < drop_below_db:
                continue
            i += 1
            path = out_dir / f"{name} {bars}bar {i:02d}.wav"
            path.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(path), "wb") as o:
                o.setparams(params)
                o.writeframes(chunk)
            out.append(path)
    return out
