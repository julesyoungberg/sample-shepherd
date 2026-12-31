"""`recordings copy` and `recordings sort`, end to end against tests/fake/elektroid-cli."""
import json
import os

import pytest

from conftest import FAKE_CLI, add_slot, calls
from sample_shepherd import config as config_mod
from sample_shepherd.cli import main
from sample_shepherd.util import device_lock, read_csv


@pytest.fixture
def setup(tmp_path, fake_device, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SAMPLE_SHEPHERD_CONFIG", raising=False)
    drive = fake_device / "drive"
    (drive / "recorded").mkdir()
    (drive / "recorded" / "SAMPLE 1").write_bytes(b"kick" * 50)
    (drive / "recorded" / "SAMPLE 2").write_bytes(b"pad" * 50)
    local = tmp_path / "recs"
    conf = tmp_path / "conf.toml"
    conf.write_text(f'[recordings]\ndevice_dir = "/recorded"\nlocal_dir = "{local}"\n')

    def run(*args, config=conf):
        code = main(["--config", str(config), "--elektroid-cli", str(FAKE_CLI),
                     "--work-dir", str(tmp_path / "work"), *args])
        out = capsys.readouterr()
        return code, out.out + out.err
    return run, drive, local


def test_copy_takes_each_recording_once(setup):
    run, drive, local = setup
    code, out = run("recordings", "copy", "--dry-run")
    assert code == 0 and not local.exists()
    assert "2 new recordings to copy" in out and "(350 B, about " in out

    code, out = run("recordings", "copy")
    assert code == 0
    assert (local / "SAMPLE 1.wav").read_bytes() == b"kick" * 50
    assert [r["file"] for r in read_csv(local / "recordings.csv")] == ["SAMPLE 1.wav", "SAMPLE 2.wav"]
    assert not [p for p in local.iterdir() if p.name.startswith(".")]     # no download folders left

    code, out = run("recordings", "copy")
    assert "0 new recordings" in out

    # the device reuses a name once the first recording has been moved away
    (drive / "recorded" / "SAMPLE 1").rename(drive / "SAMPLE 1 moved")
    (drive / "recorded" / "SAMPLE 1").write_bytes(b"snare" * 50)
    run("recordings", "copy")
    again = [r["file"] for r in read_csv(local / "recordings.csv")][-1]
    assert again.startswith("SAMPLE 1 ") and (local / again).read_bytes() == b"snare" * 50
    assert (local / "SAMPLE 1.wav").read_bytes() == b"kick" * 50


def test_sort_moves_by_category_and_never_deletes(setup, fake_device, tmp_path):
    run, drive, local = setup
    run("recordings", "copy")
    master = tmp_path / "master"
    master.mkdir()
    (master / "manifest.json").write_text(json.dumps({"src_roots": [str(local)], "categories": {
        "KICKS": {"entries": [{"src": "SAMPLE 1.wav", "out": "punchy/SAMPLE 1.wav"}]}}}))

    code, out = run("recordings", "sort", "--master", str(master))
    assert code == 2 and "--yes" in out

    code, out = run("recordings", "sort", "--master", str(master), "--dry-run")
    assert "/recorded/SAMPLE 1 -> /RECORDINGS/KICKS/punchy/SAMPLE 1" in out
    assert "/recorded/SAMPLE 2 stays: not in the master" in out
    assert (drive / "recorded" / "SAMPLE 1").exists() and not (drive / "RECORDINGS").exists()

    code, out = run("recordings", "sort", "--master", str(master), "--yes")
    assert code == 2 and "--backups" in out
    add_slot(fake_device, 1, "SONG A", [])
    backups = tmp_path / "backups"
    run("projects", "backup", "--out", str(backups), "--slots", "1")    # no slot list: can't tell it's complete
    code, out = run("recordings", "sort", "--master", str(master), "--yes", "--backups", str(backups))
    assert code == 2 and "not a complete project backup" in out
    run("projects", "backup", "--out", str(backups))
    old = (backups / "slots.csv").stat().st_mtime - 2 * 86400
    os.utime(backups / "slots.csv", (old, old))
    code, out = run("recordings", "sort", "--master", str(master), "--yes", "--backups", str(backups))
    assert code == 2 and "old; run `projects backup` again" in out
    assert (drive / "recorded" / "SAMPLE 1").exists()

    os.utime(backups / "slots.csv")
    code, out = run("recordings", "sort", "--master", str(master), "--yes", "--backups", str(backups))
    assert code == 0 and "moved 1 recordings" in out
    assert (drive / "RECORDINGS" / "KICKS" / "punchy" / "SAMPLE 1").read_bytes() == b"kick" * 50
    assert not (drive / "recorded" / "SAMPLE 1").exists() and (drive / "recorded" / "SAMPLE 2").exists()
    assert not [c for c in calls(fake_device) if ":rm" in c.split()[0]]

    # a sorted recording isn't copied or moved again
    code, out = run("recordings", "copy")
    assert "0 new recordings" in out
    code, out = run("recordings", "sort", "--master", str(master), "--dry-run")
    assert "0 recordings to move" in out


def test_copy_if_connected_is_quiet_without_the_device(setup, tmp_path, fake_device):
    run, drive, local = setup
    other = tmp_path / "other.toml"
    other.write_text(f'[device]\nid = "3"\n[recordings]\ndevice_dir = "/recorded"\nlocal_dir = "{local}"\n')
    code, out = run("recordings", "copy", "--if-connected", config=other)
    assert code == 0 and "no device connected" in out and not local.exists()

    cfg = config_mod.load(str(tmp_path / "conf.toml"))
    with device_lock(cfg.lock_file):    # a sync is running
        code, out = run("recordings", "copy", "--if-connected")
        assert code == 0 and "busy" in out and not local.exists()
        code, out = run("recordings", "copy")
        assert code == 2


@pytest.mark.parametrize("toml, message", [
    ('device_dir = "/"', "not the device's root"),
    ('device_dir = "/RECORDINGS/new"', "inside sorted_dir"),
])
def test_recordings_config_refuses_folders_that_would_take_too_much(tmp_path, toml, message):
    p = tmp_path / "c.toml"
    p.write_text(f"[recordings]\n{toml}\n")
    with pytest.raises(ValueError, match=message):
        config_mod.load(str(p))
