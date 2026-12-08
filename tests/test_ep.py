"""TE EP-40 riddim: picking from a render, the upload plan, and uploads through a fake sound_tool.py."""
import sys
from pathlib import Path

import pytest

from conftest import make_wav
from sample_shepherd.cli import main
from sample_shepherd.sync.ep import RATE, Sound, parse_list, pick, plan_uploads, riddim_names

FAKE_TOOL = Path(__file__).parent / "fake" / "sound_tool.py"


def wav(path, frames=100):
    return make_wav(path, rate=RATE, frames=frames)        # 200 bytes on the riddim


def test_pick_takes_each_category_in_turn(tmp_path):
    for n in ("k1", "k2", "k3"):
        wav(tmp_path / "KICKS" / f"{n}.wav")
    wav(tmp_path / "SNARES" / "s1.wav")
    wav(tmp_path / "VOX" / "v1.wav")
    assert [p.name for p in pick(tmp_path)] == ["k1.wav", "s1.wav", "v1.wav", "k2.wav", "k3.wav"]


def test_names_are_cut_to_20_and_kept_unique():
    files = [Path(f"A/{'x' * 25}{i}.wav") for i in range(3)] + [Path("B/short.wav")]
    assert list(riddim_names(files).values()) == ["x" * 20, "x" * 18 + "~2", "x" * 18 + "~3", "short"]


def test_plan_fills_empty_slots_grouped_by_category_within_the_budget(tmp_path):
    k = [wav(tmp_path / "KICKS" / f"k{i}.wav") for i in range(3)]
    s = [wav(tmp_path / "SNARES" / f"s{i}.wav") for i in range(3)]
    files = pick(tmp_path)                                  # k0 s0 k1 s1 k2 s2
    on_device = [Sound(1, "factory", 5000), Sound(3, "s0", 200), Sound(4, "k1", 64)]
    plan = plan_uploads(tmp_path, files, on_device, budget=600)
    # s0 is already there, k1's name is taken by another size, three more fit 600 bytes
    assert plan.already == [(s[0], 3)] and plan.conflicts == [(k[1], 4)]
    assert [(u.slot, u.name) for u in plan.uploads] == [(2, "k0"), (5, "k2"), (6, "s1")]
    assert plan.left_out == [s[2]]


def test_plan_stops_at_the_free_slots(tmp_path):
    files = [wav(tmp_path / "K" / f"k{i}.wav") for i in range(3)]
    full = [Sound(n, f"f{n}", 2) for n in range(1, 999)]    # only slot 999 is empty
    plan = plan_uploads(tmp_path, files, full, budget=10**9)
    assert [(u.slot, u.name) for u in plan.uploads] == [(999, "k0")] and len(plan.left_out) == 2


def test_plan_needs_the_riddim_format(tmp_path):
    f = make_wav(tmp_path / "K" / "k.wav", rate=48000)
    with pytest.raises(ValueError, match="render with the ep_40_riddim profile"):
        plan_uploads(tmp_path, [f], [], budget=10**6)


def test_list_output_must_parse():
    assert parse_list('[{"id": 7, "size": 120, "flags": 0, "name": "kick"}]') == [Sound(7, "kick", 120)]
    from sample_shepherd.sync.device import DeviceError
    with pytest.raises(DeviceError, match="unexpected output"):
        parse_list("Traceback: no MIDI port")


def run(tmp_path, monkeypatch, capsys, *args, command=True):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("FAKE_EP_ROOT", str(tmp_path / "ep"))
    monkeypatch.delenv("SAMPLE_SHEPHERD_CONFIG", raising=False)
    cfg = tmp_path / "cfg.toml"
    cfg.write_text(f'[ep]\ncommand = ["{sys.executable}", "{FAKE_TOOL}"]\n' if command else "")
    code = main(["--config", str(cfg), *args])
    out = capsys.readouterr()
    return code, out.out + out.err


def test_upload_end_to_end(tmp_path, monkeypatch, capsys):
    slots = tmp_path / "ep" / "slots"
    slots.mkdir(parents=True)
    (slots / "001").write_bytes(b"\0" * 1000)
    (slots / "001.name").write_text("factory kick")
    render = tmp_path / "render"
    wav(render / "KICKS" / "k1.wav")
    wav(render / "KICKS" / "k2.wav")
    wav(render / "SNARES" / "s1.wav")
    log = tmp_path / "ep" / "calls.log"
    r = lambda *a: run(tmp_path, monkeypatch, capsys, *a)

    code, out = r("ep", "upload", str(render), "--dry-run")
    assert code == 0, out
    assert "slot 2 <- k1" in out and "slot 3 <- k2" in out and "slot 4 <- s1" in out and "estimated" in out
    assert " put " not in log.read_text()

    code, out = r("ep", "upload", str(render), "--max-mb", "0.0004")    # 419 bytes: k1 and s1
    assert code == 0, out
    assert "slot 2 <- k1" in out and "slot 3 <- s1" in out and "1 left out" in out
    assert (slots / "001.name").read_text() == "factory kick"           # never overwritten
    assert (slots / "002").read_bytes() == b"\0" * 200                  # raw PCM, no WAV header

    code, out = r("ep", "upload", str(render))
    assert code == 0 and "2 already on the riddim" in out and "slot 4 <- k2" in out

    code, out = r("ep", "ls")
    assert code == 0 and "  2  k1" in out and "995 empty slots" in out


def test_upload_needs_the_tool_configured(tmp_path, monkeypatch, capsys):
    wav(tmp_path / "render" / "K" / "k.wav")
    code, out = run(tmp_path, monkeypatch, capsys, "ep", "upload", str(tmp_path / "render"), command=False)
    assert code == 2 and "[ep] command" in out
