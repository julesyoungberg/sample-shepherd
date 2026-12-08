"""Teenage Engineering EP-40 riddim through `sound_tool.py` from ep-series-sysex
(https://github.com/kmorrill/ep-series-sysex, MIT), run as a separate program.

The riddim has no folders: 999 numbered slots in 128 MB of memory shared with its factory
sounds. `sound_tool.py put` takes raw 16-bit PCM (no WAV header) and refuses a filled slot
unless told otherwise, which we never do, so the plan here only fills empty slots.

A render from the ep_40_riddim profile holds far more than fits, so `pick` takes samples
from each category folder in turn; the chosen ones then go into the empty slots grouped by
category, so a category's sounds sit next to each other on the device.

Output parsed here (tools/sound_tool.py, checked 2026-12-08): `list --json` prints a JSON
list of slot nodes, each with `id`, `size` (bytes) and `name`.
"""
from __future__ import annotations

import json
import wave
from dataclasses import dataclass, field
from itertools import zip_longest
from pathlib import Path

from sample_shepherd.sync.device import DeviceError
from sample_shepherd.sync.elektron import Runner, _subprocess_runner
from sample_shepherd.util import wav_info

PRODUCT = "ep40"            # sound_tool.py --product: the riddim's SysEx product byte
SLOTS = 999
MEMORY = 128 * 1024 * 1024  # unverified: retailers say "128 MB"
RATE = 46875
NAME_LEN = 20               # sound_tool.py: "display name (<=20 ASCII chars)"


@dataclass(frozen=True)
class Sound:
    slot: int
    name: str
    size: int


def parse_list(text: str) -> list[Sound]:
    try:
        nodes = json.loads(text)
        return [Sound(int(n["id"]), str(n.get("name", "")), int(n["size"])) for n in nodes]
    except (ValueError, TypeError, KeyError) as e:
        raise DeviceError(f"sound_tool.py list --json: unexpected output ({e})") from None


class Riddim:
    def __init__(self, command: list[str], *, runner: Runner | None = None):
        self.command = command
        self.runner = runner or _subprocess_runner

    def _run(self, *args: str) -> str:
        r = self.runner([*self.command, "--product", PRODUCT, *args])
        if r.returncode != 0:
            err = r.stderr.decode("utf-8", errors="replace").strip()[-300:]
            raise DeviceError(f"sound_tool.py {' '.join(args)}: {err or 'failed'}")
        return r.stdout.decode("utf-8", errors="replace")

    def sounds(self) -> list[Sound]:
        return parse_list(self._run("list", "--json"))

    def upload(self, pcm: Path, slot: int, name: str) -> None:
        # one try: a retry could land on a slot the first try filled; a rerun checks first
        self._run("put", str(slot), "--in", str(pcm), "--name", name,
                  "--channels", "1", "--samplerate", str(RATE))


def riddim_name(path: Path) -> str:
    return path.stem.encode("ascii", "replace").decode().replace("?", "_")[:NAME_LEN]


def riddim_names(files: list[Path]) -> dict[Path, str]:
    """A name for each file, unique among them: a clash after the cut to 20 characters gets
    "~2", "~3", ... in the files' order, so a rerun on the same render names them the same."""
    out, taken = {}, set()
    for f in files:
        name, i = riddim_name(f), 1
        while name in taken:
            i += 1
            name = riddim_name(f)[:NAME_LEN - len(f"~{i}")] + f"~{i}"
        taken.add(name)
        out[f] = name
    return out


def pcm_bytes(path: Path) -> int:
    """The sample's size on the riddim. It must already be in the riddim's format: this
    never resamples."""
    info = wav_info(path)
    if info is None or info.seconds is None:
        raise ValueError(f"{path}: not a readable WAV")
    if (info.rate, info.bits, info.channels) != (RATE, 16, 1):
        raise ValueError(f"{path}: {info.rate} Hz {info.bits}-bit {info.channels} ch; render with the "
                         f"ep_40_riddim profile for {RATE} Hz 16-bit mono")
    return round(info.seconds * RATE) * 2


def write_pcm(wav_path: Path, out: Path) -> None:
    with wave.open(str(wav_path), "rb") as w:
        out.write_bytes(w.readframes(w.getnframes()))


def category(render: Path, f: Path) -> str:
    parts = f.relative_to(render).parts
    return parts[0] if len(parts) > 1 else ""


def pick(render: Path) -> list[Path]:
    """Every WAV in the render, one from each category folder in turn (each folder in
    name order), so a budget that runs out leaves every category some samples."""
    by_cat: dict[str, list[Path]] = {}
    for f in sorted(p for p in render.rglob("*") if p.suffix.lower() == ".wav" and p.is_file()
                    and not p.name.startswith(".")):
        by_cat.setdefault(category(render, f), []).append(f)
    return [f for row in zip_longest(*by_cat.values()) for f in row if f is not None]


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
    left_out: list[Path] = field(default_factory=list)                # no slot or memory left


def plan_uploads(render: Path, files: list[Path], sounds: list[Sound], budget: int) -> Plan:
    """Fill empty slots with `files` (in pick order) until slots or `budget` bytes run out."""
    on_device = {s.name: s for s in sounds}
    empty = sorted(set(range(1, SLOTS + 1)) - {s.slot for s in sounds})
    plan, chosen, used = Plan(), [], 0
    for f, name in riddim_names(files).items():
        size = pcm_bytes(f)
        there = on_device.get(name)
        if there is not None:
            (plan.already if there.size == size else plan.conflicts).append((f, there.slot))
        elif len(chosen) < len(empty) and used + size <= budget:
            chosen.append(Upload(0, f, name, size))
            used += size
        else:
            plan.left_out.append(f)
    order = {f: i for i, f in enumerate(files)}
    chosen.sort(key=lambda u: (category(render, u.path), order[u.path]))
    for u, slot in zip(chosen, empty):
        u.slot = slot
    plan.uploads = chosen
    return plan
