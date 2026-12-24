"""`export kits`: genre kits picked from a render by the genre of each sample's pack."""
import json
from pathlib import Path

import pytest

from conftest import make_wav
from sample_shepherd import cli
from sample_shepherd.export import kits

GENRES = """
[genres.UKG]
keywords = ["garage", "amen"]

[genres.LEFTFIELD]
keywords = []

[packs]
"Artist Pack" = ["LEFTFIELD"]
"""


def _library(tmp_path, files):
    """A render and its master: files are (render path, pack, labels)."""
    render, entries = tmp_path / "render", {}
    for rel, pack, labels in files:
        make_wav(render / rel)
        cat = kits.category_of(rel)
        entries.setdefault(cat, []).append({"src": f"{pack}/x/{Path(rel).name}", "out": f"fam/{Path(rel).name}",
                                            "labels": labels})
    master = tmp_path / "master"
    master.mkdir()
    (master / "manifest.json").write_text(json.dumps(
        {"src_roots": ["/lib"], "categories": {c: {"entries": e} for c, e in entries.items()}}))
    genres = tmp_path / "genres.toml"
    genres.write_text(GENRES)
    return render, master, genres


def test_genre_comes_from_pack_keywords_at_a_word_start_or_the_pack_list():
    g = kits.Genres({"UKG": ["garage"], "BREAKS": ["amen"]}, {"Artist Pack": ["UKG"]})
    assert g.of("UK Garage") == {"UKG"}
    assert g.of("AtmosphericGarage") == {"UKG"}        # a capital starts a word
    assert g.of("Amen Breaks Compilation") == {"BREAKS"}
    assert g.of("Flamenco Essentials") == set()        # "amen" inside a word isn't a match
    assert g.of("Artist Pack") == {"UKG"}


def test_kits_take_one_shots_of_each_role_from_the_genres_packs_spread_over_packs(tmp_path):
    render, master, _ = _library(tmp_path, [
        ("DRUMS/01_KICKS/a/k1.wav", "UK Garage", ["class.oneshot"]),
        ("DRUMS/01_KICKS/a/k2.wav", "UK Garage", ["class.oneshot"]),
        ("DRUMS/01_KICKS/a/k3.wav", "Dark Garage", ["class.oneshot"]),
        ("DRUMS/01_KICKS/a/kloop.wav", "Dark Garage", ["class.loop"]),
        ("DRUMS/01_KICKS/a/k4.wav", "Techno Pack", ["class.oneshot"]),
        ("DRUMS/04_HATS/closed-x/h1.wav", "UK Garage", []),
        ("DRUMS/04_HATS/open-x/h2.wav", "Artist Pack", []),
    ])
    man = json.loads((master / "manifest.json").read_text())
    samples, unmatched = kits.render_samples(render, man)
    picks = kits.pick(samples, kits.load_genres(tmp_path / "genres.toml"))
    assert unmatched == 0 and len(picks) == 2 * 16
    ukg = {(p.slot, p.role): p.sample and Path(p.sample.rel).name for p in picks if p.genre == "UKG"}
    # one kick from each garage pack: never the loop, never the techno pack's
    assert {ukg[(1, "KICK")], ukg[(2, "KICK")]} in ({"k1.wav", "k3.wav"}, {"k2.wav", "k3.wav"})
    assert ukg[(6, "HAT CL")] == "h1.wav" and ukg[(7, "HAT OP")] is None
    left = {p.role: Path(p.sample.rel).name for p in picks if p.genre == "LEFTFIELD" and p.sample}
    assert left == {"HAT OP": "h2.wav"}


def test_cli_dry_run_writes_nothing_and_a_run_copies_named_kits(tmp_path, capsys):
    long = "a_very_long_sample_name_that_goes_past_the_device_limit"
    render, master, genres = _library(tmp_path, [
        (f"DRUMS/01_KICKS/a/{long}.wav", "UK Garage", []),
        ("DRUMS/02_SNARES/a/s1.wav", "Dark Garage", []),
    ])
    out = tmp_path / "kits"
    args = ["export", "kits", str(render), "--master", str(master), "--genres", str(genres), "--out", str(out)]
    assert cli.main([*args, "--dry-run"]) == 0
    assert not out.exists() and "would copy 2 files" in capsys.readouterr().out
    assert cli.main(args) == 0
    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.wav"))
    assert files == [f"GENRES/UKG/{('01 KICK ' + long)[:32]}.wav", "GENRES/UKG/03 SNARE s1.wav"]
    assert (out / "kits.csv").read_text().count("\n") == 1 + 2 * 16
    for again in (args, [*args, "--dry-run"]):     # never written over, and a dry run says so
        assert cli.main(again) == 2 and "isn't empty" in capsys.readouterr().err


@pytest.mark.parametrize("text, error", [
    ('[genres.UKG]\nkeywords = ["garage"]\n[packs]\n"P" = ["UGK"]\n', "did you mean 'UKG'"),
    ('[genre.UKG]\nkeywords = []\n', "unknown section [genre]"),
    ('[genres."A/B"]\nkeywords = []\n', "no '/'"),
])
def test_bad_genres_files_are_errors(tmp_path, text, error):
    (tmp_path / "g.toml").write_text(text)
    with pytest.raises(ValueError, match=error.replace("[", r"\[").replace("(", r"\(")):
        kits.load_genres(tmp_path / "g.toml")


@pytest.mark.parametrize("inside", ["render", "master"])
def test_out_inside_the_render_or_master_is_refused(tmp_path, capsys, inside):
    render, master, genres = _library(tmp_path, [("DRUMS/01_KICKS/a/k.wav", "UK Garage", [])])
    out = tmp_path / inside / "kits"
    code = cli.main(["export", "kits", str(render), "--master", str(master / "manifest.json"),
                     "--genres", str(genres), "--out", str(out)])
    assert code == 2 and "only read" in capsys.readouterr().err
    assert not out.exists()


def test_example_genres_file_loads():
    kits.load_genres(Path(__file__).resolve().parents[1] / "examples" / "genres.toml")
