"""Stems with Demucs (MIT), here (on the GPU when there is one) or on a Modal GPU, and the full mix as WAV with ffmpeg.

Everything comes out as PCM WAV, 44.1 kHz, 24-bit, stereo: what slicing.py reads. Sources are
read-only input; Demucs and ffmpeg only read them.
"""
from __future__ import annotations

import functools
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Sequence

Runner = Callable[[Sequence[str]], "subprocess.CompletedProcess[bytes]"]

#: the stems each model writes
STEMS = {
    "htdemucs_ft": ("drums", "bass", "other", "vocals"),
    "htdemucs_6s": ("drums", "bass", "other", "vocals", "guitar", "piano"),
}
INSTALL = "pip install 'sample-shepherd[ingest]'"


def _run(args: Sequence[str]) -> "subprocess.CompletedProcess[bytes]":
    return subprocess.run(list(args), capture_output=True, stdin=subprocess.DEVNULL)


@functools.cache
def local_device() -> str:
    """Where Demucs runs on this computer: an Apple GPU (mps), an NVIDIA GPU (cuda), else the CPU.
    Demucs picks cuda or cpu by itself but never mps; on an M-series Mac that's about 10x slower."""
    try:
        import torch
    except ImportError:
        return "cpu"   # Demucs then fails with the install hint
    if torch.backends.mps.is_available():
        return "mps"
    return "cuda" if torch.cuda.is_available() else "cpu"


def demucs_command(source: Path, out: Path, model: str, device: str, python: str = sys.executable) -> list[str]:
    """Demucs 4.1 CLI. --filename puts stems straight in <out>/<model>/<stem>.wav, whatever the
    track is called. Shared with modal_worker.py so both runners split the same way."""
    return [python, "-m", "demucs", "-n", model, "-d", device, "--int24",
            "--filename", "{stem}.{ext}", "-o", str(out), str(source)]


def split(source: Path, out_dir: Path, *, model: str, runner: str, run: Runner = _run) -> dict[str, Path]:
    """Split source into stems: {stem name: WAV path in out_dir}. Stems are written to a temporary
    folder next to out_dir and moved in only once all of them exist, so a crash never leaves a
    half-written stem that looks finished."""
    if model not in STEMS:
        raise ValueError(f"unknown Demucs model {model!r} (one of {', '.join(STEMS)})")
    if runner not in ("local", "modal"):
        raise ValueError(f"unknown split runner {runner!r} (local or modal)")
    out_dir.mkdir(parents=True, exist_ok=True)
    # Inside out_dir: a rerun clears out_dir, so a temp folder a hard kill left behind goes too.
    with tempfile.TemporaryDirectory(prefix=".split-", dir=out_dir) as tmp:
        tmp = Path(tmp)
        if runner == "local":
            stems_dir = _split_local(source, tmp, model, run)
        else:
            stems_dir = _split_modal(source, tmp, model)
        missing = [s for s in STEMS[model] if not (stems_dir / f"{s}.wav").is_file()]
        if missing:
            raise RuntimeError(f"Demucs wrote no {', '.join(missing)} stem for {source.name}")
        out = {}
        for s in STEMS[model]:
            os.replace(stems_dir / f"{s}.wav", out_dir / f"{s}.wav")
            out[s] = out_dir / f"{s}.wav"
        return out


def _split_local(source: Path, tmp: Path, model: str, run: Runner) -> Path:
    # A subprocess per track, so torch's memory is freed when each track is done.
    r = run(demucs_command(source, tmp, model, local_device()))
    if r.returncode != 0:
        err = (r.stderr or b"").decode(errors="replace").strip()
        if "No module named demucs" in err:
            raise RuntimeError(f"splitting needs Demucs: {INSTALL}")
        raise RuntimeError(f"Demucs failed on {source.name} (exit {r.returncode}): {err[-500:]}")
    return tmp / model


def _split_modal(source: Path, tmp: Path, model: str) -> Path:
    try:
        import modal
        from sample_shepherd.ingest.modal_worker import app, separate
    except ImportError:
        raise RuntimeError(f"the modal runner needs the Modal SDK: {INSTALL}, then `modal setup`") from None
    # shortcut: an ephemeral app per track adds some seconds of startup each; deploy the app and
    # look it up with modal.Function.from_name if that starts to matter for big batches.
    with modal.enable_output(), app.run():
        stems = separate.remote(source.read_bytes(), source.suffix, model)
    for name, data in stems.items():
        (tmp / f"{name}.wav").write_bytes(data)
    return tmp


def to_wav(source: Path, dest: Path, *, run: Runner = _run) -> None:
    """The full mix as PCM WAV, 44.1 kHz, 24-bit, stereo. dest may end in .part, so the format
    is given explicitly."""
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source), "-map", "0:a:0",
           "-ac", "2", "-ar", "44100", "-c:a", "pcm_s24le", "-f", "wav", str(dest)]
    try:
        r = run(cmd)
    except FileNotFoundError:
        raise RuntimeError("ffmpeg not found: install it (macOS: brew install ffmpeg)") from None
    if r.returncode != 0:
        err = (r.stderr or b"").decode(errors="replace").strip()
        raise RuntimeError(f"ffmpeg failed on {source.name} (exit {r.returncode}): {err[-500:]}")
