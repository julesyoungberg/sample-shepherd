"""The device interface every sync backend implements, and the backend registry.

A backend is a small class: list what's connected, list/mkdir/upload/delete on the sample
storage, and list/download projects. Everything above it (backup, used-sample lists,
planning, the resumable sync) is shared. To add a device family, see docs/adding-a-device.md.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


class DeviceError(RuntimeError):
    pass


@dataclass(frozen=True)
class DeviceInfo:
    number: str        # how the backend addresses it (elektroid-cli: 0 is the computer, 1 the first device)
    id: str
    name: str


@dataclass(frozen=True)
class Entry:
    kind: str          # "D" folder, "F" file
    name: str
    size: int | None   # bytes; approximate when the backend prints rounded sizes
    hash: str | None   # backend-specific content hash, lowercase hex, if it has one


@dataclass(frozen=True)
class ProjectSlot:
    slot: str
    name: str
    size: int | None
    valid: bool = True  # the backend says the slot holds data


@dataclass(frozen=True)
class Storage:
    name: str          # e.g. "+Drive"
    size: int          # bytes, each approximate when the backend prints rounded sizes
    used: int
    free: int


class Device(ABC):
    """One connected device. Methods raise DeviceError on failure."""

    #: file suffix of a downloaded project backup (e.g. ".dt2prj")
    project_suffix: str = ""
    #: how a sample's name appears on the device: True if the extension is dropped on upload
    strips_extension: bool = True

    def describe(self, op: str) -> str:
        """How the backend would carry out a read-only `op` ("list_devices", "info",
        "list_projects"), for --dry-run output. Must not touch the device."""
        return op

    @abstractmethod
    def list_devices(self) -> list[DeviceInfo]: ...

    def info(self) -> dict[str, object]:
        """What the device supports: at least {"filesystems": [...]}, when the backend knows."""
        return {"filesystems": []}

    def storage(self) -> list[Storage]:
        """Size, used and free space of each storage, when the backend knows."""
        return []

    @abstractmethod
    def ls(self, path: str, strict: bool = False) -> list[Entry]:
        """List one folder of the sample storage. Raises DeviceError if it doesn't exist, and
        with strict, if any line of the backend's output can't be read."""

    @abstractmethod
    def mkdir(self, path: str) -> None:
        """Create a folder (and its parents) on the sample storage."""

    @abstractmethod
    def upload(self, local: Path, dest_dir: str) -> None:
        """Upload one file into a sample-storage folder. Must never overwrite."""

    @abstractmethod
    def delete(self, path: str) -> None:
        """Delete one sample-storage file."""

    def rename(self, old: str, new: str) -> None:
        """Rename a sample on the device, never replacing an existing file."""
        raise DeviceError(f"{type(self).__name__} can't rename files")

    def download(self, path: str, dest_dir: Path) -> None:
        """Download one sample-storage file into dest_dir as a WAV. Backends may replace a
        file of the same name there, so callers give an empty folder."""
        raise DeviceError(f"{type(self).__name__} can't download samples")

    def remove_dir(self, path: str) -> None:
        """Remove a sample-storage folder. Backends may delete what it holds too, so callers
        check it's empty first (remove_if_empty)."""
        raise DeviceError(f"{type(self).__name__} can't remove folders")

    @abstractmethod
    def list_projects(self) -> list[ProjectSlot]: ...

    @abstractmethod
    def download_project(self, slot: str, dest_dir: Path) -> Path:
        """Download one project into dest_dir; return the file written."""

    def walk(self, root: str = "/", progress=None):
        """Yield (path, Entry) for every file under root, depth first, read-only.
        `progress` is called after each folder with folders read, folders found so far
        (read or still to read) and the bytes of the files listed so far."""
        stack, read, size = [root], 0, 0
        while stack:
            d = stack.pop()
            read += 1
            for e in self.ls(d):
                p = d.rstrip("/") + "/" + e.name
                if e.kind == "D":
                    stack.append(p)
                else:
                    size += e.size or 0
                    yield p, e
            if progress:
                progress(read, read + len(stack), size)


def remove_if_empty(dev: Device, root: str, dry_run: bool) -> str:
    """Remove root and the folders under it when none of them holds a file; say what happened.
    Each folder is listed again right before it goes, deepest first, since Elektroid deletes a
    folder with everything in it."""
    # strict: a line that doesn't parse could be a file, and the folder would look empty
    try:
        dev.ls(root, strict=True)
    except DeviceError as e:
        if "No such file" in str(e):
            return f"{root}: not on the device"
        raise
    dirs, files, stack = [], 0, [root]
    while stack:
        d = stack.pop()
        dirs.append(d)
        for e in dev.ls(d, strict=True):
            if e.kind == "D":
                stack.append(d.rstrip("/") + "/" + e.name)
            else:
                files += 1
    if files:
        return f"{root}: holds {files} file{'s' * (files != 1)}, kept"
    if dry_run:
        return f"would remove {root} ({len(dirs)} empty folder{'s' * (len(dirs) != 1)})"
    for d in sorted(dirs, key=lambda d: d.count("/"), reverse=True):
        if dev.ls(d, strict=True):
            return f"{root}: {d} is no longer empty, stopped"
        dev.remove_dir(d)
    return f"removed {root}"


def get_backend(cfg) -> Device:
    """The configured backend for the configured device."""
    if cfg.device_backend == "elektron":
        from sample_shepherd.sync.elektron import ElektronDevice
        return ElektronDevice(cli=cfg.elektroid_cli, device=cfg.device_id)
    raise DeviceError(f"unknown device backend {cfg.device_backend!r} (known: elektron)")
