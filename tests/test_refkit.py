"""`export ref-kit`: kits of library one-shots that sound like the hits in reference songs."""
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

import pytest

from conftest import make_wav
from sample_shepherd.cli import main
from sample_shepherd.export import refkit

RATE = 44100


def bursts(path: Path, at: list[tuple[float, int]], seconds: float = 2.0) -> Path:
    """A mono 16-bit WAV, silent but for 50 ms bursts at (time, level)."""
    data = bytearray(2 * round(seconds * RATE))
    for t, level in at:
        start = round(t * RATE)
        for i in range(start, start + round(0.05 * RATE)):
            data[2 * i:2 * i + 2] = (level if i % 2 else -level).to_bytes(2, "little", signed=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(data))
    return path


def test_hits_are_the_loudest_onsets_in_time_order_cut_short(tmp_path):
    stem = bursts(tmp_path / "drums.wav", [(0.2, 20000), (0.7, 5000), (1.2, 30000), (1.6, 100)])
    got = refkit.hits(stem, tmp_path / "hits", "drums")
    assert [p.name for p in got] == ["drums-00.wav", "drums-01.wav", "drums-02.wav"]   # 100 is under the floor
    with wave.open(str(got[0])) as w:
        assert w.getnframes() == round(refkit.HIT_S * RATE)
    loud = refkit.hits(stem, tmp_path / "loud", "drums", most=2)
    with wave.open(str(loud[1])) as w:      # the 0.7 s burst is left out, so the second is at 1.2 s
        assert max(abs(int.from_bytes(w.readframes(1000)[i:i + 2], "little", signed=True))
                   for i in range(0, 2000, 2)) == 30000
    assert refkit.hits(make_wav(tmp_path / "silent.wav"), tmp_path / "s", "x") == []


def _library(tmp_path):
    """A master manifest and its render: source a/<name> -> CATEGORY/fam/<name>."""
    files = {"k1.wav": "KICKS", "k2.wav": "KICKS", "s1.wav": "SNARES", "b1.wav": "SUB", "twin.wav": "KICKS"}
    lib, master, render = tmp_path / "lib", tmp_path / "master", tmp_path / "render"
    cats: dict = {}
    for name, cat in files.items():
        cats.setdefault(cat, {"entries": []})["entries"].append({"src": f"a/{name}", "out": f"fam/{name}"})
        make_wav(render / "DRUMS" / f"01_{cat}" / "fam" / name, frames=4800)
    make_wav(render / "DRUMS" / "01_KICKS" / "other" / "twin.wav")     # two render files, one name
    master.mkdir()
    (master / "manifest.json").write_text(json.dumps({"src_roots": [str(lib)], "categories": cats}))
    return lib, master, render


def test_picks_rank_by_summed_similarity_within_the_stems_categories(tmp_path):
    lib, master, render = _library(tmp_path)
    to_render = refkit.render_by_source(master, render)
    assert to_render[str(lib / "a/k1.wav")] == "DRUMS/01_KICKS/fam/k1.wav"
    assert str(lib / "a/twin.wav") not in to_render
    matches = {
        "h1": [(str(lib / "a/k1.wav"), 0.9), (str(lib / "a/k2.wav"), 0.8)],
        "h2": [(str(lib / "a/k2.wav"), 0.7), (str(lib / "a/s1.wav"), 0.6)],
        "bass": [(str(lib / "a/k1.wav"), 0.99), (str(lib / "a/b1.wav"), 0.5), ("/elsewhere.wav", 1.0)],
    }
    stem_of = {"h1": "drums", "h2": "drums", "bass": "bass"}
    picks = refkit.pick(matches, stem_of, to_render, choices=2)
    assert len(picks) == 16 * 2
    by = {(p.slot, p.choice): p for p in picks}
    # k2 is near two hits (1.5) and k1 near one drum hit (0.9): the bass hit's 0.99 for a kick
    # doesn't count, since the bass stem only matches SUB
    assert (by[1, 0].rel, by[1, 0].score, by[1, 0].hits) == ("DRUMS/01_KICKS/fam/k2.wav", 1.5, 2)
    assert by[1, 1].rel == "DRUMS/01_KICKS/fam/k1.wav" and by[2, 0].rel is None
    assert by[3, 0].rel == "DRUMS/01_SNARES/fam/s1.wav"
    assert [p.rel for p in picks if p.role == "BASS" and p.rel] == ["DRUMS/01_SUB/fam/b1.wav"]


def test_search_reads_fourier_json_and_says_when_the_patch_is_missing():
    out = json.dumps([{"file": "/t/h.wav", "matches": [{"path": "/lib/k.wav", "score": 0.91}]}])
    seen = []

    def run(args, **kw):
        seen.append(args)
        return subprocess.CompletedProcess(args, 0, out, "")
    assert refkit.search(["fourier"], [Path("/t/h.wav")], 5, run=run) == {"/t/h.wav": [("/lib/k.wav", 0.91)]}
    assert seen[0][:5] == ["fourier", "search", "--json", "--top", "5"] and seen[0][-2:] == ["--like-file", "/t/h.wav"]
    with pytest.raises(RuntimeError, match="patch 0015"):
        refkit.search(["fourier"], [Path("/t/h.wav")], 5,
                      run=lambda args, **kw: subprocess.CompletedProcess(args, 0, "a table", ""))


FAKE_FOURIER = """#!{python}
import json, os, sys
files = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--like-file"]
print(json.dumps([{{"file": f, "matches": [{{"path": os.environ["FAKE_KICK"], "score": 0.9}}]}} for f in files]))
"""


def test_cli_keeps_no_song_audio_and_copies_only_library_picks(tmp_path, monkeypatch, capsys):
    lib, master, render = _library(tmp_path)
    song = make_wav(tmp_path / "songs" / "Artist - Song.wav")
    before = song.read_bytes()
    fake = tmp_path / "bin" / "fourier"
    fake.parent.mkdir()
    fake.write_text(FAKE_FOURIER.format(python=sys.executable))
    fake.chmod(0o755)
    monkeypatch.setenv("FAKE_KICK", str(lib / "a/k1.wav"))
    monkeypatch.delenv("SAMPLE_SHEPHERD_CONFIG", raising=False)
    conf = tmp_path / "c.toml"
    conf.write_text(f'[fourier]\ncommand = "{fake}"\n')
    temps = []

    def fake_split(source, out_dir, *, model, runner):
        temps.append(out_dir)
        return {"drums": bursts(out_dir / "drums.wav", [(0.2, 20000), (1.0, 20000)]),
                "vocals": make_wav(out_dir / "vocals.wav")}
    monkeypatch.setattr("sample_shepherd.ingest.split.split", fake_split)
    out = tmp_path / "kits"
    args = ["--config", str(conf), "export", "ref-kit", str(song), "--name", "TEST", "--render", str(render),
            "--master", str(master), "--out", str(out), "--choices", "1"]
    assert main([*args, "--dry-run"]) == 0
    assert not out.exists() and not temps and "nothing written" in capsys.readouterr().out
    assert main(args) == 0
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == [
        "REFS/TEST/01 KICK k1.wav", "TEST.csv"]
    assert "2 hits" in capsys.readouterr().out
    assert song.read_bytes() == before and temps and not any(t.exists() for t in temps)
    assert main(args) == 2      # never written over
    assert "exists" in capsys.readouterr().err
