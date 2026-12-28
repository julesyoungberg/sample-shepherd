"""`export stems-layout`: STEMS/ by kind of sound, no BPM folders."""
import shutil
from collections import Counter

import pytest

from conftest import make_wav
from sample_shepherd.export import stems_layout as sl

LIB = "/lib"


def _loop(stem, cat="PHRASES", family="lead-120-135bpm-swelling", n=1):
    track = "Unsorted/Artist - Song [120 Am]"
    name = f"Artist - Song {stem} 120 Am 4bar {n:02d}"
    return sl.Loop(f"{track}/loops/{stem}/{name}.wav", cat, family, f"LOOPS/09_PHRASES/{family}/{name}.wav")


def _search(sims, crowd=()):
    """A fake CLAP search: sims maps kind -> {library-relative src: sim}. Every loop in
    `crowd` scores 0.30 on every kind, so the loops under test stand out (or don't) from it."""
    texts = {**{t: k for k, t in sl.DRUM_PROMPTS.items()}, **{t: k for k, t in sl.OTHER_PROMPTS.items()}}

    def search(text, top):
        kind = texts[text]
        got = {**{lp.src: 0.30 + 0.01 * (i % 3) for i, lp in enumerate(crowd)}, **sims.get(kind, {})}
        return [(f"{LIB}/{src}", s) for src, s in got.items()]
    return search


def _crowd(stem, n=12):
    return [_loop(stem, family="crowd", n=100 + i) for i in range(n)]


def test_the_stem_decides_first_and_fouriers_category_never_does():
    # Fourier files loops by name too: "Crash No Crash" made CYMBALS, vocal loops go to VOX
    loops = [_loop("bass", cat="BASS"), _loop("vocals", cat="VOX"), _loop("guitar"),
             _loop("piano", cat="CYMBALS", family="crash-noisy-long-tail"),
             _loop("other", cat="CYMBALS", n=2), _loop("drums", cat="CYMBALS", n=3)]
    crowd = _crowd("other") + _crowd("drums")
    sims = {"strings": {loops[4].src: 0.6}, "breaks": {loops[5].src: 0.6}}
    got, _ = sl.kinds(loops + crowd, sl.Path(LIB), _search(sims, crowd))
    assert [got[lp.src] for lp in loops] == ["bass", "vocals", "guitar", "keys", "strings", "breaks"]


def test_real_fx_still_win_their_folder():
    lp, crowd = _loop("other", cat="FX"), _crowd("other")
    got, _ = sl.kinds([lp] + crowd, sl.Path(LIB), _search({"fx": {lp.src: 0.6}, "synths": {lp.src: 0.33}}, crowd))
    assert got[lp.src] == "fx"


def test_clap_paths_that_never_match_the_library_are_an_error_not_a_silent_other():
    lp = _loop("other")
    with pytest.raises(RuntimeError, match="no score"):
        sl.kinds([lp], sl.Path("/elsewhere"), _search({"keys": {lp.src: 0.9}}))


def test_clap_sorts_by_how_far_a_loop_stands_out_and_only_when_one_kind_clearly_wins():
    sax, organ, unsure, plain = (_loop("other", n=i) for i in range(1, 5))
    tops = _loop("drums", "DRUMLOOPS", n=5)
    crowd = _crowd("other") + _crowd("drums")
    # unsure stands out as much for horns as for keys; tops scores lower than breaks in raw
    # likeness, but stands out far more from the drum crowd
    sims = {"horns": {sax.src: 0.60, organ.src: 0.31, unsure.src: 0.50},
            "keys": {sax.src: 0.31, organ.src: 0.60, unsure.src: 0.50},
            "synths": {plain.src: 0.31}, "tops": {tops.src: 0.45}, "breaks": {tops.src: 0.31}}
    loops = [sax, organ, unsure, plain, tops]
    got, unscored = sl.kinds(loops + crowd, sl.Path(LIB), _search(sims, crowd))
    assert unscored == 0
    assert [got[lp.src] for lp in loops] == ["horns", "keys", "other", "other", "tops"]


def test_scores_that_are_only_noise_send_every_loop_to_the_fallback():
    import random
    rnd = random.Random(1)
    loops = [_loop("other", n=i) for i in range(60)] + [_loop("drums", "DRUMLOOPS", n=100 + i) for i in range(60)]
    sims = {k: {lp.src: 0.30 + rnd.uniform(-0.03, 0.03) for lp in loops}
            for k in {**sl.DRUM_PROMPTS, **sl.OTHER_PROMPTS}}
    got, _ = sl.kinds(loops, sl.Path(LIB), _search(sims))
    assert Counter(got.values()) == {"other": 60, "breaks": 60}


def test_drum_loops_default_to_breaks():
    lp = _loop("drums", "DRUMLOOPS")
    crowd = _crowd("other")
    got, unscored = sl.kinds([lp] + crowd, sl.Path(LIB), _search({}, crowd))
    assert got[lp.src] == "breaks" and unscored == 1


def test_no_bpm_folders_and_big_folders_split_a_to_z_with_no_more_than_a_folder_holds():
    small = [_loop("bass", family="bass-120-130bpm-swelling", n=i) for i in range(3)]
    big = [_loop("other", family="lead-120-135bpm-crash-tonal", n=i) for i in range(sl.FOLDER_MAX + 10)]
    kind = {**{lp.src: "bass" for lp in small}, **{lp.src: "synths" for lp in big}}
    placed = sl.place(small + big, kind)
    folders = Counter(p.rel.rsplit("/", 1)[0] for p in placed)
    assert folders == {"STEMS/BASS": 3, "STEMS/SYNTHS/01_Art-Art": 30, "STEMS/SYNTHS/02_Art-Art": 30}
    assert not any("bpm" in f or "crash" in f for f in folders)     # Fourier's folder words aren't used


def test_big_folders_split_at_fixed_brightness_cut_offs_and_stay_put_as_loops_are_added():
    cuts = sl.BRIGHTNESS_CUTS["keys"]
    names = [f"L{i:03d}.wav" for i in range(sl.FOLDER_MAX + 20)]
    bright = {n: 100 + (i * 97) % 5000 for i, n in enumerate(names)}
    sub = sl.split(names, bright, "keys")
    assert {v.split("/")[0] for v in sub.values()} == set(sl.BRIGHTNESS_WORDS[len(cuts) + 1])
    assert all(sub[n].startswith("deep") for n in names if bright[n] < cuts[0])
    more = names + [f"M{i:03d}.wav" for i in range(10)]     # its part stays under FOLDER_MAX
    bright.update({n: 2000 for n in more[len(names):]})
    assert {n: sl.split(more, bright, "keys")[n] for n in names} == sub          # old loops stay put
    assert sl.split(names[:3], bright, "keys") == {n: "" for n in names[:3]}
    assert sl.split(names, bright, "no-such-kind") == sl.split_az(names)         # no cut-offs: A to Z
    assert sl.split(names, None, "keys") == sl.split_az(names)


def test_a_part_still_too_big_splits_a_to_z_inside():
    names = [f"L{i:03d}.wav" for i in range(sl.FOLDER_MAX * 2)]
    sub = sl.split(names, {n: 0 for n in names}, "keys")       # all in the darkest part
    assert all(v.startswith("deep/") for v in sub.values()) and len(set(sub.values())) == 2


def test_brightness_is_higher_for_a_buzzier_wave(tmp_path):
    import math
    import wave
    def tone(path, hz):
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(8000)
            w.writeframes(b"".join(int(8000 * math.sin(2 * math.pi * hz * i / 8000)).to_bytes(2, "little", signed=True) * 2
                                   for i in range(8000)))
        return path
    low, high = sl.brightness(tone(tmp_path / "low.wav", 100)), sl.brightness(tone(tmp_path / "high.wav", 2000))
    assert 150 < low < 250 and 3500 < high < 4500 and high > low


def test_vocals_split_a_to_z_too(tmp_path):
    files = [make_wav(tmp_path / f"stems/G/T{i:03d} - S [90 Dm]/loops/vocals/T{i:03d} - S vocals 90 Dm 4bar 01.wav")
             for i in range(sl.FOLDER_MAX + 1)]
    rels = sl.vocal_rels(files)
    assert {r.rsplit("/", 1)[0] for r in rels} == {"STEMS/VOCALS/01_T00-T02", "STEMS/VOCALS/02_T02-T05"}
    # Fourier's own vocal loops split with them, so VOCALS holds no loose files beside its parts
    fourier = _loop("vocals", cat="VOX")
    placed = sl.place([fourier], {fourier.src: "vocals"}, {"vocals": sl.vocal_names(files)})
    assert placed[0].rel.count("/") == 3


def test_write_copies_from_the_render_and_never_into_a_used_folder(tmp_path):
    lp = _loop("bass")
    make_wav(tmp_path / "render" / lp.render)
    placed = sl.place([lp], {lp.src: "bass"})
    sl.write(placed, tmp_path / "render", tmp_path / "out")
    assert (tmp_path / "out" / "STEMS/BASS" / sl.Path(lp.render).name).is_file()
    assert "STEMS/BASS/" in (tmp_path / "out" / "stems.csv").read_text()
    with pytest.raises(ValueError, match="isn't empty"):
        sl.write(placed, tmp_path / "render", tmp_path / "out")


def test_paths_the_device_would_store_alike_are_refused(tmp_path):
    a, b = _loop("bass", n=1), _loop("bass", n=1)
    b.render = b.render.replace("Artist", "Arti\u0301st")      # decomposed accent: stored as "Artist"
    with pytest.raises(ValueError, match="share a path"):
        sl.check_paths(sl.place([a, b], {a.src: "bass", b.src: "bass"}), [])


def test_paths_that_differ_only_in_case_are_refused_before_anything_is_copied(tmp_path):
    a, b = _loop("bass", n=1), _loop("bass", n=1)
    b.render = b.render.replace("Artist", "ARTIST")
    with pytest.raises(ValueError, match="share a path"):
        sl.check_paths(sl.place([a, b], {a.src: "bass", b.src: "bass"}), [])
    assert not (tmp_path / "out").exists()


def test_out_inside_the_render_master_or_stems_is_refused(tmp_path):
    from sample_shepherd import cli
    stems, render, master = tmp_path / "stems", tmp_path / "render", tmp_path / "master"
    for d in (stems, render, master):
        d.mkdir()
    (master / "manifest.json").write_text('{"categories": {}}')
    cfg = tmp_path / "c.toml"
    cfg.write_text(f'work_dir = "{tmp_path}"\n[ingest]\nstems_dir = "{stems}"\n')
    for out in (render / "x", master / "x", stems / "x"):
        assert cli.main(["--config", str(cfg), "export", "stems-layout", str(render), "--master", str(master),
                         "--out", str(out)]) != 0
        assert not out.exists()


def test_loops_skips_slice_copies_and_reports_missing(tmp_path):
    render = tmp_path / "render"
    make_wav(render / "LOOPS/08_DRUMLOOPS/x/a.wav")
    make_wav(render / "LOOPS/00_SLICE/x/a.wav")       # the same loop, copied for slicing
    manifest = {"categories": {"DRUMLOOPS": {"entries": [
        {"src": "t/loops/drums/a.wav", "out": "x/a.wav", "family": "x"},
        {"src": "t/loops/drums/b.wav", "out": "x/b.wav", "family": "x"}]}}}
    got, missing = sl.loops(manifest, render)
    assert [lp.render for lp in got] == ["LOOPS/08_DRUMLOOPS/x/a.wav"] and missing == 1


def test_vocal_loops_are_the_loudest_not_neighbours_and_skip_picked_ones(tmp_path):
    folder = tmp_path / "stems/Unsorted/A - B [120 Am]/loops/vocals"
    levels = {1: 100, 2: 9000, 3: 8000, 4: 5000, 5: 7000}
    for i, lvl in levels.items():
        make_wav(folder / f"A - B vocals 120 Am 4bar {i:02d}.wav", level=lvl)
    make_wav(folder / "A - B vocals 120 Am 8bar 01.wav", level=20000)    # 8-bar: not taken
    got = sl.vocal_loops(tmp_path / "stems", 2)
    assert [p.name[-6:-4] for p in got] == ["02", "05"]      # 03 is next to 02
    skip = {f"Unsorted/A - B [120 Am]/loops/vocals/A - B vocals 120 Am 4bar 02.wav"}
    assert [p.name[-6:-4] for p in sl.vocal_loops(tmp_path / "stems", 2, skip)] == ["03", "05"]


def test_vocal_names_keep_their_tags_and_land_in_vocals(tmp_path):
    src = make_wav(tmp_path / "stems/G/A very long artist name - A very long song title [120 Am]/loops/vocals/"
                   "A very long artist name - A very long song title vocals 120 Am 4bar 07.wav")
    done = sl.write_vocals([src], tmp_path / "stems", tmp_path / "out", convert=shutil.copy)
    rel = done[0][0]
    assert rel.startswith("STEMS/VOCALS/") and rel.endswith("~vocals_120_Am_4bar_07.wav") and " " not in rel
    assert len(rel.rsplit("/", 1)[1]) <= sl.NAME_MAX + 4


def test_vocal_names_of_tracks_that_start_the_same_never_clash(tmp_path):
    # Marcus Fjellström's "Library Music - 07 ..." and "- 13 ...": same start, same tags
    def files_under(root):
        return [make_wav(root / f"G/Marcus Fjellström - Library Music - {n} [90 Dm]/loops/vocals/"
                         f"Marcus Fjellström - Library Music - {n} vocals 90 Dm 4bar 01.wav") for n in ("07 LM-107", "13 LM-113")]
    files = files_under(tmp_path / "stems")
    rels = sl.vocal_rels(files)
    assert sl.vocal_rels(files_under(tmp_path / "moved" / "stems")) == rels       # the library can move
    assert len({r.lower() for r in rels}) == 2 and all(r.endswith("~vocals_90_Dm_4bar_01.wav") for r in rels)
    assert all(len(r.rsplit("/", 1)[1]) <= sl.NAME_MAX + 4 for r in rels)
    sl.check_paths([], files)
