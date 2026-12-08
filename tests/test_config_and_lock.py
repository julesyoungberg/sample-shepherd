import time
from pathlib import Path

import pytest

from sample_shepherd import config
from sample_shepherd.util import DeviceBusy, device_lock, fmt_bytes, parse_human_size


def test_defaults_without_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv(config.ENV_VAR, raising=False)
    cfg = config.load()
    assert cfg.path is None and cfg.work_dir == tmp_path and cfg.elektroid_cli == "elektroid-cli"


def test_file_paths_relative_to_file(tmp_path, monkeypatch):
    f = tmp_path / "conf" / "sample-shepherd.toml"
    f.parent.mkdir()
    f.write_text('''
work_dir = "../work"
[device]
id = 2
[elektroid]
cli = "../vendor/bin/elektroid-cli"
[fourier]
command = "fourier"
env = { FOURIER_HOME = "~/fh" }
[sync]
protected = ["/factory", "/!!!RECORDINGS!!!"]
[transfer]
bytes_per_second = 100000
[ep]
command = ["python3", "../ep/tools/sound_tool.py"]
''')
    monkeypatch.setenv(config.ENV_VAR, str(f))
    cfg = config.load()
    assert cfg.work_dir == tmp_path / "conf" / ".." / "work"
    assert cfg.device_id == "2"
    assert cfg.elektroid_cli.endswith("vendor/bin/elektroid-cli")
    assert cfg.fourier_command == "fourier"
    assert not cfg.fourier_env["FOURIER_HOME"].startswith("~")
    assert cfg.protected[1] == "/!!!RECORDINGS!!!"
    assert cfg.transfer.bytes_per_second == 100000 and cfg.transfer.seconds_per_call == 1.6
    assert cfg.ep_command == ["python3", str(tmp_path / "conf" / ".." / "ep" / "tools" / "sound_tool.py")]


def test_unknown_setting_is_an_error(tmp_path):
    f = tmp_path / "c.toml"
    f.write_text("[snyc]\nprotected = []\n")
    with pytest.raises(ValueError, match=r"unknown settings \['snyc'\].*did you mean 'sync'"):
        config.load(str(f))


@pytest.mark.parametrize("toml, message", [
    ('[sync]\nprotect = ["/factory"]\n', r"unknown setting \[sync\] protect.*did you mean 'protected'"),
    ('sync = ["/factory"]\n', r"\[sync\] must be a table"),
    ('[ep]\ncommand = "python3 sound_tool.py"\n', r"\[ep\] command must be a list of strings"),
])
def test_bad_setting_inside_a_section_is_an_error(tmp_path, toml, message):
    # A silently ignored typo in [sync] would drop protected paths.
    f = tmp_path / "c.toml"
    f.write_text(toml)
    with pytest.raises(ValueError, match=message):
        config.load(str(f))


def test_example_config_parses():
    from pathlib import Path
    cfg = config.load(str(Path(__file__).parents[1] / "examples" / "sample-shepherd.toml"))
    assert cfg.device_backend == "elektron"


def test_device_lock_is_exclusive(tmp_path):
    lock = tmp_path / "x.lock"
    with device_lock(lock):
        # flock locks are per open file, so a second open in the same process conflicts too
        with pytest.raises(DeviceBusy):
            with device_lock(lock):
                pass
    with device_lock(lock):
        pass


def test_an_elektroid_cli_left_running_keeps_the_device_lock(tmp_path):
    # The app's Stop kills only the CLI after its grace period; the elektroid-cli it started
    # finishes its file. Until it does, no other command may talk to the device.
    from sample_shepherd.sync.elektron import _subprocess_runner
    lock, done = tmp_path / "x.lock", tmp_path / "done"
    with device_lock(lock):
        _subprocess_runner(["sh", "-c", f"(sleep 1; touch {done}) >/dev/null 2>&1 &"])
    with pytest.raises(DeviceBusy):
        with device_lock(lock):
            pass
    deadline = time.monotonic() + 5
    while True:
        try:
            with device_lock(lock):
                break
        except DeviceBusy:
            assert time.monotonic() < deadline, "the lock was never released"
            time.sleep(0.05)
    assert done.exists(), "the lock was free before elektroid-cli finished"


def test_parse_human_size():
    assert parse_human_size("512B") == 512
    assert parse_human_size("1.5KiB") == 1536
    with pytest.raises(ValueError):
        parse_human_size("12 parsecs")


def test_fmt_bytes_uses_binary_units_like_elektroid():
    # The app's formatSize (app/src/lib/library.ts) follows the same rule.
    sizes = (1023, 1024, 2560, 29 * 1024, 1310720, 4 * 1024 ** 2, 1024 ** 3)
    assert [fmt_bytes(n) for n in sizes] == \
        ["1023 B", "1 KiB", "3 KiB", "29 KiB", "1.3 MiB", "4.0 MiB", "1.0 GiB"]


def test_lock_is_per_device_not_per_work_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("SAMPLE_SHEPHERD_LOCK_DIR", str(tmp_path))
    a = config.Config(work_dir=tmp_path / "a")
    b = config.Config(work_dir=tmp_path / "b")
    assert a.lock_file == b.lock_file == tmp_path / "sample-shepherd-elektron-1.lock"
    b.device_id = "2"
    assert a.lock_file != b.lock_file


def test_example_configs_load_and_name_no_ones_home_layout(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    example = config.example_config()
    assert example.is_file()
    cfg = config.load(str(example))
    assert cfg.elektroid_cli == "elektroid-cli" and cfg.fourier_command == "fourier"
    assert "sample-work" not in example.read_text()
    original = Path(__file__).parents[1] / "examples" / "original-build.toml"
    assert config.load(str(original)).protected[0] == "/factory"
