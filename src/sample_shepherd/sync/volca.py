"""Korg Volca Sample 2 through elektroid-cli's `volca-sample-2` connector (USB).

The Volca has no folders: 200 numbered slots, each holding one mono sample. Elektroid
converts what it uploads to the Volca's format (16-bit mono at 31250 Hz), and an upload to a
slot replaces whatever is in it, so the plan here only ever fills empty slots.

Output format parsed here comes from Elektroid's source (src/elektroid-cli.c cli_print_item
and src/connectors/volca_sample_2.c, checked at commit 4de26cf, 2026-12-05):

  sample:ls:  "%c %10s %10s%10s %-32s"   type, size, id, slot, name   (one row per slot)

The original Volca Sample (no USB) uses another connector that plays audio into SYNC IN;
it isn't supported here.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from sample_shepherd.sync.device import DeviceError, DeviceInfo, Storage
from sample_shepherd.sync.elektron import Runner, _subprocess_runner, parse_df
from sample_shepherd.util import fmt_bytes, parse_human_size, read_csv, wav_info

RATE = 31250
NAME_LEN = 24        # the Volca keeps this many characters of a name
SLOT_LINE = re.compile(r"^F\s+(\S+)\s+(\d+)\s+(\d+) (.*)$")
FS = "volca-sample-2:sample"


@dataclass(frozen=True)
class Slot:
    number: int
    name: str
    size: int | None        # bytes on the Volca; 0 is an empty slot

    @property
    def empty(self) -> bool:
        return self.size == 0


def parse_slot_ls(text: str) -> list[Slot]:
    out = []
    for line in text.splitlines():
        m = SLOT_LINE.match(line)
        if m:
            size = None if m.group(1) == "?B" else parse_human_size(m.group(1))
            out.append(Slot(int(m.group(3)), m.group(4).rstrip(), size))
    return out


def find_volca(devices: list[DeviceInfo]) -> DeviceInfo | None:
    # Elektroid picks this connector for MIDI ports matching ".*volca sample.*"
    return next((d for d in devices if "volca sample" in d.name.lower()), None)


class VolcaSample2:
    def __init__(self, cli: str = "elektroid-cli", device: str = "1", *,
                 runner: Runner | None = None, tries: int = 3, sleep=None):
        self.cli, self.device = cli, str(device)
        self.runner = runner or _subprocess_runner
        self.tries, self.sleep = tries, sleep or (lambda s: time.sleep(s))

    def _run(self, *args: str, tries: int | None = None) -> str:
        err = ""
        n = self.tries if tries is None else tries
        for i in range(n):
            r = self.runner([self.cli, *args])
            if r.returncode == 0:
                return r.stdout.decode("utf-8", errors="replace")
            err = r.stderr.decode("utf-8", errors="replace").strip()[-300:]
            if i + 1 < n:
                self.sleep(2 * (i + 1))
        raise DeviceError(f"elektroid-cli {' '.join(args)}: {err or 'failed'}")

    def slots(self) -> list[Slot]:
        return parse_slot_ls(self._run(f"{FS}:ls", f"{self.device}:/"))

    def storage(self) -> list[Storage]:
        return parse_df(self._run("df", f"{self.device}:/", tries=1))

    def upload(self, local: Path, slot: int) -> None:
        # one try: a retry would write the slot again; a rerun of the command checks first
        self._run(f"{FS}:ul", str(local), f"{self.device}:/{slot}", tries=1)


def volca_bytes(path: Path) -> int:
    """What a sample takes on the Volca once Elektroid has converted it."""
    info = wav_info(path)
    if info is None or info.seconds is None:
        raise ValueError(f"{path}: not a readable WAV")
    return round(info.seconds * RATE) * 2


def volca_name(path: Path) -> str:
    return path.stem[:NAME_LEN]


def collect_files(inputs: list[Path]) -> list[Path]:
    """WAVs from the inputs, in order: a WAV, a folder (its WAVs, sorted, recursively) or a
    CSV with a `path` column."""
    out: list[Path] = []
    for p in inputs:
        if p.is_dir():
            out += sorted(f for f in p.rglob("*") if f.suffix.lower() == ".wav" and f.is_file())
        elif p.suffix.lower() == ".csv":
            rows = read_csv(p)
            if rows and "path" not in rows[0]:
                raise ValueError(f"{p}: needs a 'path' column")
            out += [Path(r["path"]).expanduser() for r in rows if r["path"].strip()]
        elif p.suffix.lower() == ".wav":
            out.append(p)
        else:
            raise ValueError(f"{p}: give WAV files, folders of them, or a CSV with a 'path' column")
    return out


@dataclass
class Upload:
    slot: int
    path: Path
    name: str
    bytes: int


@dataclass
class Plan:
    uploads: list[Upload] = field(default_factory=list)
    already: list[tuple[Path, int]] = field(default_factory=list)     # same name and size in this slot
    conflicts: list[tuple[Path, int]] = field(default_factory=list)   # same name, other size: left alone


def plan_uploads(files: list[Path], slots: list[Slot], free_bytes: int) -> Plan:
    names: dict[str, Path] = {}
    for f in files:
        n = volca_name(f)
        if n in names and names[n] != f:
            raise ValueError(f"{names[n]} and {f} get the same name on the Volca ({n!r}); rename one")
        names[n] = f
    on_volca = {s.name: s for s in slots if not s.empty}
    empty = [s.number for s in slots if s.empty]
    plan = Plan()
    for f in dict.fromkeys(files):
        size, name = volca_bytes(f), volca_name(f)
        there = on_volca.get(name)
        if there is None:
            plan.uploads.append(Upload(0, f, name, size))
        # elektroid-cli prints sizes to 4 significant digits
        elif there.size is not None and abs(there.size - size) <= max(64, size * 0.01):
            plan.already.append((f, there.number))
        else:
            plan.conflicts.append((f, there.number))
    if len(plan.uploads) > len(empty):
        raise ValueError(f"{len(plan.uploads)} samples but only {len(empty)} empty slots on the Volca")
    need = sum(u.bytes for u in plan.uploads)
    if need > free_bytes:
        raise ValueError(f"these samples need {fmt_bytes(need)} but the Volca has {fmt_bytes(free_bytes)} free")
    for u, slot in zip(plan.uploads, empty):
        u.slot = slot
    return plan
