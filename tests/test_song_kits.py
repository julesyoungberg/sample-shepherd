"""`export song-kits`: a kit of the library sounds closest to the hits in reference songs."""
import json
import math
import os
import subprocess
import wave
from pathlib import Path

import pytest

from conftest import make_wav
from sample_shepherd import cli
from sample_shepherd.export import kits, song_kits
from sample_shepherd.organize import library
from test_tags import make_master

RATE = 1000


def _sound(path, parts, secs, rate=8000, channels=1):
    """A WAV made at test time: the sum of decaying sines, each (start s, hz, amplitude,
    decay time constant s)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    vals = []
    for i in range(int(secs * rate)):
        t = i / rate
        v = sum(a * math.exp(-(t - t0) / tau) * math.sin(2 * math.pi * hz * (t - t0))
                for t0, hz, a, tau in parts if t >= t0)
        vals += [int(max(-1, min(1, v)) * 32767)] * channels
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(b"".join(v.to_bytes(2, "little", signed=True) for v in vals))
    return path


KICK = [(0.0, 55, 0.9, 0.06)]          # a clean kick: low, decaying by ~60 dB in 0.4 s


def _render(tmp_path, files):
    """An indexed master and its render: files are (render path, pack). Each master file's
    library source is /lib/<pack>/x/<name>, as make_master writes it."""
    entries = []
    for rel, pack in files:
        make_wav(tmp_path / "render" / rel)
        entries.append((kits.category_of(rel), f"fam/{Path(rel).name}", pack, [], "fam"))
    make_master(tmp_path / "master", entries)
    db = tmp_path / "lib.sqlite"
    assert cli.main(["library", "index", str(tmp_path / "master"), "--db", str(db)]) == 0
    return tmp_path / "render", db


def test_hits_are_the_loudest_onsets_cut_at_the_next_one(tmp_path):
    # hat-like bursts at 0.1 s (loud), 0.5 s and 1.0 s (quiet), in 2 s at 8 kHz
    stem = _sound(tmp_path / "drums.wav", [(0.1, 2000, 0.9, 0.02), (0.5, 2000, 0.5, 0.02),
                                           (1.0, 2000, 0.1, 0.02)], 2.0)
    hits = song_kits.cut_hits(stem, tmp_path / "hits", [0.1, 0.5, 1.0, 1.98, 1.999], keep=2)
    assert [h.name for h in hits] == ["drums-800.wav", "drums-4000.wav"]     # in time order
    lengths = [wave.open(str(h)).getnframes() for h in hits]
    assert lengths == [3200, 4000]        # cut at the next onset (and at most HIT_S)
    assert song_kits.cut_hits(stem, tmp_path / "hits", [1.98, 1.999], keep=5) == []   # too short


def test_bass_vocal_and_other_hits_ring_out_past_the_next_onset(tmp_path):
    stem = _sound(tmp_path / "vocals.wav", [(0.1, 300, 0.9, 0.5), (0.3, 400, 0.2, 0.5)], 2.0)
    hits = song_kits.cut_hits(stem, tmp_path / "hits", [0.1, 0.3], keep=1)
    assert [h.name for h in hits] == ["vocals-800-1000ms.wav"] and song_kits.stem_of(hits[0]) == "vocals"
    with wave.open(str(hits[0])) as w:
        assert w.getnframes() == 8000                          # TONAL_HIT_S, not cut at 0.3 s
        x = song_kits._mono(w.readframes(8000), 2, 1)
    assert abs(x[-1]) < 0.001                                  # faded out, no click
    # a phrase with onsets closer than TONAL_HIT_S gives one hit, not three overlapping ones
    phrase = _sound(tmp_path / "bass.wav", [(0.1, 80, 0.9, 0.5), (0.3, 90, 0.3, 0.5), (0.5, 100, 0.3, 0.5),
                                            (1.5, 80, 0.2, 0.5)], 3.0)
    hits = song_kits.cut_hits(phrase, tmp_path / "hits", [0.1, 0.3, 0.5, 1.5], keep=3)
    assert [h.name for h in hits] == ["bass-800-1000ms.wav", "bass-12000-1000ms.wav"]


def test_ringing_roles_take_no_gated_sounds(tmp_path):
    render, db = _render(tmp_path, [("DRUMS/04_HATS/open-x/o1.wav", "P1"), ("DRUMS/04_HATS/closed-x/h1.wav", "P1"),
                                    ("VOX/a/v1.wav", "P1"), ("VOX/a/v2.wav", "P1")])
    samples, _ = kits.render_samples(render, library.samples(db))
    for rel, secs in (("DRUMS/04_HATS/open-x/o1.wav", 0.1), ("DRUMS/04_HATS/closed-x/h1.wav", 0.1),
                      ("VOX/a/v1.wav", 0.2), ("VOX/a/v2.wav", 0.8)):
        _sound(render / rel, [(0.0, 1000, 0.5, 0.1)], secs)
    ok = song_kits.usable(render)
    assert {Path(s.rel).name: ok(s) for s in samples} == {"o1.wav": False, "h1.wav": True,
                                                          "v1.wav": False, "v2.wav": True}


def test_a_kick_hit_keeps_its_tail_but_not_the_drums_after_it(tmp_path):
    # a kick at 0.1 s and a bright hat at 0.25 s, in stereo
    stem = _sound(tmp_path / "drums.wav", [(0.1, 55, 0.9, 0.06), (0.25, 3000, 0.5, 0.05)], 1.0, channels=2)
    kick, hat = song_kits.cut_hits(stem, tmp_path / "hits", [0.1, 0.25], keep=2)
    assert (kick.name, hat.name) == ("kick-800-500ms.wav", "drums-2000.wav")
    assert song_kits.stem_of(kick) == "kick" and song_kits.stem_of(hat) == "drums"
    with wave.open(str(kick)) as w:
        assert (w.getnframes(), w.getnchannels()) == (4000, 2)     # KICK_HIT_S, not cut at the hat
        x = song_kits._mono(w.readframes(4000), 2, 2)
    # after the hat's onset (0.15 s in) only the low end is left
    assert song_kits.low_share(x[1300:], 8000) > 0.95 and song_kits.low_share(x[1200:1300], 8000) < 0.9
    with wave.open(str(hat)) as w:
        assert w.getnframes() == 4800                          # other drum hits are cut as before


def test_only_clean_full_kicks_are_good(tmp_path):
    def good(name, parts, secs=0.4):
        return song_kits.good_kick(_sound(tmp_path / f"{name}.wav", parts, secs))
    assert good("clean", KICK)
    assert not good("short", KICK, secs=0.15)                         # gated
    assert not good("bright", [(0.0, 2000, 0.9, 0.06)])               # no low end
    assert not good("ringing", [(0.0, 55, 0.9, 10.0)])                # doesn't decay
    assert not good("double", KICK + [(0.2, 55, 0.9, 0.06)])          # hits twice
    assert not good("missing", [], secs=0) and not song_kits.good_kick(tmp_path / "none.wav")


def test_stems_are_split_once_per_song_and_reused(tmp_path):
    song = make_wav(tmp_path / "song.wav")
    calls = []

    def split(src, out, model, runner):
        calls.append(src)
        return {s: make_wav(out / f"{s}.wav") for s in ("drums", "bass", "other", "vocals", "guitar")}

    first = song_kits.stems_for(song, tmp_path / "cache", model="m", runner="local", split=split)
    again = song_kits.stems_for(song, tmp_path / "cache", model="m", runner="local", split=split)
    assert first == again and sorted(first) == ["bass", "drums", "other", "vocals"] and len(calls) == 1
    first["bass"].unlink()             # a split stopped midway: split again, not reuse a part
    song_kits.stems_for(song, tmp_path / "cache", model="m", runner="local", split=split)
    assert len(calls) == 2


def test_a_master_without_a_readable_manifest_is_a_clear_error(tmp_path):
    with pytest.raises(ValueError, match="no readable Fourier master manifest"):
        song_kits.sources(tmp_path)
    (tmp_path / "manifest.json").write_text('{"categories": {"KICKS": {"entries": [{"src": "a"}]}}}')
    with pytest.raises(ValueError, match="no readable Fourier master manifest"):
        song_kits.sources(tmp_path)


def test_each_slot_takes_the_closest_sounds_of_its_role(tmp_path):
    render, db = _render(tmp_path, [
        ("DRUMS/01_KICKS/a/k1.wav", "P1"), ("DRUMS/01_KICKS/a/k2.wav", "P2"),
        ("DRUMS/01_KICKS/a/k3.wav", "P1"), ("DRUMS/02_SNARES/a/s1.wav", "P1"),
        ("TONAL/10_SUB/a/b1.wav", "P3"),
    ])
    samples, _ = kits.render_samples(render, library.samples(db))
    results = [   # per hit: what Fourier found, by library path
        [("/lib/P1/x/k1.wav", 0.7), ("/lib/P2/x/k2.wav", 0.9), ("/elsewhere/k9.wav", 0.99)],
        [("/lib/P1/x/k1.wav", 0.95), ("/lib/P1/x/s1.wav", 0.6)],
        [("/lib/P3/x/b1.wav", 0.8)],
        [("/lib/P1/x/s1.wav", 0.6)],
    ]
    sources = song_kits.sources(tmp_path / "master")
    # five library sounds found, four of them in the master and in the render
    assert song_kits.traced(results, sources, samples) == (5, 4, 4)
    # kick hits vote only for kicks: s1 has the snare hit's 0.6, not the second kick hit's too
    score = song_kits.scores(results, ["kick", "kick", "bass", "drums"], sources, samples)
    assert score == {"DRUMS/01_KICKS/a/k1.wav": 1.65, "DRUMS/01_KICKS/a/k2.wav": 0.9,
                     "DRUMS/02_SNARES/a/s1.wav": 0.6, "TONAL/10_SUB/a/b1.wav": 0.8}
    picks = song_kits.pick("MIRACLES", samples, score, choices=2)
    got = {(p.slot, p.choice): p.sample and Path(p.sample.rel).name for p in picks}
    assert len(picks) == 16 * 2 and got[(1, 0)] == "k1.wav" and got[(1, 1)] == "k2.wav"
    assert got[(2, 0)] is None             # k3 was never close to a hit
    assert got[(3, 0)] == "s1.wav" and got[(13, 0)] == "b1.wav"
    assert picks[0].name == "ARTISTS/MIRACLES/01 KICK a k1.wav"


def test_a_sound_like_many_hits_beats_one_like_a_single_hit_and_stems_keep_to_their_roles(tmp_path):
    render, db = _render(tmp_path, [("DRUMS/01_KICKS/a/k1.wav", "P1"), ("DRUMS/01_KICKS/a/k2.wav", "P1"),
                                    ("TONAL/10_SUB/a/b1.wav", "P1")])
    samples, _ = kits.render_samples(render, library.samples(db))
    sources = song_kits.sources(tmp_path / "master")
    k1, k2, b1 = "/lib/P1/x/k1.wav", "/lib/P1/x/k2.wav", "/lib/P1/x/b1.wav"
    results = [[(k1, 0.95), (k2, 0.8)], [(k2, 0.8)], [(k1, 0.99), (b1, 0.5)]]
    score = song_kits.scores(results, ["kick", "kick", "bass"], sources, samples)
    # k2 is near two kick hits (1.6) and beats k1's one close kick hit (0.95); the bass hit's
    # 0.99 for k1 doesn't count, since a bass hit only fills SUB
    assert score == {"DRUMS/01_KICKS/a/k2.wav": 1.6, "DRUMS/01_KICKS/a/k1.wav": 0.95, "TONAL/10_SUB/a/b1.wav": 0.5}
    assert song_kits.stem_of(Path("/c/hits/drums-4410.wav")) == "drums"


def test_per_role_votes_only_fill_what_the_main_score_leaves_empty(tmp_path, monkeypatch):
    render, db = _render(tmp_path, [("DRUMS/01_KICKS/a/k1.wav", "P1"), ("DRUMS/01_KICKS/a/k2.wav", "P1"),
                                    ("DRUMS/02_SNARES/a/s1.wav", "P1"), ("DRUMS/02_SNARES/a/s2.wav", "P1"),
                                    ("DRUMS/04_HATS/closed-x/h1.wav", "P1"), ("DRUMS/04_HATS/open-x/o1.wav", "P1")])
    samples, _ = kits.render_samples(render, library.samples(db))
    monkeypatch.setattr(song_kits, "PER_HIT", 1)
    sources = song_kits.sources(tmp_path / "master")
    kick = [("/lib/P1/x/k1.wav", 0.9), ("/lib/P1/x/k2.wav", 0.8), ("/lib/P1/x/s2.wav", 0.6),
            ("/lib/P1/x/h1.wav", 0.7), ("/lib/P1/x/o1.wav", 0.5)]
    snare = [("/lib/P1/x/s1.wav", 0.4), ("/lib/P1/x/s2.wav", 0.3)]
    results, stems = [kick, snare], ["drums", "drums"]
    score = song_kits.scores(results, stems, sources, samples)
    fill = song_kits.fill_scores(results, stems, sources, samples)
    # per role, the first hit also votes for the second snare and the open hat
    assert fill["DRUMS/02_SNARES/a/s2.wav"] == 0.6 and fill["DRUMS/04_HATS/open-x/o1.wav"] == 0.5
    picks = {p.role: p.sample.rel for p in song_kits.pick("X", samples, score, 1, fill)
             if p.sample and p.choice == 0 and p.slot in (3, 6, 7)}
    # the snare the song's snare voted for stays first, over the one only the first hit liked,
    # and the open hat, which no main vote reached, still fills
    assert picks == {"SNARE": "DRUMS/02_SNARES/a/s1.wav", "HAT CL": "DRUMS/04_HATS/closed-x/h1.wav",
                     "HAT OP": "DRUMS/04_HATS/open-x/o1.wav"}


def test_a_long_tom_past_the_main_matches_still_fills_its_slot(tmp_path, monkeypatch):
    render, db = _render(tmp_path, [("DRUMS/02_SNARES/a/s1.wav", "P1"), ("DRUMS/06_TOMS/a/t1.wav", "P1")])
    samples, _ = kits.render_samples(render, library.samples(db))
    monkeypatch.setattr(song_kits, "MAIN_TOP", 2)
    sources = song_kits.sources(tmp_path / "master")
    hit = [("/lib/P1/x/s1.wav", 0.9), ("/elsewhere/a.wav", 0.8), ("/lib/P1/x/t1.wav", 0.5)]
    score = song_kits.scores([hit], ["drums"], sources, samples)
    fill = song_kits.fill_scores([hit], ["drums"], sources, samples)
    assert score == {"DRUMS/02_SNARES/a/s1.wav": 0.9}          # the main score reads 2 matches
    assert fill["DRUMS/06_TOMS/a/t1.wav"] == 0.5                # the fill step reads them all
    picks = song_kits.pick("X", samples, score, 1, fill)
    assert [p.sample.rel for p in picks if p.role == "TOM"] == ["DRUMS/06_TOMS/a/t1.wav"]


def test_check_fourier_wants_search_json(tmp_path, monkeypatch):
    from sample_shepherd.config import Config
    fake = tmp_path / "fourier"
    fake.write_text("#!/bin/sh\n")
    fake.chmod(0o755)
    cfg = Config(work_dir=tmp_path, fourier_command=str(fake))
    song_kits.check_fourier(cfg, _fake_run("  --json  print matches as JSON")[0])
    with pytest.raises(RuntimeError, match="patch 0015"):
        song_kits.check_fourier(cfg, _fake_run("  --like-file PATH")[0])
    with pytest.raises(RuntimeError, match="fourier not found"):
        song_kits.check_fourier(Config(work_dir=tmp_path, fourier_command=str(tmp_path / "none")))


def _fake_run(stdout, code=0, stderr=""):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, code, stdout, stderr)
    return run, calls


def test_fourier_search_reads_a_json_line_per_hit_and_explains_an_old_fourier(tmp_path):
    from sample_shepherd.config import Config
    cfg = Config(work_dir=tmp_path)
    lines = "Loading…\n" + "\n".join(json.dumps({"query": q, "results": [{"path": "/lib/k.wav", "sim": s}]})
                                       for q, s in (("/h/b.wav", 0.5), ("/h/a.wav", 0.8)))
    run, calls = _fake_run(lines)
    got = song_kits.fourier_search(cfg, run)([Path("/h/a.wav"), Path("/h/b.wav")], 300)
    assert got == [[("/lib/k.wav", 0.8)], [("/lib/k.wav", 0.5)]]
    assert calls[0][1:] == ["search", "--json", "--top", "300", "--like-file", "/h/a.wav", "--like-file", "/h/b.wav"]
    run, _ = _fake_run("", 2, "Error: No such option: --json")
    with pytest.raises(RuntimeError, match="patched build"):
        song_kits.fourier_search(cfg, run)([Path("/h/a.wav")], 300)
    run, _ = _fake_run(lines)
    with pytest.raises(RuntimeError, match="no results line"):
        song_kits.fourier_search(cfg, run)([Path("/h/c.wav")], 300)



def test_fourier_search_splits_many_hits_over_several_runs(tmp_path, monkeypatch):
    from sample_shepherd.config import Config
    calls = []

    def run(cmd, **kw):         # answers for the hits it was given
        calls.append(cmd)
        qs = [cmd[i + 1] for i, x in enumerate(cmd) if x == "--like-file"]
        out = "\n".join(json.dumps({"query": q, "results": [{"path": "/lib/k.wav", "sim": int(q[6]) / 10}]})
                        for q in qs)
        return subprocess.CompletedProcess(cmd, 0, out, "")
    monkeypatch.setattr(song_kits, "ARG_BYTES", 60)     # two "--like-file /h/hitN.wav" per run
    hits = [Path(f"/h/hit{i}.wav") for i in range(5)]
    got = song_kits.fourier_search(Config(work_dir=tmp_path), run)(hits, 300)
    assert len(calls) == 3 and [c.count("--like-file") for c in calls] == [2, 2, 1]
    assert got == [[("/lib/k.wav", i / 10)] for i in range(5)]          # in the hits' order


def test_cli_dry_run_touches_nothing_and_a_run_writes_one_artist_kit(tmp_path, monkeypatch, capsys):
    render, db = _render(tmp_path, [("DRUMS/01_KICKS/a/k1.wav", "P1"), ("DRUMS/01_KICKS/a/k2.wav", "P1"),
                                    ("DRUMS/02_SNARES/a/s1.wav", "P1")])
    _sound(render / "DRUMS/01_KICKS/a/k1.wav", KICK, 0.4)       # k2 stays a silent, unusable kick
    songs = tmp_path / "songs"
    make_wav(songs / "one.wav"), make_wav(songs / "two.flac")
    work = tmp_path / "work"

    def stems_for(song, cache, model, runner):     # each song: a kick, then a snare-ish hit
        return {"drums": _sound(cache / song.stem / "stems" / "drums.wav",
                                [(0.0, 55, 0.9, 0.06), (0.3, 1500, 0.9, 0.05)], 0.6)}
    monkeypatch.setattr(song_kits, "stems_for", stems_for)
    monkeypatch.setattr(song_kits, "essentia_onsets", lambda wav: [0.0, 0.3])
    monkeypatch.setattr(song_kits, "check_fourier", lambda cfg: None)
    monkeypatch.setattr(song_kits, "fourier_search", lambda cfg: lambda hits, top: [
        [("/lib/P1/x/k2.wav", 0.95), ("/lib/P1/x/k1.wav", 0.9), ("/lib/P1/x/s1.wav", 0.7)] for _ in hits])
    out = tmp_path / "kits"
    args = ["--work-dir", str(work), "export", "song-kits", str(songs), "--name", "MIRACLES",
            "--render", str(render), "--db", str(db), "--out", str(out), "--choices", "1"]
    assert cli.main([*args, "--dry-run"]) == 0
    assert "would split 2 songs" in capsys.readouterr().out
    assert not out.exists() and not work.exists()
    assert cli.main(args) == 0
    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.wav"))
    assert files == ["ARTISTS/MIRACLES/01 KICK k1.wav", "ARTISTS/MIRACLES/03 SNARE s1.wav"]
    assert (out / "kits.csv").read_text().startswith("kit,slot,role")
    assert cli.main(args) == 2 and "isn't empty" in capsys.readouterr().err
    bad = [x if x != "MIRACLES" else "A/B" for x in args]
    assert cli.main(bad) == 2 and "--name 'A/B'" in capsys.readouterr().err
    for flag, value in (("--choices", "30"), ("--hits", "0")):     # refused before any split, dry run too
        bad = [*args[:-2], "--out", str(tmp_path / "y"), flag, value, "--dry-run"]
        assert cli.main(bad) == 2 and "must be 1 to 26" in capsys.readouterr().err


def test_kits_built_together_dont_all_take_the_kick_that_is_like_every_kick(tmp_path, monkeypatch):
    render, db = _render(tmp_path, [("DRUMS/01_KICKS/a/k1.wav", "P1"), ("DRUMS/01_KICKS/a/ka.wav", "P1"),
                                    ("DRUMS/01_KICKS/a/kb.wav", "P1")])
    samples, _ = kits.render_samples(render, library.samples(db))
    sources = song_kits.sources(tmp_path / "master")
    monkeypatch.setattr(song_kits, "PER_HIT", 1)
    a = [("/lib/P1/x/k1.wav", 0.9), ("/lib/P1/x/ka.wav", 0.85)]       # k1 is close to every kick hit
    b = [("/lib/P1/x/k1.wav", 0.9), ("/lib/P1/x/kb.wav", 0.85)]
    hub = song_kits.hub_penalty([a, a, b, b], ["kick"] * 4, sources, samples)
    assert hub == {"DRUMS/01_KICKS/a/k1.wav": 0.9, "DRUMS/01_KICKS/a/ka.wav": 0.425,
                   "DRUMS/01_KICKS/a/kb.wav": 0.425}
    assert song_kits.scores([a, a], ["kick"] * 2, sources, samples) == {"DRUMS/01_KICKS/a/k1.wav": 1.8}
    assert song_kits.scores([a, a], ["kick"] * 2, sources, samples, hub=hub) == {"DRUMS/01_KICKS/a/ka.wav": 0.85}
    # --vary: the same for other categories, over the hits that can fill them (here bass hits)
    render, db = _render(tmp_path / "v", [("TONAL/10_SUB/a/b1.wav", "P1"), ("TONAL/10_SUB/a/b2.wav", "P1"),
                                          ("DRUMS/01_KICKS/a/k1.wav", "P1")])
    vs = kits.render_samples(render, library.samples(db))[0]
    vsrc = song_kits.sources(tmp_path / "v" / "master")
    bass = [("/lib/P1/x/b1.wav", 0.8), ("/lib/P1/x/b2.wav", 0.6)]
    kick = [("/lib/P1/x/k1.wav", 0.9)]
    assert song_kits.hub_penalty([bass, bass, kick], ["bass", "bass", "kick"], vsrc, vs) == {
        "DRUMS/01_KICKS/a/k1.wav": 0.9}                                       # kicks only by default
    assert song_kits.hub_penalty([bass, bass, kick], ["bass", "bass", "kick"], vsrc, vs, ("KICKS", "SUB")) == {
        "DRUMS/01_KICKS/a/k1.wav": 0.9, "TONAL/10_SUB/a/b1.wav": 0.8, "TONAL/10_SUB/a/b2.wav": 0.6}
    # a sound the main vote ranked, even below zero, still comes before one only the fill step found
    picks = song_kits.pick("A", samples, {"DRUMS/01_KICKS/a/kb.wav": -0.2}, 1, {"DRUMS/01_KICKS/a/ka.wav": 0.5})
    assert [Path(p.sample.rel).name for p in picks if p.role == "KICK"] == ["kb.wav", "ka.wav"]


def test_cli_builds_several_kits_together_from_a_kits_file(tmp_path, monkeypatch, capsys):
    names = ("k1", "ka", "kb")
    render, db = _render(tmp_path, [(f"DRUMS/01_KICKS/a/{k}.wav", "P1") for k in names])
    for k in names:
        _sound(render / f"DRUMS/01_KICKS/a/{k}.wav", KICK, 0.4)
    make_wav(tmp_path / "songs" / "one.wav"), make_wav(tmp_path / "songs" / "two.wav")
    monkeypatch.setattr(song_kits, "stems_for", lambda song, cache, model, runner: {
        "drums": _sound(cache / song.stem / "stems" / "drums.wav", KICK, 0.6)})
    monkeypatch.setattr(song_kits, "essentia_onsets", lambda wav: [0.0])
    monkeypatch.setattr(song_kits, "check_fourier", lambda cfg: None)
    monkeypatch.setattr(song_kits, "fourier_search", lambda cfg: lambda hits, top: [
        [("/lib/P1/x/k1.wav", 0.9), ("/lib/P1/x/" + ("ka" if "/one/" in str(h) else "kb") + ".wav", 0.85)]
        for h in hits])
    spec = tmp_path / "kits.toml"
    spec.write_text(f'A = ["{tmp_path / "songs" / "one.wav"}"]\nB = ["{tmp_path / "songs" / "two.wav"}"]\n')
    out = tmp_path / "kits"
    args = ["--work-dir", str(tmp_path / "work"), "export", "song-kits", "--kits", str(spec), "--render",
            str(render), "--db", str(db), "--out", str(out), "--choices", "1"]
    assert cli.main([*args, "--dry-run"]) == 0 and "(2 kits)" in capsys.readouterr().out
    assert cli.main([*args, "--vary", "SUB", "--dry-run"]) == 0
    single = ["--work-dir", str(tmp_path / "work"), "export", "song-kits", str(tmp_path / "songs"), "--name", "A",
              "--vary", "SUB", *args[6:], "--dry-run"]
    assert cli.main(single) == 2 and "give it with --kits" in capsys.readouterr().err
    assert cli.main(args) == 0
    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.wav"))
    assert "ARTISTS/A/01 KICK ka.wav" in files and "ARTISTS/B/01 KICK kb.wav" in files   # not k1 twice
    assert (out / "kits.csv").read_text().count("\nA,") == 16
    for bad, why in (([str(tmp_path / "songs"), "--name", "C"], "not both"), ([], None)):
        cmd = [*args[:4], *bad, *args[4:]] if bad else [x for x in args if x not in ("--kits", str(spec))]
        assert cli.main([*cmd[:-4], "--out", str(tmp_path / "z"), "--choices", "1"]) == 2
        assert (why or "--name, or --kits") in capsys.readouterr().err
    for text, why in (('A = "one.wav"\n', "not: A"),
                      ('Henzo = ["a.wav"]\nhenzo = ["b.wav"]\n', "would be one folder"),  # one folder on a Mac
                      ('A = ["a.wav"]\n"A " = ["b.wav"]\n', "would be one folder"),
                      ('"A/B" = ["a.wav"]\n', "kit 'A/B'")):
        spec.write_text(text)
        assert cli.main([*args[:-4], "--out", str(tmp_path / "z"), "--choices", "1"]) == 2
        assert why in capsys.readouterr().err


def _cli_setup(tmp_path, monkeypatch, found):
    render, db = _render(tmp_path, [("DRUMS/01_KICKS/a/k1.wav", "P1")])
    make_wav(tmp_path / "songs" / "one.wav")
    monkeypatch.setattr(song_kits, "stems_for", lambda song, cache, model, runner: {
        "drums": make_wav(cache / "s" / "stems" / "drums.wav", level=1000, frames=48000)})
    monkeypatch.setattr(song_kits, "essentia_onsets", lambda wav: [0.0])
    monkeypatch.setattr(song_kits, "check_fourier", lambda cfg: None)
    monkeypatch.setattr(song_kits, "fourier_search", lambda cfg: lambda hits, top: [found for _ in hits])
    return ["export", "song-kits", str(tmp_path / "songs"), "--name", "X", "--render", str(render),
            "--db", str(db), "--out", str(tmp_path / "kits")]


def test_cli_refuses_a_song_cache_inside_a_library_or_stems_folder(tmp_path, monkeypatch, capsys):
    args = _cli_setup(tmp_path, monkeypatch, [("/lib/P1/x/k1.wav", 0.9)])
    man = tmp_path / "master" / "manifest.json"
    m = json.loads(man.read_text())
    m["src_roots"] = [str(tmp_path / "lib")]
    man.write_text(json.dumps(m))
    # the work folder inside a library source: the next organize would take the stems in
    assert cli.main(["--work-dir", str(tmp_path / "lib" / "work"), *args]) == 2
    assert "must not contain each other" in capsys.readouterr().err
    conf = tmp_path / "c.toml"
    conf.write_text(f'[ingest]\nstems_dir = "{tmp_path / "work"}"\n')
    assert cli.main(["--config", str(conf), "--work-dir", str(tmp_path / "work"), *args]) == 2
    assert "must not contain each other" in capsys.readouterr().err
    assert not (tmp_path / "kits").exists() and not (tmp_path / "lib").exists() and not (tmp_path / "work").exists()
    # the same folder by another name: a symlink here; on a Mac, also case or accent forms
    (tmp_path / "real").mkdir()
    os.symlink(tmp_path / "real", tmp_path / "link")
    m["src_roots"] = [str(tmp_path / "real")]
    man.write_text(json.dumps(m))
    assert cli.main(["--work-dir", str(tmp_path / "link" / "work"), *args]) == 2
    assert "must not contain each other" in capsys.readouterr().err


def test_cli_says_why_when_no_match_is_in_the_render(tmp_path, monkeypatch, capsys):
    args = _cli_setup(tmp_path, monkeypatch, [("/Volumes/lib/P1/x/k1.wav", 0.9)])   # a path the manifest doesn't use
    assert cli.main(["--work-dir", str(tmp_path / "work"), *args]) == 2
    got = capsys.readouterr()
    assert "1 library sounds matched; 0 are in the master" in got.out
    assert "differ from the master's manifest.json" in got.err and not (tmp_path / "kits").exists()


def test_cli_stops_when_fourier_finds_nothing(tmp_path, monkeypatch, capsys):
    args = _cli_setup(tmp_path, monkeypatch, [])
    assert cli.main(["--work-dir", str(tmp_path / "work"), *args]) == 2
    assert "CLAP index" in capsys.readouterr().err and not (tmp_path / "kits").exists()


def test_cli_checks_fourier_before_splitting_any_song(tmp_path, monkeypatch, capsys):
    args = _cli_setup(tmp_path, monkeypatch, [])

    def no_fourier(cfg):
        raise RuntimeError("this Fourier has no `search --json` (patch 0015)")
    split = []
    monkeypatch.setattr(song_kits, "check_fourier", no_fourier)
    monkeypatch.setattr(song_kits, "stems_for", lambda *a, **kw: split.append(a))
    for dry in ([], ["--dry-run"]):
        assert cli.main(["--work-dir", str(tmp_path / "work"), *args, *dry]) == 2
        assert "patch 0015" in capsys.readouterr().err and not split
