"""Configuration: a TOML file, overridden by command-line flags.

Lookup order for the file: --config, $SAMPLE_SHEPHERD_CONFIG, ./sample-shepherd.toml,
$XDG_CONFIG_HOME/sample-shepherd/config.toml (~/.config/... by default). No file is fine:
every setting has a default, and no default points at anyone's home layout except
`work_dir`, which defaults to the current directory.

Relative paths in the file are read relative to the file's own folder.
"""
from __future__ import annotations

import difflib
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ENV_VAR = "SAMPLE_SHEPHERD_CONFIG"


@dataclass
class Transfer:
    """Measured device transfer speed, used for time estimates only."""
    bytes_per_second: float = 77_000      # Digitakt II over USB via elektroid-cli, measured 2026-11-06
    seconds_per_call: float = 1.6         # fixed cost of each elektroid-cli call


@dataclass
class Ingest:
    """`ingest`: purchased tracks to stems and loops. See docs/cli/ingest.md."""
    inbox: Path | None = None             # purchased files; only read
    stems_dir: Path | None = None         # where genre/track folders are written
    master: Path | None = None            # the stems build's Fourier master; None: <work_dir>/stems-master
    fourier_home: Path | None = None      # its FOURIER_HOME; None: <work_dir>/fourier-home-stems
    model: str = "htdemucs_ft"
    runner: str = "local"
    drop_below_db: float = -50.0
    min_confidence: float = 0.8
    fpcalc: str = "fpcalc"


@dataclass
class Recordings:
    """`recordings`: copy new device recordings to the computer and sort them on the device.
    See docs/cli/recordings.md."""
    device_dir: str | None = None         # device folder the device saves new recordings to
    local_dir: Path | None = None         # where copies go; give it to Fourier as a library folder
    sorted_dir: str = "/RECORDINGS"       # device folder they're sorted into


MODELS = ("htdemucs_ft", "htdemucs_6s")
RUNNERS = ("local", "modal")


@dataclass
class Config:
    path: Path | None = None              # the file this came from, if any
    work_dir: Path = field(default_factory=Path.cwd)
    device_backend: str = "elektron"
    device_id: str = "1"                  # elektroid-cli device number (`sample-shepherd device ls`)
    elektroid_cli: str = "elektroid-cli"  # a path, or a name on PATH
    fourier_command: str = "fourier"
    fourier_env: dict[str, str] = field(default_factory=dict)
    profile_dirs: list[Path] = field(default_factory=list)
    protected: list[str] = field(default_factory=lambda: ["/factory"])
    transfer: Transfer = field(default_factory=Transfer)
    ingest: Ingest = field(default_factory=Ingest)
    recordings: Recordings = field(default_factory=Recordings)

    @property
    def stems_master(self) -> Path:
        return self.ingest.master or self.work_dir / "stems-master"

    @property
    def stems_fourier_home(self) -> Path:
        return self.ingest.fourier_home or self.work_dir / "fourier-home-stems"

    @property
    def lock_file(self) -> Path:
        """One lock per device, the same for every sample-shepherd process of this user
        whatever its working folder or config: $SAMPLE_SHEPHERD_LOCK_DIR, else
        $XDG_RUNTIME_DIR, else the system temp folder."""
        import tempfile
        base = (os.environ.get("SAMPLE_SHEPHERD_LOCK_DIR") or os.environ.get("XDG_RUNTIME_DIR")
                or tempfile.gettempdir())
        dev = "".join(c if c.isalnum() or c in "-_" else "_" for c in self.device_id)
        return Path(base) / f"sample-shepherd-{self.device_backend}-{dev}.lock"


def find_config_file(explicit: str | None = None) -> Path | None:
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"config file not found: {p}")
        return p
    if os.environ.get(ENV_VAR):
        p = Path(os.environ[ENV_VAR]).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"${ENV_VAR} points at a missing file: {p}")
        return p
    local = Path.cwd() / "sample-shepherd.toml"
    if local.is_file():
        return local
    user = user_config_path()
    return user if user.is_file() else None


def user_config_path() -> Path:
    """$XDG_CONFIG_HOME/sample-shepherd/config.toml (~/.config/... by default)."""
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return xdg / "sample-shepherd" / "config.toml"


def example_config() -> Path:
    """The starter config: bundled in the wheel, or examples/ in a checkout."""
    pkg = Path(__file__).resolve().parent / "example-config.toml"
    if pkg.is_file():
        return pkg
    return Path(__file__).resolve().parents[2] / "examples" / "sample-shepherd.toml"


# Every key the file may hold, per section. [fourier] env is free-form below that.
SECTIONS = {
    "device": {"backend", "id"},
    "elektroid": {"cli"},
    "fourier": {"command", "env"},
    "export": {"profile_dirs"},
    "sync": {"protected"},
    "transfer": {"bytes_per_second", "seconds_per_call"},
    "ingest": {"inbox", "stems_dir", "master", "fourier_home", "model", "runner", "drop_below_db",
               "min_confidence", "fpcalc"},
    "recordings": {"device_dir", "local_dir", "sorted_dir"},
}


def _check_keys(path: Path, data: dict) -> None:
    """Reject unknown keys, so a typo (say `protect` for `protected`) fails loudly
    instead of silently falling back to a default."""
    known = {"work_dir", *SECTIONS}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"{path}: unknown settings {sorted(unknown)}"
                         f"{_hint(min(unknown), known)} (known: {sorted(known)})")
    for name, keys in SECTIONS.items():
        if name not in data:
            continue
        if not isinstance(data[name], dict):
            raise ValueError(f"{path}: [{name}] must be a table of settings")
        for key in sorted(set(data[name]) - keys):
            raise ValueError(f"{path}: unknown setting [{name}] {key}{_hint(key, keys)} "
                             f"(known in [{name}]: {sorted(keys)})")


def _hint(key: str, known: set[str]) -> str:
    close = difflib.get_close_matches(key, known, n=1)
    return f"; did you mean '{close[0]}'?" if close else ""


def _path(base: Path, value: str) -> Path:
    p = Path(os.path.expandvars(value)).expanduser()
    return p if p.is_absolute() else (base / p)


def load(explicit: str | None = None) -> Config:
    path = find_config_file(explicit)
    cfg = Config(path=path)
    if path is None:
        return cfg
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    _check_keys(path, data)
    if "work_dir" in data:
        cfg.work_dir = _path(base, data["work_dir"])
    dev = data.get("device", {})
    cfg.device_backend = dev.get("backend", cfg.device_backend)
    cfg.device_id = str(dev.get("id", cfg.device_id))
    el = data.get("elektroid", {})
    if "cli" in el:
        cli = el["cli"]
        cfg.elektroid_cli = str(_path(base, cli)) if ("/" in cli or cli.startswith("~")) else cli
    fo = data.get("fourier", {})
    cfg.fourier_command = fo.get("command", cfg.fourier_command)
    if "/" in cfg.fourier_command or cfg.fourier_command.startswith("~"):
        cfg.fourier_command = str(_path(base, cfg.fourier_command))
    cfg.fourier_env = {k: os.path.expanduser(os.path.expandvars(str(v)))
                       for k, v in fo.get("env", {}).items()}
    ex = data.get("export", {})
    cfg.profile_dirs = [_path(base, d) for d in ex.get("profile_dirs", [])]
    sy = data.get("sync", {})
    cfg.protected = list(sy.get("protected", cfg.protected))
    tr = data.get("transfer", {})
    cfg.transfer = Transfer(float(tr.get("bytes_per_second", cfg.transfer.bytes_per_second)),
                            float(tr.get("seconds_per_call", cfg.transfer.seconds_per_call)))
    cfg.ingest = _ingest(path, base, data.get("ingest", {}))
    cfg.recordings = _recordings(path, base, data.get("recordings", {}))
    return cfg


def _recordings(path: Path, base: Path, d: dict) -> Recordings:
    rec = Recordings()
    for key in ("device_dir", "sorted_dir"):
        if key in d:
            v = "/" + str(d[key]).strip("/")
            if v == "/":
                raise ValueError(f"{path}: [recordings] {key} must be a folder, not the device's root")
            setattr(rec, key, v)
    if rec.device_dir and (rec.device_dir == rec.sorted_dir or rec.device_dir.startswith(rec.sorted_dir + "/")):
        raise ValueError(f"{path}: [recordings] device_dir can't be inside sorted_dir")
    if "local_dir" in d:
        rec.local_dir = _path(base, d["local_dir"])
    return rec


def _ingest(path: Path, base: Path, d: dict) -> Ingest:
    ing = Ingest()
    for key in ("inbox", "stems_dir", "master", "fourier_home"):
        if key in d:
            setattr(ing, key, _path(base, d[key]))
    ing.model = d.get("model", ing.model)
    if ing.model not in MODELS:
        raise ValueError(f"{path}: [ingest] model must be one of {list(MODELS)}, not {ing.model!r}")
    ing.runner = d.get("runner", ing.runner)
    if ing.runner not in RUNNERS:
        raise ValueError(f"{path}: [ingest] runner must be one of {list(RUNNERS)}, not {ing.runner!r}")
    ing.drop_below_db = float(d.get("drop_below_db", ing.drop_below_db))
    ing.min_confidence = float(d.get("min_confidence", ing.min_confidence))
    if not 0 <= ing.min_confidence <= 1:
        raise ValueError(f"{path}: [ingest] min_confidence must be between 0 and 1")
    fp = d.get("fpcalc", ing.fpcalc)
    ing.fpcalc = str(_path(base, fp)) if ("/" in fp or fp.startswith("~")) else fp
    return ing
