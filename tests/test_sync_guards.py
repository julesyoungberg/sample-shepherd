"""sync is the last guard before an irreversible delete, so it re-checks every delete row
the way plan does, even when the plan CSV was hand-edited or is stale."""
import pytest

from sample_shepherd.sync.device import Device, DeviceError, Entry
from sample_shepherd.sync.plan import ASIDE, PlanRow
from sample_shepherd.sync.projects import UsedSample
from sample_shepherd.sync.run import run_sync
from sample_shepherd.util import StopRequested, read_csv


class MemoryDevice(Device):
    def __init__(self, files):
        self.files = dict(files)      # path -> hash
        self.deleted = []

    def list_devices(self): return []
    def ls(self, path):
        pre = path.rstrip("/") + "/"
        names = {p[len(pre):].split("/")[0] for p in self.files if p.startswith(pre)}
        if not names and path != "/":
            raise DeviceError("No such file or directory")
        return [Entry("F", n, 1, None) for n in sorted(names)]
    def mkdir(self, path): pass
    def upload(self, local, dest_dir): raise AssertionError("no uploads here")
    def delete(self, path):
        self.files.pop(path)
        self.deleted.append(path)
    def list_projects(self): return []
    def download_project(self, slot, dest_dir): raise AssertionError


def test_hand_edited_deletes_are_rechecked(tmp_path):
    dev = MemoryDevice({"/!!!RECORDINGS!!!/take1": "00000001", "/old/BD copy": "deadbeef",
                        "/old/no hash": "", "/old/really old": "00000002"})
    rows = [
        PlanRow("delete", "/!!!RECORDINGS!!!/take1", hash="00000001"),   # protected
        PlanRow("delete", "/old/BD copy", hash="DEADBEEF"),             # a used sample's content
        PlanRow("delete", "/old/no hash"),                              # can't be checked
        PlanRow("delete", "/01_kicks/bd 01", hash="00000009"),          # used by path (case aside)
        PlanRow("delete", "/old/really old", hash="00000002"),          # fine
    ]
    used = [UsedSample("/01_KICKS/BD 01", 100, "deadbeef")]
    stats = run_sync(dev, rows, tmp_path / "log.csv", used, do_delete=True, out=lambda m: None,
                     protected=["/!!!RECORDINGS!!!"])
    assert dev.deleted == ["/old/really old"]
    assert stats["refused"] == 4 and stats["deleted"] == 1
    results = {r["device_path"]: r["result"] for r in read_csv(tmp_path / "log.csv")}
    assert results["/!!!RECORDINGS!!!/take1"] == "refused: protected path"
    assert results["/old/BD copy"] == "refused: same content hash as a sample a project uses"
    assert results["/old/no hash"].startswith("refused: no content hash")
    assert results["/01_kicks/bd 01"] == "refused: a project uses it"


class FlakyDevice(MemoryDevice):
    """ls of one existing folder fails (a USB/MIDI hiccup); uploads are recorded."""

    def __init__(self, files, flaky):
        super().__init__(files)
        self.flaky, self.uploaded, self.made = flaky, [], []

    def ls(self, path):
        if path == self.flaky:
            raise DeviceError("timeout")
        return super().ls(path)

    def mkdir(self, path):
        self.made.append(path)

    def upload(self, local, dest_dir):
        self.uploaded.append((local.name, dest_dir))


def test_ls_error_is_a_failure_not_a_missing_folder(tmp_path):
    local = tmp_path / "BD 01.wav"
    local.write_bytes(b"x")
    dev = FlakyDevice({"/KICKS/BD 01": "1"}, flaky="/KICKS")
    rows = [PlanRow("upload", "/KICKS/BD 01", str(local), 1), PlanRow("upload", "/NEW/BD 01", str(local), 1)]
    stats = run_sync(dev, rows, tmp_path / "log.csv", None, do_delete=False, out=lambda m: None)
    assert stats["failed"] == 1 and stats["uploaded"] == 1
    assert dev.made == ["/NEW"]                       # /KICKS exists: never re-made, never uploaded into blind
    assert dev.uploaded == [("BD 01.wav", "/NEW")]


class RecordingDevice(MemoryDevice):
    def __init__(self):
        super().__init__({})
        self.uploaded = []

    def upload(self, local, dest_dir):
        self.uploaded.append(local.name)
        self.files[f"{dest_dir}/{local.stem}"] = "1"


def test_a_stop_request_ends_the_sync_between_files_and_a_rerun_resumes(tmp_path):
    rows = []
    for name in ("BD 01", "BD 02", "BD 03"):
        (tmp_path / f"{name}.wav").write_bytes(b"x")
        rows.append(PlanRow("upload", f"/KICKS/{name}", str(tmp_path / f"{name}.wav"), 1))
    dev = RecordingDevice()
    with pytest.raises(StopRequested):
        run_sync(dev, rows, tmp_path / "log.csv", None, do_delete=False, out=lambda m: None,
                 stop=lambda: len(dev.uploaded) == 1)
    assert dev.uploaded == ["BD 01.wav"]                     # the file in flight finished, no more
    assert [r["result"] for r in read_csv(tmp_path / "log.csv")] == ["ok"]
    stats = run_sync(dev, rows, tmp_path / "log.csv", None, do_delete=False, out=lambda m: None)
    assert dev.uploaded == ["BD 01.wav", "BD 02.wav", "BD 03.wav"] and stats["already_done"] == 1


class RenamingDevice(MemoryDevice):
    made = ()
    def mkdir(self, path): self.made = (*self.made, path)
    def ls(self, path):
        return [] if path in self.made and not any(p.startswith(path + "/") for p in self.files) else super().ls(path)
    def rename(self, old, new):
        if new in self.files:
            raise DeviceError("File exists")
        self.files[new] = self.files.pop(old)


def test_renames_are_rechecked_and_never_overwrite(tmp_path):
    dev = RenamingDevice({"/K/BD_03": "00000003", "/K/BD_04": "00000004", "/K/BD_05": "00000005",
                          "/K/BD_05_C": "00000009"})
    rows = [PlanRow("rename", "/K/BD_03", hash="00000003", to="/K/BD_03_F#"),
            PlanRow("rename", "/K/BD_04", hash="00000004", to="/K/BD_04_A"),   # a project uses it now
            PlanRow("rename", "/K/BD_05", hash="00000005", to="/K/BD_05_C")]   # the new name is taken
    used = [UsedSample("/elsewhere/x", 100, "00000004")]
    stats = run_sync(dev, rows, tmp_path / "log.csv", used, do_delete=False, out=lambda m: None)
    assert set(dev.files) == {"/K/BD_03_F#", "/K/BD_04", "/K/BD_05", "/K/BD_05_C"}
    assert stats["renamed"] == 1 and stats["refused"] == 1 and stats["skipped"] == 1
    with pytest.raises(Exception, match="project-usage list"):
        run_sync(dev, rows, tmp_path / "log2.csv", None, do_delete=False, out=lambda m: None)


class SilentMoveDevice(RenamingDevice):
    """Renames within a folder, but says a move to another folder worked and leaves the file."""
    def rename(self, old, new):
        if old.rpartition("/")[0] == new.rpartition("/")[0]:
            super().rename(old, new)


def test_a_move_to_another_folder_runs_and_the_first_move_is_checked_on_the_device(tmp_path):
    rows = [PlanRow("rename", "/VOX/a/Vox_02", hash="00000002", to="/VOX/a/Vox_02_C"),
            PlanRow("rename", "/VOX/a/Vox_01", hash="00000001", to="/VOX/new/Vox_01")]
    files = {"/VOX/a/Vox_01": "00000001", "/VOX/a/Vox_02": "00000002", "/VOX/a/keep": "00000003"}
    used = [UsedSample("/elsewhere/x", 100, "00000009")]
    dev = RenamingDevice(files)
    stats = run_sync(dev, rows, tmp_path / "log.csv", used, do_delete=False, out=lambda m: None)
    assert stats["renamed"] == 2 and set(dev.files) == {"/VOX/new/Vox_01", "/VOX/a/Vox_02_C", "/VOX/a/keep"}

    # the same-folder rename comes first and works; the move after it is still checked
    dev = SilentMoveDevice(files)
    rows.append(PlanRow("rename", "/VOX/a/keep", hash="00000003", to="/VOX/new/keep"))
    with pytest.raises(Exception, match="stopping before any other rename"):
        run_sync(dev, rows, tmp_path / "log2.csv", used, do_delete=False, out=lambda m: None)
    assert set(dev.files) == {"/VOX/a/Vox_01", "/VOX/a/Vox_02_C", "/VOX/a/keep"}
    assert [r["result"] for r in read_csv(tmp_path / "log2.csv")] == ["ok", "FAILED the device doesn't show the move"]



class DropOnce(RenamingDevice):
    fail = {"/K/B"}
    def rename(self, old, new):
        if old in self.fail:
            self.fail = set()
            raise DeviceError("connection lost")
        super().rename(old, new)


def test_a_failed_set_aside_stops_the_sync_so_a_rerun_finishes_the_swap(tmp_path):
    rows = [PlanRow("rename", "/K/A", hash="000000aa", to="/K/A_old", reason=ASIDE),
            PlanRow("rename", "/K/B", hash="000000bb", to="/K/B_old", reason=ASIDE),
            PlanRow("rename", "/K/A_old", hash="000000aa", to="/K/B"),
            PlanRow("rename", "/K/B_old", hash="000000bb", to="/K/A")]
    used = [UsedSample("/elsewhere/x", 100, "00000009")]
    dev = DropOnce({"/K/A": "000000aa", "/K/B": "000000bb"})
    with pytest.raises(Exception, match="couldn't be set aside"):
        run_sync(dev, rows, tmp_path / "log.csv", used, do_delete=False, out=lambda m: None)
    run_sync(dev, rows, tmp_path / "log.csv", used, do_delete=False, out=lambda m: None)
    assert dev.files == {"/K/A": "000000bb", "/K/B": "000000aa"}
