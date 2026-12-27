import json
import os
import sqlite3

import pytest

from conftest import make_wav
from sample_shepherd.cli import main
from sample_shepherd.organize import library
from sample_shepherd.util import StopRequested


def rows(db):
    with sqlite3.connect(db) as con:
        con.row_factory = sqlite3.Row
        return {r["path"]: dict(r) for r in con.execute("SELECT * FROM samples")}


def snapshot(root):
    return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in root.rglob("*") if p.is_file()}


def test_index_reads_the_master_and_updates_incrementally(tmp_path):
    master = tmp_path / "master"
    kick = make_wav(master / "DRUMS/01_KICKS/punchy/Kick 1.wav", frames=24000)
    make_wav(master / "PADS/warm/Pad.wav", rate=44100, frames=44100, channels=2)
    hat = make_wav(master / "HATS/Hat.wav")
    (master / "notes.txt").write_text("not audio")
    db = tmp_path / "app" / "library.sqlite"
    before = snapshot(master)

    assert library.index(master, db) == {"added": 3, "updated": 0, "unchanged": 0, "removed": 0, "skipped": 0}
    got = rows(db)
    k = got["DRUMS/01_KICKS/punchy/Kick 1.wav"]
    assert (k["folder"], k["category"], k["duration"], k["sample_rate"], k["channels"]) == \
        ("DRUMS/01_KICKS/punchy", "KICKS", 0.5, 48000, 1)
    assert k["size"] == kick.stat().st_size and len(k["sha256"]) == 64 and k["rating"] is None
    p = got["PADS/warm/Pad.wav"]
    assert (p["category"], p["duration"], p["sample_rate"], p["channels"]) == ("PADS", 1.0, 44100, 2)

    # Unchanged files are skipped by size and mtime; a changed one is read again, a gone one dropped.
    make_wav(kick, frames=48000)
    os.utime(kick, ns=(1, 1))
    hat.unlink()
    assert library.index(master, db) == {"added": 0, "updated": 1, "unchanged": 1, "removed": 1, "skipped": 0}
    got = rows(db)
    assert set(got) == {"DRUMS/01_KICKS/punchy/Kick 1.wav", "PADS/warm/Pad.wav"}
    assert got["DRUMS/01_KICKS/punchy/Kick 1.wav"]["duration"] == 1.0

    del before[hat]
    assert {p: v for p, v in snapshot(master).items() if p != kick} == {p: v for p, v in before.items() if p != kick}


def test_index_skips_unreadable_files_and_indexes_the_rest(tmp_path):
    master = tmp_path / "master"
    make_wav(master / "KICKS/K.wav")
    (master / "KICKS/broken.wav").symlink_to(tmp_path / "nonexistent.wav")
    db = tmp_path / "library.sqlite"
    ch = library.scan(master, db)
    assert [s.split(":")[0] for s in ch.skipped] == ["KICKS/broken.wav"]
    assert library.index(master, db, ch)["skipped"] == 1
    assert set(rows(db)) == {"KICKS/K.wav"}


def test_progress_still_finishes_when_a_file_goes_missing_mid_run(tmp_path, monkeypatch):
    clock = iter(range(0, 10**6, 1000))       # slow, so a wrong estimate can't round to 0
    monkeypatch.setattr(library.time, "monotonic", lambda: next(clock))
    master = tmp_path / "master"
    make_wav(master / "KICKS/A.wav")
    make_wav(master / "KICKS/B.wav")
    db = tmp_path / "library.sqlite"
    ch = library.scan(master, db)
    (master / "KICKS/A.wav").unlink()
    seen = []
    assert library.index(master, db, ch, progress=lambda *a: seen.append(a))["skipped"] == 1
    done, total, _, eta_s = seen[-1]
    assert done == total == 2 and eta_s == 0


def test_index_refuses_a_db_inside_the_master_or_another_masters_db(tmp_path):
    master = tmp_path / "master"
    make_wav(master / "KICKS/K.wav")
    with pytest.raises(ValueError, match="inside the library"):
        library.index(master, master / "cache" / "library.sqlite")
    assert not (master / "cache").exists()

    db = tmp_path / "library.sqlite"
    library.index(master, db)
    other = tmp_path / "other"
    make_wav(other / "SNARES/S.wav")
    with pytest.raises(ValueError, match="already indexes"):
        library.index(other, db)

    # Not an index: a stray file, or some other SQLite database. Neither is touched.
    notes = tmp_path / "notes.txt"
    notes.write_text("not sqlite")
    other_db = tmp_path / "other.sqlite"
    with sqlite3.connect(other_db) as con:
        con.execute("CREATE TABLE t (x)")
    for bad in (notes, other_db):
        before = bad.read_bytes()
        for changes in (None, library.Changes()):   # with Changes, index() skips scan()
            with pytest.raises(ValueError, match="isn't a library index"):
                library.index(master, bad, changes=changes)
            assert bad.read_bytes() == before


def test_cli_library_index_dry_run_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv("SAMPLE_SHEPHERD_CONFIG", raising=False)
    master = tmp_path / "master"
    make_wav(master / "KICKS/K.wav")
    db = tmp_path / "library.sqlite"

    ratings = write_ratings(tmp_path / "ratings.json", {"KICKS/K.wav": "keep"})
    flags = ["library", "index", str(master), "--db", str(db), "--ratings", str(ratings)]

    assert main(flags + ["--dry-run"]) == 0
    assert "1 to add, 0 to update, 0 unchanged, 0 to remove, 0 unreadable, 1 rated" in capsys.readouterr().out
    assert not db.exists()

    assert main(flags) == 0
    assert "1 added" in capsys.readouterr().out
    assert rows(db)["KICKS/K.wav"]["rating"] == "keep"


def write_ratings(path, ratings):
    path.write_text(json.dumps({"version": 1, "ratings": {
        f"/src/{out}": {"verdict": v, "category": out.split("/")[0], "out": out} for out, v in ratings.items()}}))
    return path


def test_index_fills_ratings_from_fourier_ratings_json(tmp_path):
    master = tmp_path / "master"
    make_wav(master / "KICKS/punchy/K.wav")
    make_wav(master / "PADS/P.wav")
    db = tmp_path / "library.sqlite"
    ratings = write_ratings(tmp_path / "ratings.json", {"KICKS/punchy/K.wav": "keep", "HATS/gone.wav": "drop"})

    library.index(master, db, ratings=library.load_ratings(ratings))
    assert {p: r["rating"] for p, r in rows(db).items()} == {"KICKS/punchy/K.wav": "keep", "PADS/P.wav": None}

    # A new rating reaches unchanged files; a run without ratings keeps what's there.
    write_ratings(ratings, {"PADS/P.wav": "misfiled"})
    library.index(master, db, ratings=library.load_ratings(ratings))
    assert {p: r["rating"] for p, r in rows(db).items()} == {"KICKS/punchy/K.wav": None, "PADS/P.wav": "misfiled"}
    os.utime(master / "PADS/P.wav", ns=(1, 1))
    assert library.index(master, db)["updated"] == 1
    assert rows(db)["PADS/P.wav"]["rating"] == "misfiled"

    (tmp_path / "bad.json").write_text("[]")
    with pytest.raises(ValueError, match="not a Fourier ratings file"):
        library.load_ratings(tmp_path / "bad.json")
    write_ratings(ratings, {"PADS/P.wav": 3})
    assert library.load_ratings(ratings) == {}


def test_a_stopped_index_keeps_what_it_read_and_the_next_run_finishes(tmp_path):
    master = tmp_path / "master"
    for n in range(3):
        make_wav(master / f"KICKS/Kick {n}.wav")
    db = tmp_path / "library.sqlite"
    asked = []

    # The app's Stop arrives after the first file: that file stays indexed, not rolled back.
    with pytest.raises(StopRequested):
        library.index(master, db, stop=lambda: len(asked.append(1) or asked) > 1)
    assert len(rows(db)) == 1
    assert library.index(master, db) == {"added": 2, "updated": 0, "unchanged": 1, "removed": 0, "skipped": 0}


def test_ctrl_c_keeps_what_was_read_and_a_stop_drops_files_that_are_gone(tmp_path):
    master = tmp_path / "master"
    make_wav(master / "KICKS/Gone.wav")
    db = tmp_path / "library.sqlite"
    library.index(master, db)
    (master / "KICKS/Gone.wav").unlink()
    for n in range(3):
        make_wav(master / f"KICKS/Kick {n}.wav")
    asked = []

    def ctrl_c_on_second_file():
        if len(asked.append(1) or asked) > 1:
            raise KeyboardInterrupt
        return False

    # Ctrl-C stops like the app's Stop: the first file stays indexed, not rolled back.
    with pytest.raises(StopRequested):
        library.index(master, db, stop=ctrl_c_on_second_file)
    assert set(rows(db)) == {"KICKS/Kick 0.wav"}


def test_category_of_reads_every_layout():
    # a numbered folder names the category; FX and VOX can also be the section folder itself
    assert library.category_of("KICKS/punchy/BD_01.wav") == "KICKS"
    assert library.category_of("DRUMS/01_KICKS/punchy/x/BD_01.wav") == "KICKS"
    assert library.category_of("FX/impacts/boom/Impact_01.wav") == "FX"
    assert library.category_of("FX/18_BLIPS/retro/Blip_01.wav") == "BLIPS"
    assert library.category_of("VOX/chops/short/Vox_01.wav") == "VOX"
    assert library.category_of("STEMS/song/stem.wav") is None
