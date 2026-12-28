"""Plan a sync: compare the device listing, the samples projects use, and an export
(a rendered folder), and write what to upload and what to delete as a CSV you can read
and edit before anything touches the device.

Rules:
- Upload every export file whose device path isn't on the device yet. Never overwrite.
- Delete only candidates you asked for: files under the synced folders that aren't in the
  export (--prune), and/or the paths in a replace list (--replace).
- Never delete a sample a project uses, matched by path (case-insensitive) or by the
  device's content hash; never delete under a protected path; never delete with no
  project-usage list at all.
- Rename (or move) a device file instead of uploading its new path, when the old and new
  masters' manifests name the same sample under the old and new file names, the old name is
  on the device once under the synced folders, and the sizes match. Names and sizes alone
  can't tell two same-length loops apart once a folder's numbering shifts, so without the
  manifests it's an upload. A sample a project uses stays where it is, and its new copy
  isn't uploaded (excluded-upload), so the device never holds both.
- A device path the export still has can hold another sample now: Fourier gives a name to a
  new sample once its owner moved out of the folder or was dropped. When the manifests show
  that, the old file is renamed aside first (name_old), then moved to its sample's new path
  or, with --prune, deleted after the uploads; the path's new sample is uploaded or moved
  in. Setting every such file aside before any other rename means no rename waits on
  another, swaps included. If a project uses the old file, it stays and the new sample
  isn't uploaded there (excluded-upload).

A row's id is its number in the plan CSV, counting from 1 after the header. Editing a plan
by id can only turn an upload, delete or rename off (excluded-upload, excluded-delete,
excluded-rename) and back on, so it never adds work the plan didn't choose.
"""
from __future__ import annotations

import collections
import filecmp
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from sample_shepherd.sync.listing import Listed
from sample_shepherd.sync.projects import UsedSample
from sample_shepherd.util import read_csv, write_csv

HEADER = ["action", "device_path", "local_path", "size", "reason", "hash", "to"]
AUDIO = (".wav", ".aif", ".aiff", ".flac")
ACTIONS = ("upload", "delete", "rename")
# the device's size against the export file's: elektroid-cli rounds to 4 significant digits,
# and the device may not keep the WAV header. shortcut: 2% is a guess not yet checked against
# a real listing; a looser match only means an upload instead of a rename.
SIZE_SLACK = 0.02
ASIDE = "makes way for another sample"
NAME_MAX = 32          # the Digitakt's file name limit, for names set aside
EXCLUDED = "excluded-"


@dataclass
class PlanRow:
    action: str        # upload | delete | rename | skip-exists | keep-used | keep-protected
                       # | skip-missing | excluded-upload | excluded-delete | excluded-rename
    device_path: str
    local_path: str = ""
    size: int | None = None
    reason: str = ""
    hash: str = ""     # the device's content hash from the listing (delete/keep/rename rows)
    to: str = ""       # a rename's new device path

    def as_list(self) -> list:
        return [self.action, self.device_path, self.local_path, "" if self.size is None else self.size,
                self.reason, self.hash, self.to]


class PlanError(ValueError):
    pass


# Letters g_str_to_ascii spells out rather than dropping an accent from.
_TO_ASCII = {"ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ø": "o", "Ø": "O", "đ": "d",
             "Đ": "D", "ł": "l", "Ł": "L", "þ": "th", "Þ": "TH", "–": "-", "—": "-", "‘": "'",
             "’": "'", "“": '"', "”": '"', "…": "..."}


def device_form(path: str) -> str:
    """A path as an Elektron device stores it. Elektroid sends the whole path in CP1252
    (connectors/elektron.c, elektron_get_cp1252). When any character can't be, the whole path
    goes through g_str_to_ascii instead: accents dropped (a decomposed "o" + diaeresis is "o"),
    a few letters spelled out, anything else "?"."""
    try:
        path.encode("cp1252")
        return path
    except UnicodeEncodeError:
        pass
    out = []
    for c in path:
        if c.isascii():
            out.append(c)
        elif c in _TO_ASCII:
            out.append(_TO_ASCII[c])
        else:
            base = "".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x))
            out.append(base if base.isascii() else "?")
    return "".join(out)


def norm(path: str) -> str:
    """A path as the device compares it: in its stored form (device_form), letter case aside."""
    return "/" + device_form(path.strip().strip("/")).lower()


def join(dest: str, rel: str) -> str:
    return "/" + "/".join(p for p in (dest.strip("/"), rel.strip("/")) if p)


class Guard:
    """Why a delete must not happen, checked at plan time and again before each delete at
    sync time (a plan CSV can be hand-edited or stale): a protected path, a path a project
    uses, or the content hash of a sample a project uses (a renamed or moved copy)."""

    def __init__(self, used: list[UsedSample], protected=()):
        self.paths = {norm(u.path) for u in used if u.path}
        self.hashes = {u.hash.lower() for u in used if u.hash}
        self.protected = [norm(p).rstrip("/") for p in protected]

    def protected_path(self, path: str) -> bool:
        key = norm(path)
        return any(key == pp or key.startswith(pp + "/") for pp in self.protected)

    def refusal(self, path: str, hash: str | None, need_hash: bool = False) -> str | None:
        if self.protected_path(path):
            return "protected path"
        if norm(path) in self.paths:
            return "a project uses it"
        if hash and hash.lower() in self.hashes:
            return "same content hash as a sample a project uses"
        if need_hash and not hash:
            return "no content hash to check against the projects' samples (make the plan again)"
        return None


def export_files(render: Path, folders: list[str] | None) -> list[tuple[Path, str]]:
    """[(local file, its path relative to render without extension)] for the chosen folders."""
    render = Path(render)
    if not render.is_dir():
        raise PlanError(f"export folder not found: {render}")
    tops = folders or sorted(p.name for p in render.iterdir() if p.is_dir())
    out = []
    for top in tops:
        d = render / top
        if not d.is_dir():
            raise PlanError(f"folder {top!r} is not in {render}")
        for dp, _, fs in os.walk(d):
            for n in sorted(fs):
                if n.lower().endswith(AUDIO) and not n.startswith("."):
                    p = Path(dp) / n
                    rel = p.relative_to(render).with_suffix("")
                    out.append((p, rel.as_posix()))
    return sorted(out, key=lambda t: t[1])


def make_plan(listing: list[Listed], used: list[UsedSample] | None, render: Path | None = None,
              folders: list[str] | None = None, dest: str = "/", prune: bool = False,
              replace: list[str] | None = None, protected: list[str] = (),
              renamed: dict[str, str] | None = None, moves_from: Path | None = None) -> list[PlanRow]:
    """`renamed` is old file name -> new file name ("" if dropped), lowercase, from the
    masters' manifests (organize.manifest.renames). Only those pairs can be renames.
    `moves_from`: the export the device's files were synced from. A device file in the
    synced folders is moved, not uploaded again, when its name is once in the export and
    once on the device, and its file in `moves_from` has the same bytes as the export's:
    a name alone can stand for new audio (a re-split track's loop keeps its name)."""
    on_device = {norm(r.path): r for r in listing}
    exact = {r.path: r for r in listing}    # on_device keeps one of two case-only twins; this keeps both
    rows: list[PlanRow] = []
    export_paths: set[str] = set()
    tops: list[str] = []

    if render is not None:
        files = export_files(render, folders)
        tops = sorted({rel.split("/")[0] for _, rel in files}) if not folders else folders
        for local, rel in files:
            dpath = join(dest, rel)
            if norm(dpath) in export_paths:
                raise PlanError(f"two export files would be {device_form(dpath)!r} on the device "
                                f"(names differ only in letter case or accents); rename one")
            export_paths.add(norm(dpath))
            size = local.stat().st_size
            if norm(dpath) in on_device:
                rows.append(PlanRow("skip-exists", dpath, str(local), size, "already on the device"))
            else:
                rows.append(PlanRow("upload", dpath, str(local), size))

    roots = [norm(join(dest, t)) + "/" for t in tops]
    if moves_from is not None:
        renamed = {**_same_bytes(rows, listing, roots, dest, moves_from, folders), **(renamed or {})}
    if used and renamed:
        guard = Guard(used, protected)
        olds = _set_aside(rows, on_device, guard, renamed, export_paths)
        set_aside = {norm(a.device_path) for a in rows if a.reason == ASIDE}
        olds += [(_old_name(norm(r.path).rpartition("/")[2], renamed), r) for r in listing
                 if any(norm(r.path).startswith(root) for root in roots) and norm(r.path) not in set_aside]
        _renames(rows, olds, guard, export_paths, renamed)
        moved_out = {norm(r.device_path) for r in rows if r.action == "rename"}
        for a in [r for r in rows if r.reason == ASIDE and norm(r.to) not in moved_out]:
            if prune:       # its sample is gone from the export: deleted once the uploads are in
                rows.append(PlanRow("delete", a.to, "", a.size, "set aside, its sample isn't in the export", a.hash))

    candidates: dict[str, str] = {}
    if prune:
        if render is None:
            raise PlanError("--prune needs an export folder to compare with")
        for r in listing:
            key = norm(r.path)
            if any(key.startswith(root) for root in roots) and key not in export_paths:
                candidates.setdefault(r.path, "in a synced folder but not in the export")
    for p in replace or []:
        if p not in exact and norm(p) in on_device:
            p = on_device[norm(p)].path
        candidates.setdefault(p, "in the replace list")

    if candidates:
        if used is None:
            raise PlanError("deleting needs the list of samples projects use (--used, from "
                            "`projects used`); without it nothing can be deleted safely")
        if not used:
            raise PlanError("the project-usage list is empty. That would make every sample look "
                            "deletable, so it's refused. Check the backups it was made from")
        guard = Guard(used, protected)
        for path, why in sorted(candidates.items()):
            r = exact.get(path)
            size, h = (r.size, r.hash or "") if r else (None, "")
            no = guard.refusal(path, h)
            if no == "protected path":
                rows.append(PlanRow("keep-protected", path, "", size, no, h))
            elif no:
                rows.append(PlanRow("keep-used", path, "", size, no, h))
            elif r is None:
                rows.append(PlanRow("skip-missing", path, "", None, "not in the device listing"))
            else:
                rows.append(PlanRow("delete", r.path, "", r.size, why, h))
    return rows


def _same_bytes(rows: list[PlanRow], listing: list[Listed], roots: list[str], dest: str,
                old_render: Path, folders: list[str] | None) -> dict[str, str]:
    """name -> name for each export file whose one device copy, by name under the synced
    folders, was synced from a file with the same bytes."""
    old = {norm(join(dest, rel)): p for p, rel in export_files(old_render, folders)}
    name = lambda path: norm(path).rpartition("/")[2]
    local = collections.defaultdict(list)
    for r in rows:
        if r.local_path:
            local[name(r.device_path)].append(Path(r.local_path))
    on_device = collections.defaultdict(list)
    for r in listing:
        if any(norm(r.path).startswith(root) for root in roots):
            on_device[name(r.path)].append(r)
    out = {}
    for n, files in local.items():
        devs = on_device.get(n, [])
        if len(files) == 1 and len(devs) == 1 and (o := old.get(norm(devs[0].path))) \
                and filecmp.cmp(o, files[0], shallow=False):
            out[n] = n
    return out


def _set_aside(rows: list[PlanRow], on_device: dict[str, Listed], guard: Guard,
               renamed: dict[str, str], export_paths: set[str]) -> list[tuple[str, Listed]]:
    """Each `skip-exists` path whose device file the manifests say is another sample becomes
    an upload, after a rename of that file aside (module rules). Returns the set-aside files
    under their old names, for _renames to move on."""
    taken = set(on_device) | export_paths
    aside = []
    for i, row in enumerate(list(rows)):
        if row.action != "skip-exists":
            continue
        d = on_device[norm(row.device_path)]
        name = norm(d.path).rpartition("/")[2]
        if renamed.get(name, name) == name or not d.hash:  # the same sample, or no way to tell;
            continue                                        # sync refuses a rename with no hash
        no = guard.refusal(d.path, d.hash or "")
        if no:
            rows[i] = PlanRow(EXCLUDED + "upload", row.device_path, row.local_path, row.size,
                              f"the device file here is another sample, kept: {no}")
            continue
        folder, _, stem = d.path.rpartition("/")
        stem = stem[:NAME_MAX - 6]
        tmp, k = f"{folder}/{stem}_old", 2
        while norm(tmp) in taken:
            tmp, k = f"{folder}/{stem}_old{k}", k + 1
        taken.add(norm(tmp))
        rows.append(PlanRow("rename", d.path, "", d.size, ASIDE, d.hash or "", tmp))
        rows[i] = PlanRow("upload", row.device_path, row.local_path, row.size,
                          "the device file here is another sample")
        aside.append((name, Listed(tmp, d.size, d.hash)))
    return aside


_SET_ASIDE = re.compile(r"(.+)_old\d*")


def _old_name(name: str, renamed: dict[str, str]) -> str:
    """A device file's name in the old master: a file an earlier sync set aside (name_old)
    counts under its own name, so a fresh plan moves it on instead of uploading it again."""
    m = _SET_ASIDE.fullmatch(name)
    return m.group(1) if m and name not in renamed and m.group(1) in renamed else name


def _renames(rows: list[PlanRow], olds_by_name: list[tuple[str, Listed]], guard: Guard,
             export_paths: set[str], renamed: dict[str, str]) -> None:
    """Turn an upload into a rename (or move) of the device file the masters say is the same
    sample (module rules). `olds_by_name`: the device files under the synced folders, by
    their name in the old master. That name must be there once, so a device file can't
    stand for two samples."""
    olds: dict[str, list[Listed]] = collections.defaultdict(list)
    for name, r in olds_by_name:
        olds[name].append(r)
    new_of = {b: a for a, b in renamed.items() if b}  # names are unique, so this is one to one
    # the export can hold files the new master doesn't (another build's folders): a name in
    # it twice can't say which is the sample
    in_export = collections.Counter(norm(r.device_path).rpartition("/")[2] for r in rows if r.local_path)
    for i, row in enumerate(rows):
        if row.action != "upload":
            continue
        name = norm(row.device_path).rpartition("/")[2]
        if in_export[name] > 1:
            continue
        found = olds.get(new_of.get(name, "\0"), [])
        if len(found) != 1:
            continue
        old = found[0]
        if norm(old.path) in export_paths or not (old.size and row.size) \
                or abs(old.size - row.size) > SIZE_SLACK * row.size:
            continue
        no = guard.refusal(old.path, old.hash or "")
        if no:
            row.action, row.reason = EXCLUDED + "upload", f"on the device as {old.path}, kept: {no}"
            continue
        moved = norm(old.path).rpartition("/")[0] != norm(row.device_path).rpartition("/")[0]
        rows[i] = PlanRow("rename", old.path, row.local_path, old.size, "moved" if moved else "renamed",
                          old.hash or "", row.device_path)
        export_paths.add(norm(old.path))          # renamed, so never a delete candidate


def totals(rows: list[PlanRow], transfer) -> dict[str, int | float]:
    """Counts per action, upload and delete bytes, upload folders, and the estimated time."""
    from sample_shepherd.util import estimate_seconds
    counts = collections.Counter(r.action for r in rows)
    up = [r for r in rows if r.action == "upload"]
    dl = [r for r in rows if r.action == "delete"]
    rn = [r for r in rows if r.action == "rename"]
    up_bytes = sum(r.size or 0 for r in up)
    folders = {r.device_path.rsplit("/", 1)[0] for r in up}
    est = estimate_seconds(up_bytes, len(up) + len(folders) * 2 + len(dl) + len(rn), transfer.bytes_per_second,
                           transfer.seconds_per_call)
    return {"upload": len(up), "upload_bytes": up_bytes, "folders": len(folders),
            "delete": len(dl), "delete_bytes": sum(r.size or 0 for r in dl), "rename": len(rn),
            **{k: counts[k] for k in ("skip-exists", "keep-used", "keep-protected", "skip-missing")},
            "excluded": sum(n for a, n in counts.items() if a.startswith(EXCLUDED)),
            "est_seconds": est}


def summarize(rows: list[PlanRow], transfer) -> str:
    from sample_shepherd.util import fmt_bytes, fmt_duration
    t = totals(rows, transfer)
    lines = [f"upload {t['upload']} files ({fmt_bytes(t['upload_bytes'])}) into {t['folders']} folders",
             f"delete {t['delete']} files (about {fmt_bytes(t['delete_bytes'])})"]
    if t["rename"]:
        lines.append(f"rename {t['rename']} files in place")
    for k in ("skip-exists", "keep-used", "keep-protected", "skip-missing", "excluded"):
        if t[k]:
            lines.append(f"{k}: {t[k]}")
    lines.append(f"estimated time: about {fmt_duration(t['est_seconds'])} "
                 f"(at {transfer.bytes_per_second / 1024:.0f} KiB/s + {transfer.seconds_per_call} s per call)")
    return "\n".join(lines)


def ordered(rows: list[PlanRow]) -> list[PlanRow]:
    """Renames (files set aside first), uploads, then deletes, then everything else; by
    device path within each."""
    order = {"rename": 0, "upload": 1, "delete": 2}
    return sorted(rows, key=lambda r: (order.get(r.action, 3), r.reason != ASIDE, r.device_path))


def write_plan(rows: list[PlanRow], out: Path) -> None:
    write_csv(out, HEADER, (r.as_list() for r in ordered(rows)))


def save_plan(rows: list[PlanRow], out: Path) -> None:
    """Write rows in their current order, so ids stay the same after an edit."""
    write_csv(out, HEADER, (r.as_list() for r in rows))


def set_excluded(rows: list[PlanRow], ids: list[int], excluded: bool) -> None:
    """Turn upload/delete rows off (excluded) or back on, by id. Checks every id before
    changing any, so a bad id leaves the plan as it was."""
    for i in ids:
        if not 1 <= i <= len(rows):
            raise PlanError(f"no row {i}: the plan has {len(rows)} rows")
        action = rows[i - 1].action.removeprefix(EXCLUDED)
        if action not in ACTIONS:
            raise PlanError(f"row {i} is {rows[i - 1].action}: only upload, delete and rename rows can be "
                            f"excluded or included")
    for i in ids:
        r = rows[i - 1]
        base = r.action.removeprefix(EXCLUDED)
        r.action = EXCLUDED + base if excluded else base


def load_plan(path: Path) -> list[PlanRow]:
    rows = []
    for r in read_csv(path):
        rows.append(PlanRow(r["action"], r["device_path"], r.get("local_path", ""),
                            int(r["size"]) if r.get("size") else None, r.get("reason", ""),
                            (r.get("hash") or "").lower(), r.get("to") or ""))
    return rows


def load_replace(path: Path) -> list[str]:
    """Paths from a CSV with a `path` (or `+Drive path`) column; with a `status` column, only
    SAFE rows (the delete_list.py format)."""
    out = []
    for r in read_csv(path):
        p = r.get("path") or r.get("+Drive path")
        if not p:
            raise PlanError(f"{path}: needs a 'path' or '+Drive path' column")
        if "status" in r and r["status"] != "SAFE":
            continue
        out.append(p)
    return out
