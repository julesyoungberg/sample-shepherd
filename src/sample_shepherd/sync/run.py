"""Carry out a sync plan on the device: resumable, logged, uploads before deletes.

Every action is appended to a log CSV as it happens. A rerun with the same log skips what's
done, so a stopped sync (unplugged cable, closed laptop) just continues.

Renames (and moves to another folder) run first. Each is checked again like a delete (a
project may have started using the file since the plan), never replaces a file already at
the new path, and is skipped when the old file is gone. The first rename within a folder and
the first move to another folder are each checked on the device (there at the new path, gone
from the old), and a failure there stops the sync: neither has been tried on every device,
and a wrong result would repeat. A file set aside to free its path (plan's ASIDE) that fails
or is refused stops the sync too, before anything that needs that path runs.

Deletes run only after every upload in the plan has succeeded (the replacements are on the
device first), and each delete is checked again, as `plan` checks it: protected paths, paths
a project uses, and content hashes of samples a project uses. A delete row with no hash is
refused, since a hand-added row can't be checked for a renamed copy of a used sample.

`stop` is checked between files, never during one: stopping elektroid-cli mid-transfer could
leave a partial file on the device.
"""
from __future__ import annotations

import time
from pathlib import Path

from sample_shepherd.sync.device import Device, DeviceError
from sample_shepherd.sync.plan import ASIDE, Guard, PlanRow, norm
from sample_shepherd.sync.projects import UsedSample
from sample_shepherd.util import AppendLog, StopRequested, fmt_bytes, fmt_duration

LOG_HEADER = ["action", "device_path", "local_path", "size", "seconds", "result"]
DONE = {"ok", "skipped-exists"}
MAX_FAILURES = 20


class SyncStopped(RuntimeError):
    pass


# Later renames and uploads target the path a set-aside rename frees; run with it still taken,
# they'd log skipped-exists (done) and a rerun would never retry them.
_ASIDE_STOP = ("a file couldn't be set aside, and later steps need its path free: stopping. "
               "Rerun with the same log to retry it")


def _done(log: AppendLog) -> set[tuple[str, str]]:
    return {(r["action"], norm(r["device_path"])) for r in log.rows if r.get("result") in DONE}


def run_sync(device: Device, rows: list[PlanRow], log_path: Path, used: list[UsedSample] | None,
             do_delete: bool, out=print, clock=time.monotonic, protected=(),
             stop=lambda: False, progress=lambda done, total, sent, eta_s: None) -> dict[str, int]:
    """`progress` is called after each upload with files done and to do this run, bytes sent,
    and the estimated seconds left (None until something is sent)."""
    renames = [r for r in rows if r.action == "rename"]
    uploads = [r for r in rows if r.action == "upload"]
    deletes = [r for r in rows if r.action == "delete"] if do_delete else []
    if deletes and not used:
        raise SyncStopped("deleting needs a non-empty project-usage list (--used)")
    if renames and not used:
        raise SyncStopped("renaming needs a non-empty project-usage list (--used)")
    guard = Guard(used or [], protected)
    stats = {"renamed": 0, "uploaded": 0, "deleted": 0, "skipped": 0, "refused": 0, "failed": 0, "already_done": 0}

    with AppendLog(log_path, LOG_HEADER) as log:
        done = _done(log)
        todo = [r for r in uploads if ("upload", norm(r.device_path)) not in done]
        stats["already_done"] += len(uploads) - len(todo)
        total = sum(r.size or 0 for r in todo)
        out(f"uploads: {len(todo)} to do ({fmt_bytes(total)}), {len(uploads) - len(todo)} already done")
        known: dict[str, set[str]] = {}
        t0, sent, last = clock(), 0, clock()

        def names_in(folder: str) -> set[str]:
            """Names in a device folder, creating it (and its parents) if it's missing. A
            folder counts as missing only when its parent's listing lacks it: any other ls
            failure is an error, never an empty folder (that would skip the overwrite check)."""
            if folder in known:
                return known[folder]
            if "/" not in known:
                known["/"] = {e.name for e in device.ls("/")}
            parent = "/"
            for part in [p for p in folder.strip("/").split("/") if p]:
                cur = parent.rstrip("/") + "/" + part
                if cur not in known:
                    if part in known[parent]:
                        known[cur] = {e.name for e in device.ls(cur)}
                    else:
                        device.mkdir(cur)
                        known[parent].add(part)
                        known[cur] = set()
                parent = cur
            return known[parent]

        todo_r = [r for r in renames if ("rename", norm(r.device_path)) not in done]
        stats["already_done"] += len(renames) - len(todo_r)
        if renames:
            out(f"renames: {len(todo_r)} to do, {len(renames) - len(todo_r)} already done")
        checked: set[bool] = set()        # kinds the device has shown to work: moved or not
        for r in todo_r:
            if stop():
                raise StopRequested
            no = guard.refusal(r.device_path, r.hash, need_hash=True)
            if no:
                log.write("rename", r.device_path, r.to, r.size or "", "", f"refused: {no}")
                out(f"refused rename {r.device_path}: {no}")
                stats["refused"] += 1
                if r.reason == ASIDE:
                    raise SyncStopped(_ASIDE_STOP)
                continue
            folder, _, old = r.device_path.rpartition("/")
            new_folder, _, new = r.to.rpartition("/")
            folder, new_folder = folder or "/", new_folder or "/"
            t = clock()
            try:
                if not new:
                    raise DeviceError(f"no new path for {r.device_path}")
                present = names_in(folder)
                parent, _, leaf = new_folder.rpartition("/")
                # no folder made for a file that's gone; a move that went through before a
                # dropped connection still shows as done (skipped-exists)
                target = names_in(new_folder) if old in present or new_folder == "/" \
                    or leaf in names_in(parent or "/") else set()
                if new in target or old not in present:
                    why = "skipped-exists" if new in target else "skipped-missing"
                    log.write("rename", r.device_path, r.to, r.size or "", "", why)
                    if why == "skipped-missing":
                        out(f"skipped rename {r.device_path}: it's gone from the device; the next plan uploads {r.to}")
                    stats["skipped"] += 1
                    continue
                device.rename(r.device_path, r.to)
            except DeviceError as e:
                stats["failed"] += 1
                log.write("rename", r.device_path, r.to, r.size or "", round(clock() - t, 1), f"FAILED {e}"[:300])
                out(f"FAIL rename {r.device_path}: {e}")
                if r.reason == ASIDE:
                    raise SyncStopped(_ASIDE_STOP) from None
                if (folder != new_folder) not in checked:
                    raise SyncStopped(f"the first {'move' if folder != new_folder else 'rename'} failed: "
                                      f"stopping before any other rename") from None
                if stats["failed"] >= MAX_FAILURES:
                    raise SyncStopped(f"{MAX_FAILURES} failures, stopping. Rerun to resume.") from None
                continue
            present.discard(old)
            target.add(new)
            if (folder != new_folder) not in checked:
                there = {e.name for e in device.ls(new_folder)}
                left = {e.name for e in device.ls(folder)}
                if new not in there or old in left:
                    log.write("rename", r.device_path, r.to, r.size or "", round(clock() - t, 1),
                              "FAILED the device doesn't show the move")
                    raise SyncStopped(f"moved {r.device_path} to {r.to}, but the device shows it "
                                      f"{'still at the old path' if old in left else 'missing'}: "
                                      f"stopping before any other rename")
                checked.add(folder != new_folder)
            stats["renamed"] += 1
            log.write("rename", r.device_path, r.to, r.size or "", round(clock() - t, 1), "ok")

        def report(n: int) -> None:
            left = round((len(todo) - n) * (clock() - t0) / n) if sent else None
            progress(n, len(todo), sent, left)

        for i, r in enumerate(todo, 1):
            if i > 1:
                report(i - 1)          # here, not at the loop's end, so skips and failures count too
            if stop():
                raise StopRequested
            folder, _, name = r.device_path.rpartition("/")
            folder = folder or "/"
            t = clock()
            try:
                present = names_in(folder)
                if name in present:
                    log.write("upload", r.device_path, r.local_path, r.size or "", "", "skipped-exists")
                    stats["skipped"] += 1
                    continue
                if not Path(r.local_path).is_file():
                    raise DeviceError(f"local file missing: {r.local_path}")
                device.upload(Path(r.local_path), folder)
            except DeviceError as e:
                stats["failed"] += 1
                log.write("upload", r.device_path, r.local_path, r.size or "", round(clock() - t, 1), f"FAILED {e}"[:300])
                out(f"FAIL {r.device_path}: {e}")
                if stats["failed"] >= MAX_FAILURES:
                    raise SyncStopped(f"{MAX_FAILURES} failures, stopping. Rerun to resume.") from None
                continue
            present.add(name)
            sent += r.size or 0
            stats["uploaded"] += 1
            log.write("upload", r.device_path, r.local_path, r.size or "", round(clock() - t, 1), "ok")
            now = clock()
            if now - last >= 60 or i == len(todo):
                last = now
                el = now - t0
                rate = sent / el if el > 0 else 0
                left = (len(todo) - i) * el / i
                out(f"{i}/{len(todo)} files, {fmt_bytes(sent)}, {fmt_duration(el)} elapsed, "
                    f"~{fmt_duration(left)} left ({rate / 1024:.0f} KiB/s measured), {stats['failed']} failures")

        if todo:
            report(len(todo))
        if not deletes:
            return stats
        failed_uploads = [r for r in uploads if ("upload", norm(r.device_path)) not in _done(log)]
        if failed_uploads:
            out(f"deletes skipped: {len(failed_uploads)} uploads aren't done yet, and the "
                f"replacements must be on the device first. Rerun to retry them.")
            return stats

        todo_d = [r for r in deletes if ("delete", norm(r.device_path)) not in done]
        stats["already_done"] += len(deletes) - len(todo_d)
        out(f"deletes: {len(todo_d)} to do, {len(deletes) - len(todo_d)} already done")
        for r in todo_d:
            if stop():
                raise StopRequested
            no = guard.refusal(r.device_path, r.hash, need_hash=True)
            if no:
                log.write("delete", r.device_path, "", r.size or "", "", f"refused: {no}")
                out(f"refused delete {r.device_path}: {no}")
                stats["refused"] += 1
                continue
            t = clock()
            try:
                device.delete(r.device_path)
            except DeviceError as e:
                stats["failed"] += 1
                log.write("delete", r.device_path, "", r.size or "", round(clock() - t, 1), f"FAILED {e}"[:300])
                out(f"FAIL delete {r.device_path}: {e}")
                if stats["failed"] >= MAX_FAILURES:
                    raise SyncStopped(f"{MAX_FAILURES} failures, stopping. Rerun to resume.") from None
                continue
            stats["deleted"] += 1
            log.write("delete", r.device_path, "", r.size or "", round(clock() - t, 1), "ok")
    return stats
