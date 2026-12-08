"""analyze and split logic, with fake detection and fake subprocesses (no Essentia, Demucs or ffmpeg)."""
import subprocess
from pathlib import Path

import pytest

from conftest import make_wav
from sample_shepherd.ingest import analyze, split


def detected(bpm=124.0, ticks=(0.25, 0.734, 1.218), key="A", scale="minor"):
    return {"bpm": bpm, "ticks": list(ticks), "key": key, "scale": scale, "lufs": -8.04, "duration_s": 300.0}


def test_tags_win_over_detection_but_beats_set_the_grid(tmp_path):
    asked = []

    def detect(source, want_key):
        asked.append(want_key)
        return detected(bpm=62.0, key=None, scale=None)   # half time still agrees

    a = analyze.analyze(tmp_path / "t.wav", {"bpm": 124.0, "key": "F#m"}, detect=detect)
    assert asked == [False]                    # key detection skipped when the tag has one
    assert (a["bpm"], a["bpm_source"], a["key"], a["key_source"]) == (124.0, "tags", "F#m", "tags")
    assert a["grid_start_s"] == 0.25 and a["bpm_detected"] == 62.0 and a["lufs"] == -8.0


def test_detection_fills_in_missing_tags():
    a = analyze.combine({}, detected(key="Eb", scale="major"))
    assert (a["bpm"], a["bpm_source"], a["key"], a["key_source"]) == (124.0, "detected", "D#", "detected")
    assert analyze.combine({}, detected())["key"] == "Am"


def test_no_tempo_without_tags_or_beats():
    a = analyze.combine({}, detected(bpm=0.0, ticks=(), key="", scale=""))
    assert (a["bpm"], a["bpm_source"], a["key"], a["grid_start_s"]) == (None, None, None, 0.0)


def test_disagreeing_tempo_keeps_tag_and_starts_grid_on_a_tick_that_fits_it():
    # tag says 120 (0.5 s beats); the tracker found 90 BPM and a stray first tick at 0.1
    a = analyze.combine({"bpm": 120.0}, detected(bpm=90.0, ticks=(0.1, 0.77, 1.27, 1.77)))
    assert a["bpm"] == 120.0 and a["bpm_source"] == "tags"
    assert a["grid_start_s"] == 0.77


def run_ok(write=()):
    """A fake runner that records commands and writes `write` stems where Demucs would."""
    calls = []

    def run(args):
        calls.append(list(args))
        out = args[args.index("-o") + 1]
        model = args[args.index("-n") + 1]
        for stem in write:
            make_wav(Path(out) / model / f"{stem}.wav", rate=44100, bits=24, channels=2)
        return subprocess.CompletedProcess(args, 0, b"", b"")
    return run, calls


def test_local_split_runs_demucs_on_the_local_device_and_moves_stems_in(tmp_path, monkeypatch):
    monkeypatch.setattr(split, "local_device", lambda: "mps")
    src = make_wav(tmp_path / "in" / "My.Track.wav")
    run, calls = run_ok(write=split.STEMS["htdemucs_6s"])
    out = tmp_path / "work" / "stems"
    stems = split.split(src, out, model="htdemucs_6s", runner="local", run=run)
    cmd = calls[0]
    assert cmd[1:3] == ["-m", "demucs"] and cmd[-1] == str(src)
    assert {"-n", "htdemucs_6s", "--int24", "mps", "{stem}.{ext}"} <= set(cmd)
    assert stems == {s: out / f"{s}.wav" for s in split.STEMS["htdemucs_6s"]}
    assert all(p.is_file() for p in stems.values())
    assert [p.name for p in (tmp_path / "work").iterdir()] == ["stems"]   # temp folder gone


@pytest.mark.parametrize("mps, cuda, want", [(True, False, "mps"), (False, True, "cuda"),
                                             (False, False, "cpu"), (None, None, "cpu")])
def test_local_device_prefers_a_gpu(monkeypatch, mps, cuda, want):
    """None: torch isn't installed."""
    import sys
    import types
    if mps is None:
        monkeypatch.setitem(sys.modules, "torch", None)
    else:
        torch = types.SimpleNamespace(backends=types.SimpleNamespace(mps=types.SimpleNamespace(is_available=lambda: mps)),
                                      cuda=types.SimpleNamespace(is_available=lambda: cuda))
        monkeypatch.setitem(sys.modules, "torch", torch)
    split.local_device.cache_clear()
    try:
        assert split.local_device() == want
    finally:
        split.local_device.cache_clear()   # never leave a fake device cached for later tests


def test_estimate_uses_the_local_device_speed(tmp_path, monkeypatch):
    from sample_shepherd.ingest import pipeline
    src = make_wav(tmp_path / "t.wav")
    monkeypatch.setattr(split, "local_device", lambda: "mps")
    secs, _ = pipeline.estimate(src, "htdemucs_ft", "local")
    dur = pipeline.duration_guess(src)
    assert secs == dur * pipeline.SPLIT_SPEED[("htdemucs_ft", "mps")] + 20


def test_split_fails_without_moving_anything_when_a_stem_is_missing(tmp_path):
    src = make_wav(tmp_path / "t.wav")
    run, _ = run_ok(write=("drums", "bass", "other"))   # no vocals
    out = tmp_path / "work" / "stems"
    with pytest.raises(RuntimeError, match="no vocals stem"):
        split.split(src, out, model="htdemucs_ft", runner="local", run=run)
    assert list(out.iterdir()) == []


@pytest.mark.parametrize("stderr, message", [
    (b"/usr/bin/python: No module named demucs", r"pip install 'sample-shepherd\[ingest\]'"),
    (b"RuntimeError: out of memory", "Demucs failed on t.wav .exit 1.: RuntimeError: out of memory"),
])
def test_split_reports_demucs_failures(tmp_path, stderr, message):
    src = make_wav(tmp_path / "t.wav")
    with pytest.raises(RuntimeError, match=message):
        split.split(src, tmp_path / "stems", model="htdemucs_ft", runner="local",
                    run=lambda a: subprocess.CompletedProcess(a, 1, b"", stderr))


def test_to_wav_asks_ffmpeg_for_24_bit_stereo_wav_and_explains_failures(tmp_path):
    calls = []
    split.to_wav(tmp_path / "t.mp3", tmp_path / "mix.wav.part",
                 run=lambda a: calls.append(a) or subprocess.CompletedProcess(a, 0, b"", b""))
    cmd = " ".join(calls[0])
    assert "-ac 2 -ar 44100 -c:a pcm_s24le -f wav" in cmd and cmd.endswith("mix.wav.part")

    def missing(a):
        raise FileNotFoundError(a[0])
    with pytest.raises(RuntimeError, match="brew install ffmpeg"):
        split.to_wav(tmp_path / "t.mp3", tmp_path / "x", run=missing)
    with pytest.raises(RuntimeError, match="ffmpeg failed on t.mp3 .exit 1.: bad header"):
        split.to_wav(tmp_path / "t.mp3", tmp_path / "x",
                     run=lambda a: subprocess.CompletedProcess(a, 1, b"", b"bad header"))
