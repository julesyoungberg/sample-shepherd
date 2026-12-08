"""The Modal app behind `split --runner modal`: Demucs on a cloud GPU.

split.py runs it as an ephemeral app (`app.run()`), so there is no separate deploy step. Model
weights are cached in a Modal Volume, so only the first run downloads them.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import modal

CACHE = "/cache"

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg")   # Demucs decodes mp3, flac and aiff with ffmpeg
    .uv_pip_install("demucs==4.1.0")
    # Demucs fetches weights from Hugging Face (and torch hub for older models)
    .env({"HF_HOME": f"{CACHE}/hf", "TORCH_HOME": f"{CACHE}/torch"})
    # separate() imports demucs_command from this package; Modal wants local code added last
    .add_local_python_source("sample_shepherd")
)
app = modal.App("sample-shepherd-demucs", image=image)
weights = modal.Volume.from_name("sample-shepherd-demucs-weights", create_if_missing=True)


@app.function(gpu="T4", volumes={CACHE: weights}, timeout=1800)
def separate(audio: bytes, suffix: str, model: str) -> dict[str, bytes]:
    """{stem name: WAV bytes} for one track, split exactly as the local runner does.
    shortcut: stems come back in the return value (about 16 MB per stem-minute); if Modal refuses
    payloads that size for long tracks, write them to a Volume and download with read_file."""
    from sample_shepherd.ingest.split import demucs_command

    with tempfile.TemporaryDirectory() as tmp:
        track = Path(tmp) / f"track{suffix}"
        track.write_bytes(audio)
        r = subprocess.run(demucs_command(track, Path(tmp) / "out", model, "cuda"),
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"Demucs failed (exit {r.returncode}): {r.stderr[-500:]}")
        return {p.stem: p.read_bytes() for p in (Path(tmp) / "out" / model).glob("*.wav")}
