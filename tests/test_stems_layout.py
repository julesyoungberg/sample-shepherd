"""`export stems-layout`: STEMS/ by kind of sound, no BPM folders."""
import shutil

import pytest

from conftest import make_wav
from sample_shepherd.export import stems_layout as sl

LIB = "/lib"


def _loop(stem, cat="PHRASES", family="lead-120-135bpm-swelling", n=1):
    track = "Unsorted/Artist - Song [120 Am]"
    name = f"Artist - Song {stem} 120 Am 4bar {n:02d}"
    return sl.Loop(f"{track}/loops/{stem}/{name}.wav", cat, family, f"LOOPS/09_PHRASES/{family}/{name}.wav")


def _search(sims):
    """A fake CLAP search: sims maps kind -> {library-relative src: sim}."""
    texts = {**{t: k for k, t in sl.DRUM_PROMPTS.items()}, **{t: k for k, t in sl.OTHER_PROMPTS.items()}}
    return lambda text, top: [(f"{LIB}/{src}", s) for src, s in sims.get(texts[text], {}).items()]


def test_the_stem_decides_first_and_fouriers_category_never_does():
    # Fourier files loops by name too: "Crash No Crash" made CYMBALS, vocal loops go to VOX
    loops = [_loop("bass", cat="BASS"), _loop("vocals", cat="VOX"), _loop("guitar"),
             _loop("piano", cat="CYMBALS", family="crash-noisy-long-tail"),
             _loop("other", cat="CYMBALS", n=2), _loop("drums", cat="CYMBALS", n=3)]
    sims = {"strings": {loops[4].src: 0.6}, "breaks": {loops[5].src: 0.6}}
    got, _ = sl.kinds(loops, sl.Path(LIB), _search(sims))
    assert [got[lp.src] for lp in loops] == ["bass", "vocals", "guitar", "keys", "strings", "breaks"]


def test_real_fx_still_win_their_folder():
    lp = _loop("other", cat="FX")
    got, _ = sl.kinds([lp], sl.Path(LIB), _search({"fx": {lp.src: 0.6}, "synths": {lp.src: 0.4}}))
    assert got[lp.src] == "fx"


def test_clap_paths_that_never_match_the_library_are_an_error_not_a_silent_other():
    lp = _loop("other")
    with pytest.raises(RuntimeError, match="no score"):
        sl.kinds([lp], sl.Path("/elsewhere"), _search({"keys": {lp.src: 0.9}}))


def test_clap_sorts_other_and_drums_only_when_one_kind_clearly_wins():
    sax, unsure, quiet, tops = _loop("other", n=1), _loop("other", n=2), _loop("other", n=3), _loop("drums", "DRUMLOOPS", n=4)
    sims = {"horns": {sax.src: 0.60, unsure.src: 0.50}, "keys": {sax.src: 0.40, unsure.src: 0.495},
            "synths": {quiet.src: sl.MIN_SIM - 0.01}, "tops": {tops.src: 0.5}, "breaks": {tops.src: 0.3}}
    got, unscored = sl.kinds([sax, unsure, quiet, tops], sl.Path(LIB), _search(sims))
    assert unscored == 0
    assert [got[lp.src] for lp in (sax, unsure, quiet, tops)] == ["horns", "other", "other", "tops"]


def test_drum_loops_default_to_breaks():
    lp = _loop("drums", "DRUMLOOPS")
    other = _loop("other", n=2)
    got, unscored = sl.kinds([lp, other], sl.Path(LIB), _search({"keys": {other.src: 0.5}}))
    assert got[lp.src] == "breaks" and unscored == 1


@pytest.mark.parametrize("family,want", [("lead-120-135bpm-swelling", "swelling"), ("075-080bpm", ""),
                                         ("bass-140-180bpm-rolling-sub-bassline", "rolling-sub-bassline"),
                                         ("124bpm-tops-clean", "clean")])
def test_character_drops_role_and_bpm(family, want):
    assert sl.character(family) == want


def test_no_bpm_folders_and_big_folders_split_by_character():
    small = [_loop("bass", family="bass-120-130bpm-swelling", n=i) for i in range(3)]
    big = [_loop("other", family=f, n=i) for i, f in
           enumerate(["lead-120-135bpm-swelling"] * (sl.SPLIT_OVER - 2) + ["lead-090-120bpm-dark"] * 3)]
    kind = {**{lp.src: "bass" for lp in small}, **{lp.src: "synths" for lp in big}}
    placed = sl.place(small + big, kind)
    folders = {p.rel.rsplit("/", 1)[0] for p in placed}
    assert folders == {"STEMS/BASS", "STEMS/SYNTHS/swelling", "STEMS/SYNTHS/mixed"}   # dark: under MIN_GROUP
    assert not any("bpm" in f for f in folders)


def test_write_copies_from_the_render_and_never_into_a_used_folder(tmp_path):
    lp = _loop("bass")
    make_wav(tmp_path / "render" / lp.render)
    placed = sl.place([lp], {lp.src: "bass"})
    sl.write(placed, tmp_path / "render", tmp_path / "out")
    assert (tmp_path / "out" / "STEMS/BASS" / sl.Path(lp.render).name).is_file()
    assert "STEMS/BASS/" in (tmp_path / "out" / "stems.csv").read_text()
    with pytest.raises(ValueError, match="isn't empty"):
        sl.write(placed, tmp_path / "render", tmp_path / "out")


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
    assert rel.startswith("STEMS/VOCALS/") and rel.endswith("4bar_07.wav") and " " not in rel
    assert len(rel.rsplit("/", 1)[1]) <= sl.NAME_MAX + 4
