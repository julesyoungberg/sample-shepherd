"""New recordings on the device: copy them to the computer, then sort them on the device.

`copy_new` downloads each recording in [recordings] device_dir that isn't in the index yet into
[recordings] local_dir, and adds it to the index (local_dir/recordings.csv, keyed by the
device's content hash and size, so a recording that moves or gets renamed isn't copied twice;
the hash alone is only 32 bits).

The categories come from a Fourier build that has local_dir as a library folder: `plan_moves`
looks each recording up in the master's manifest.json and moves it, under the same name, into
[recordings] sorted_dir/<CATEGORY>/<subfolders>. The device finds a project's samples by
content, so a move keeps projects working, where a delete or a copy-and-rename may not.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from sample_shepherd.sync.device import Device, DeviceError
from sample_shepherd.util import AppendLog, estimate_seconds, fmt_bytes, fmt_duration, read_csv

INDEX = "recordings.csv"
HEADER = ["device_path", "hash", "size", "file", "copied"]


@dataclass
class Move:
    device_path: str
    to: str              # the device path it moves to; "" when it stays
    reason: str          # why it stays, or the category it goes to


def device_files(dev: Device, device_dir: str, sorted_dir: str):
    """(path, Entry) for each recording under device_dir, leaving out what's already sorted."""
    skip = sorted_dir.rstrip("/") + "/"
    for path, e in dev.walk(device_dir):
        if not path.startswith(skip):
            yield path, e


def key(h: str, size) -> str:
    return f"{h}:{'' if size is None else size}"


def load_index(local_dir: Path) -> dict[str, dict[str, str]]:
    """key(hash, size) -> its index row."""
    p = Path(local_dir) / INDEX
    return {key(r["hash"], r["size"]): r for r in read_csv(p)} if p.exists() else {}


def free_name(local_dir: Path, name: str, h: str) -> Path:
    """<name>.wav, or <name> <hash>.wav when another recording has that name: the device can
    reuse a name once the first recording has moved away."""
    p = local_dir / f"{name}.wav"
    return p if not p.exists() else local_dir / f"{name} {h[:8]}.wav"


def copy_new(dev: Device, device_dir: str, sorted_dir: str, local_dir: Path, dry_run: bool, transfer,
             out=print) -> int:
    """Copy each recording the index doesn't have; return how many (would be) copied."""
    local_dir = Path(local_dir)
    index = load_index(local_dir)
    new, no_hash = [], 0
    for path, e in device_files(dev, device_dir, sorted_dir):
        if not e.hash:
            no_hash += 1    # nothing to tell it apart by once it moves, so it'd be copied again
        elif key(e.hash, e.size) not in index:
            new.append((path, e))
            index[key(e.hash, e.size)] = {}      # the same recording twice in the folder: copy it once
    if no_hash:
        out(f"skipped {no_hash} recordings the device gave no content hash for")
    size = sum(e.size or 0 for _, e in new)
    est = estimate_seconds(size, len(new), transfer.bytes_per_second, transfer.seconds_per_call)
    out(f"{len(new)} new recordings to copy to {local_dir} ({fmt_bytes(size)}, about {fmt_duration(est)})")
    if dry_run or not new:
        for path, _ in new:
            out(f"  would copy {path}")
        return len(new)
    local_dir.mkdir(parents=True, exist_ok=True)
    with AppendLog(local_dir / INDEX, HEADER) as log:
        for path, e in new:
            # a fresh folder each time, since the download takes the device's name and could
            # replace a file there; the rename into place never does
            with tempfile.TemporaryDirectory(prefix=".download-", dir=local_dir) as tmp:
                dev.download(path, Path(tmp))
                got = [p for p in Path(tmp).iterdir() if p.is_file()]
                if len(got) != 1:
                    raise DeviceError(f"{path}: expected one downloaded file, found {[p.name for p in got]}")
                dest = free_name(local_dir, e.name, e.hash)
                if dest.exists():
                    raise DeviceError(f"{path}: {dest.name} and the name with its hash are both taken")
                shutil.move(got[0], dest)
            log.write(path, e.hash, "" if e.size is None else e.size, dest.name, dt.datetime.now().isoformat(timespec="seconds"))
            out(f"  {path} -> {dest.name}")
    return len(new)


def categories(master: Path) -> dict[Path, str]:
    """Each library file the master took, by absolute path, to CATEGORY/<out's folders>."""
    try:
        m = json.loads((Path(master) / "manifest.json").read_text(encoding="utf-8"))
        roots = [Path(r).expanduser() for r in m.get("src_roots", [])]
        found = {}
        for cat, c in m["categories"].items():
            for e in (c or {}).get("entries") or []:
                root = roots[e.get("src_root", 0)] if roots else Path("/")
                found[(root / e["src"]).resolve()] = str(PurePosixPath(cat, e["out"]).parent)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        raise ValueError(f"{master}: no readable Fourier master manifest.json ({e!r})") from None
    return found


def plan_moves(dev: Device, device_dir: str, sorted_dir: str, local_dir: Path, master: Path) -> list[Move]:
    """Where each recording still in device_dir goes, or why it stays."""
    index, cats = load_index(Path(local_dir)), categories(master)
    taken: set[str] = set()
    moves = []
    for path, e in device_files(dev, device_dir, sorted_dir):
        row = index.get(key(e.hash, e.size)) if e.hash else None
        cat = cats.get((Path(local_dir) / row["file"]).resolve()) if row else None
        if not row:
            moves.append(Move(path, "", "not copied to the computer yet (run `recordings copy`)"))
        elif not cat:
            moves.append(Move(path, "", "not in the master: build it with the recordings folder as a source"))
        else:
            to = f"{sorted_dir.rstrip('/')}/{cat}/{e.name}"
            if to in taken or _exists(dev, to):
                moves.append(Move(path, "", f"{to} is taken"))
            else:
                taken.add(to)
                moves.append(Move(path, to, cat))
    return moves


def _exists(dev: Device, path: str) -> bool:
    folder, name = path.rsplit("/", 1)
    try:
        return any(e.name == name for e in dev.ls(folder or "/"))
    except DeviceError:     # the folder isn't there yet
        return False


def apply_moves(dev: Device, moves: list[Move], out=print) -> int:
    """Make the folders and move; stop at the first failure. Return how many moved."""
    known: dict[str, set[str]] = {}     # folder -> names in it, read once
    done = 0
    for m in moves:
        if not m.to:
            continue
        parent = ""
        # one level at a time and only when missing, as run_sync does
        for part in m.to.strip("/").split("/")[:-1]:
            cur = f"{parent}/{part}"
            if parent not in known:
                known[parent] = {e.name for e in dev.ls(parent or "/") if e.kind == "D"}
            if part not in known[parent]:
                dev.mkdir(cur)
                known[parent].add(part)
                known[cur] = set()
            parent = cur
        dev.rename(m.device_path, m.to)
        done += 1
        out(f"  {m.device_path} -> {m.to}")
    return done
