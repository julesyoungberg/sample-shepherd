"""`export kits`: genre kits picked from a render by the genre tags in the library index."""
from pathlib import Path

from conftest import make_wav
from sample_shepherd import cli
from sample_shepherd.export import kits
from sample_shepherd.organize import library
from test_tags import GENRES, make_master

LONG = "a_very_long_sample_name_that_goes_past_the_device_limit"


def _setup(tmp_path, files):
    """An indexed master and its render: files are (render path, pack, labels). The master
    path is the category plus a family folder, as Fourier writes it."""
    entries = []
    for rel, pack, labels in files:
        make_wav(tmp_path / "render" / rel)
        entries.append((kits.category_of(rel), f"fam/{Path(rel).name}", pack, labels, "fam"))
    master = make_master(tmp_path / "master", entries)
    (tmp_path / "g.toml").write_text(GENRES)
    db = tmp_path / "lib.sqlite"
    assert cli.main(["library", "index", str(master), "--db", str(db), "--genres", str(tmp_path / "g.toml")]) == 0
    return tmp_path / "render", db


def test_kits_take_one_shots_of_each_role_from_the_genres_packs_spread_over_packs(tmp_path):
    render, db = _setup(tmp_path, [
        ("DRUMS/01_KICKS/a/k1.wav", "UK Garage", ["class.oneshot"]),
        ("DRUMS/01_KICKS/a/k2.wav", "UK Garage", ["class.oneshot"]),
        ("DRUMS/01_KICKS/a/k3.wav", "Dark Garage", ["class.oneshot"]),
        ("DRUMS/01_KICKS/a/kloop.wav", "Dark Garage", ["class.loop"]),
        ("DRUMS/01_KICKS/a/k4.wav", "Techno Pack", ["class.oneshot"]),
        ("DRUMS/04_HATS/closed-x/h1.wav", "UK Garage", []),
        ("DRUMS/04_HATS/open-x/h2.wav", "Artist Pack", []),
    ])
    samples, unmatched = kits.render_samples(render, library.samples(db))
    picks = kits.pick(samples, choices=1)
    assert unmatched == 0 and kits.genres_of(samples) == ["LEFTFIELD", "UKG"] and len(picks) == 2 * 16
    ukg = {(p.slot, p.role): p.sample and Path(p.sample.rel).name for p in picks if p.genre == "UKG"}
    # one kick from each garage pack: never the loop, never the techno pack's
    assert {ukg[(1, "KICK")], ukg[(2, "KICK")]} in ({"k1.wav", "k3.wav"}, {"k2.wav", "k3.wav"})
    assert ukg[(6, "HAT CL")] == "h1.wav" and ukg[(7, "HAT OP")] is None
    left = {p.role: Path(p.sample.rel).name for p in picks if p.genre == "LEFTFIELD" and p.sample}
    assert left == {"HAT OP": "h2.wav"}


def test_cli_dry_run_writes_nothing_and_a_run_copies_named_choices(tmp_path, capsys):
    render, db = _setup(tmp_path, [
        (f"DRUMS/01_KICKS/a/{LONG}.wav", "UK Garage", []),
        ("DRUMS/01_KICKS/a/k2.wav", "UK Garage", []),
        ("DRUMS/02_SNARES/a/s1.wav", "Dark Garage", []),
    ])
    out = tmp_path / "kits"
    args = ["export", "kits", str(render), "--db", str(db), "--out", str(out), "--choices", "2"]
    assert cli.main([*args, "--dry-run"]) == 0
    assert not out.exists() and "would copy 3 files" in capsys.readouterr().out
    assert cli.main(args) == 0
    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.wav"))
    names = {Path(f).stem for f in files}
    assert {Path(f).parent.as_posix() for f in files} == {"GENRES/UKG"} and len(names) == 3
    assert any(n.startswith("01 KICK a ") for n in names) and any(n.startswith("01 KICK b ") for n in names)
    assert "03 SNARE a s1" in names and all(len(n) <= 32 for n in names)
    assert (out / "kits.csv").read_text().count("\n") == 1 + 16 * 2
    for again in (args, [*args, "--dry-run"]):     # never written over, and a dry run says so
        assert cli.main(again) == 2 and "isn't empty" in capsys.readouterr().err


def test_out_inside_the_render_is_refused_and_untagged_index_is_explained(tmp_path, capsys):
    render, db = _setup(tmp_path, [("DRUMS/01_KICKS/a/k.wav", "UK Garage", [])])
    out = render / "kits"
    assert cli.main(["export", "kits", str(render), "--db", str(db), "--out", str(out)]) == 2
    assert "only read" in capsys.readouterr().err and not out.exists()
    assert cli.main(["library", "index", str(tmp_path / "master"), "--db", str(tmp_path / "plain.sqlite")]) == 0
    assert cli.main(["export", "kits", str(render), "--db", str(tmp_path / "plain.sqlite"),
                     "--out", str(tmp_path / "o")]) == 2
    assert "--genres" in capsys.readouterr().err


def test_a_long_name_is_cut_from_the_middle_so_its_tag_survives():
    s = kits.Sample("LOOPS/a/A_very_long_bass_loop_name_from_some_pack_03_124_Dm.wav", "LOOPS", "p", set(), 1)
    name = Path(kits.Pick("UKG", 12, "BASS", 1, s, 3).name)
    assert name.stem.startswith("12 BASS b A_very") and name.stem.endswith("_124_Dm")
    assert len(name.stem) == 32 and name.suffix == ".wav"
    one_shot = kits.Sample("KICKS/a/Kick_Deep_Rumble_From_A_Long_Pack_Name_03_F#.wav", "KICKS", "p", set(), 1)
    stem = Path(kits.Pick("UKG", 1, "KICK", 0, one_shot, 3).name).stem
    assert stem.endswith("_03_F#") and "__" not in stem and len(stem) <= 32
