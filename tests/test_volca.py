"""Korg Volca Sample 2: slot listing, the upload plan, and uploads through the fake elektroid-cli."""
import pytest

from conftest import FAKE_CLI, calls, make_wav
from sample_shepherd.cli import main
from sample_shepherd.sync.volca import Slot, parse_slot_ls, plan_uploads


def test_slot_ls_matches_elektroid_format():
    # "%c %*s %*s%*s %-*s" (cli_print_item in slot mode), widths 10/10/10/32
    lines = [f"F {'0B':>10} {'0 ':>10}{'000':>10} {'':<32}",
             f"F {'61.04KiB':>10} {'7 ':>10}{'007':>10} {'Kick 808 long name here!':<32}",
             "garbage"]
    assert parse_slot_ls("\n".join(lines)) == [Slot(0, "", 0), Slot(7, "Kick 808 long name here!", round(61.04 * 1024))]


def slots(n, filled=()):
    taken = dict(filled)
    return [Slot(i, taken[i][0], taken[i][1]) if i in taken else Slot(i, "", 0) for i in range(n)]


def test_plan_fills_empty_slots_in_order_and_skips_names_already_there(tmp_path):
    a = make_wav(tmp_path / "BD 01.wav", rate=31250, frames=1000)     # 2000 bytes on the Volca
    b = make_wav(tmp_path / "SD 01.wav", rate=62500, frames=1000)     # resampled: 1000 frames
    c = make_wav(tmp_path / "HH 01.wav", rate=31250, frames=500, channels=2)   # mono on the Volca
    plan = plan_uploads([a, b, c], slots(4, {0: ("old", 10), 2: ("SD 01", 1000)}), free_bytes=10_000)
    assert [(u.slot, u.name, u.bytes) for u in plan.uploads] == [(1, "BD 01", 2000), (3, "HH 01", 1000)]
    assert plan.already == [(b, 2)] and plan.conflicts == []


def test_plan_refuses_what_wont_fit(tmp_path):
    files = [make_wav(tmp_path / f"S{i}.wav", rate=31250, frames=1000) for i in range(3)]
    with pytest.raises(ValueError, match="3 samples but only 2 empty slots"):
        plan_uploads(files, slots(2), free_bytes=10**6)
    with pytest.raises(ValueError, match="need 6 KiB but the Volca has 4 KiB free"):
        plan_uploads(files, slots(5), free_bytes=4000)


def test_plan_flags_a_same_named_slot_of_another_size(tmp_path):
    # a failed upload, or another sample with the same name: never overwrite or skip it silently
    a = make_wav(tmp_path / "BD 01.wav", rate=31250, frames=1000)
    plan = plan_uploads([a], slots(3, {1: ("BD 01", 64)}), free_bytes=10**6)
    assert plan.uploads == [] and plan.conflicts == [(a, 1)]


def test_plan_rejects_names_the_volca_would_show_twice(tmp_path):
    long = "A" * 24
    files = [make_wav(tmp_path / "x" / f"{long}1.wav"), make_wav(tmp_path / "y" / f"{long}2.wav")]
    with pytest.raises(ValueError, match="same name on the Volca"):
        plan_uploads(files, slots(3), free_bytes=10**6)


def test_plan_needs_wavs(tmp_path):
    bad = tmp_path / "x.wav"
    bad.write_bytes(b"not audio")
    with pytest.raises(ValueError, match="not a readable WAV"):
        plan_uploads([bad], slots(3), free_bytes=10**6)


@pytest.fixture
def volca(fake_device):
    (fake_device / "volca").mkdir()
    return fake_device / "volca"


def run(tmp_path, monkeypatch, capsys, *args):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv("SAMPLE_SHEPHERD_CONFIG", raising=False)
    code = main(["--elektroid-cli", str(FAKE_CLI), *args])
    out = capsys.readouterr()
    return code, out.out + out.err


def test_upload_end_to_end(tmp_path, monkeypatch, capsys, volca, fake_device):
    (volca / "000").write_text("factory kick\n4000")
    kit = tmp_path / "kit"
    make_wav(kit / "BD 01.wav", frames=4800)
    make_wav(kit / "drums" / "SD 01.wav", frames=4800)
    picks = tmp_path / "picks.csv"
    picks.write_text(f"path\n{make_wav(tmp_path / 'lib' / 'HH 01.wav')}\n")
    r = lambda *a: run(tmp_path, monkeypatch, capsys, *a)

    code, out = r("volca", "upload", str(kit), str(picks), "--dry-run")
    assert code == 0 and "slot 1 <- BD 01" in out and "slot 3 <- HH 01" in out and "estimated" in out
    assert not any(":ul " in c for c in calls(fake_device))

    code, out = r("volca", "upload", str(kit), str(picks))
    assert code == 0, out
    assert sorted(p.name for p in volca.iterdir()) == ["000", "001", "002", "003"]
    assert (volca / "000").read_text().startswith("factory kick")        # never overwritten
    assert any(c.endswith(" 2:/1") and "volca-sample-2:sample:ul" in c for c in calls(fake_device))

    # a rerun finds them all on the Volca and sends nothing
    n = len(calls(fake_device))
    code, out = r("volca", "upload", str(kit), str(picks))
    assert code == 0 and "3 already on the Volca" in out
    assert not any(":ul " in c for c in calls(fake_device)[n:])

    code, out = r("volca", "ls")
    assert code == 0 and "  2  SD 01" in out and "196 empty" in out


def test_upload_without_a_volca(tmp_path, monkeypatch, capsys, fake_device):
    make_wav(tmp_path / "BD.wav")
    code, out = run(tmp_path, monkeypatch, capsys, "volca", "upload", str(tmp_path / "BD.wav"))
    assert code == 2 and "no Volca Sample" in out
