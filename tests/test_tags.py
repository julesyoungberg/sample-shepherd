"""Tags in the library index: from a Fourier master's manifest and a genres file."""
import json
from pathlib import Path

import pytest

from conftest import make_wav
from sample_shepherd import cli
from sample_shepherd.organize import library, tags

GENRES = '[genres.UKG]\nkeywords = ["garage"]\n\n[genres.LEFTFIELD]\nkeywords = []\n\n[packs]\n"Artist Pack" = ["LEFTFIELD"]\n'


def make_master(path, entries):
    """A master with a WAV per entry: (category, out, pack, labels, family)."""
    cats = {}
    for cat, out, pack, labels, family in entries:
        make_wav(path / cat / out)
        cats.setdefault(cat, {"entries": []})["entries"].append(
            {"src": f"{pack}/x/{Path(out).name}", "out": out, "labels": labels, "family": family,
             "ableton": ["Kick"] if cat == "KICKS" else []})
    (path / "manifest.json").write_text(json.dumps({"src_roots": ["/lib"], "categories": cats}))
    return path


def test_genre_comes_from_pack_keywords_at_a_word_start_or_the_pack_list():
    g = tags.Genres({"UKG": ["garage"], "BREAKS": ["amen"]}, {"Artist Pack": ["UKG"]})
    assert g.of("UK Garage") == {"UKG"}
    assert g.of("AtmosphericGarage") == {"UKG"}        # a capital starts a word
    assert g.of("Amen Breaks Compilation") == {"BREAKS"}
    assert g.of("Flamenco Essentials") == set()        # "amen" inside a word isn't a match
    assert g.of("Artist Pack") == {"UKG"}


@pytest.mark.parametrize("text, error", [
    ('[genres.UKG]\nkeywords = ["garage"]\n[packs]\n"P" = ["UGK"]\n', "did you mean 'UKG'"),
    ('[genre.UKG]\nkeywords = []\n', r"unknown section \[genre\]"),
    ('[genres."A/B"]\nkeywords = []\n', "no '/'"),
])
def test_bad_genres_files_are_errors(tmp_path, text, error):
    (tmp_path / "g.toml").write_text(text)
    with pytest.raises(ValueError, match=error):
        tags.load_genres(tmp_path / "g.toml")


def test_example_genres_file_loads():
    tags.load_genres(Path(__file__).resolve().parents[1] / "examples" / "genres.toml")


def test_index_tags_a_master_and_ls_filters_by_tag(tmp_path, capsys):
    master = make_master(tmp_path / "master", [
        ("KICKS", "clicky-long-tail-3/k1.wav", "UK Garage", ["class.oneshot"], "clicky-long-tail-3"),
        ("SNARES", "dark/s1.wav", "Artist Pack", ["class.loop"], "dark"),
    ])
    (tmp_path / "g.toml").write_text(GENRES)
    db = tmp_path / "lib.sqlite"
    assert cli.main(["library", "index", str(master), "--db", str(db), "--genres", str(tmp_path / "g.toml")]) == 0
    assert "2 tagged" in capsys.readouterr().out
    rows = {r["path"]: r["tags"] for r in library.samples(db)}
    assert rows["KICKS/clicky-long-tail-3/k1.wav"] == [
        "ableton:kick", "genre:UKG", "kind:oneshot", "pack:UK Garage", "sound:clicky", "sound:long-tail"]
    assert rows["SNARES/dark/s1.wav"] == ["genre:LEFTFIELD", "kind:loop", "pack:Artist Pack", "sound:dark"]
    assert cli.main(["library", "ls", "--db", str(db), "--tag", "ukg", "--tag", "kind:oneshot"]) == 0
    out = capsys.readouterr().out
    assert "k1.wav" in out and "s1.wav" not in out


def test_genres_need_a_master(tmp_path, capsys):
    make_wav(tmp_path / "lib" / "a.wav")
    (tmp_path / "g.toml").write_text(GENRES)
    code = cli.main(["library", "index", str(tmp_path / "lib"), "--db", str(tmp_path / "i.sqlite"),
                     "--genres", str(tmp_path / "g.toml")])
    assert code == 2 and "no manifest.json" in capsys.readouterr().err


def test_reindexing_without_genres_keeps_genre_tags_and_a_misspelled_pack_is_warned(tmp_path, capsys):
    """The app's Index button runs `library index` without --genres; that mustn't wipe genres."""
    master = make_master(tmp_path / "master", [("KICKS", "f/k1.wav", "UK Garage", [], "f")])
    (tmp_path / "g.toml").write_text(GENRES.replace('"Artist Pack"', '"Artst Pack"'))
    db = tmp_path / "lib.sqlite"
    assert cli.main(["library", "index", str(master), "--db", str(db), "--genres", str(tmp_path / "g.toml")]) == 0
    assert "[packs] 'Artst Pack' isn't a pack" in capsys.readouterr().err
    assert cli.main(["library", "index", str(master), "--db", str(db)]) == 0
    assert [r["tags"] for r in library.samples(db)] == [["ableton:kick", "genre:UKG", "pack:UK Garage", "sound:f"]]
