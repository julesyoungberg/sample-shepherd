import pytest

from conftest import make_wav
from sample_shepherd.config import Transfer
from sample_shepherd.sync.listing import Listed
from sample_shepherd.sync.plan import PlanError, PlanRow, make_plan, ordered, set_excluded, summarize
from sample_shepherd.sync.projects import UsedSample


@pytest.fixture
def render(tmp_path):
    r = tmp_path / "render"
    make_wav(r / "01_KICKS" / "hard" / "BD 01.wav")
    make_wav(r / "01_KICKS" / "hard" / "BD 02.wav")
    make_wav(r / "02_SNARES" / "SD 01.wav")
    return r


LISTING = [
    Listed("/01_KICKS/hard/BD 01", 1000, "00000001"),     # already there
    Listed("/01_KICKS/hard/OLD KICK", 1000, "00000002"),  # not in export
    Listed("/01_KICKS/hard/USED KICK", 1000, "00000003"), # not in export, used by path
    Listed("/01_KICKS/hard/SAME BYTES", 1000, "00000004"),# not in export, hash of a used sample
    Listed("/factory/BD", 500, "00000005"),
    Listed("/other/thing", 500, "00000006"),
]
USED = [UsedSample("/01_KICKS/hard/used kick", 1000, "00000003"), UsedSample("/elsewhere/x", 1000, "00000004")]


def by_action(rows):
    out = {}
    for r in rows:
        out.setdefault(r.action, []).append(r.device_path)
    return out


def test_uploads_skip_existing(render):
    rows = make_plan(LISTING, None, render)
    a = by_action(rows)
    assert a["upload"] == ["/01_KICKS/hard/BD 02", "/02_SNARES/SD 01"]
    assert a["skip-exists"] == ["/01_KICKS/hard/BD 01"]
    assert "delete" not in a


def test_dest_prefix(render):
    rows = make_plan([], None, render, folders=["02_SNARES"], dest="/new")
    assert by_action(rows) == {"upload": ["/new/02_SNARES/SD 01"]}


def test_prune_never_deletes_used_or_outside(render):
    rows = make_plan(LISTING, USED, render, prune=True, protected=["/factory"])
    a = by_action(rows)
    assert a["delete"] == ["/01_KICKS/hard/OLD KICK"]
    assert sorted(a["keep-used"]) == ["/01_KICKS/hard/SAME BYTES", "/01_KICKS/hard/USED KICK"]
    assert "/other/thing" not in sum(a.values(), [])


def test_replace_list_and_protected(render):
    rows = make_plan(LISTING, USED, None, replace=["/factory/BD", "/other/thing", "/gone"], protected=["/factory"])
    a = by_action(rows)
    assert a == {"keep-protected": ["/factory/BD"], "delete": ["/other/thing"], "skip-missing": ["/gone"]}


def test_deletes_need_a_usage_list(render):
    with pytest.raises(PlanError, match="--used"):
        make_plan(LISTING, None, render, prune=True)
    with pytest.raises(PlanError, match="empty"):
        make_plan(LISTING, [], render, prune=True)


def test_summary_estimates_time(render):
    rows = make_plan([], None, render)
    text = summarize(rows, Transfer(bytes_per_second=1000, seconds_per_call=1))
    assert "upload 3 files" in text and "estimated time" in text


def test_sectioned_render_with_nested_folders(tmp_path):
    """A four-level render (SECTION/CATEGORY/...): --folders names a category under its
    section, and --prune stays inside that category, never the whole section."""
    r = tmp_path / "render4"
    make_wav(r / "DRUMS" / "01_KICKS" / "hard" / "BD 01.wav")
    make_wav(r / "DRUMS" / "02_SNARES" / "SD 01.wav")
    listing = [
        Listed("/DRUMS/01_KICKS/hard/OLD KICK", 1000, "00000011"),
        Listed("/DRUMS/03_CLAPS/CP 01", 1000, "00000012"),   # same section, not named
    ]
    rows = make_plan(listing, USED, r, folders=["DRUMS/01_KICKS"], prune=True)
    a = by_action(rows)
    assert a["upload"] == ["/DRUMS/01_KICKS/hard/BD 01"]
    assert a["delete"] == ["/DRUMS/01_KICKS/hard/OLD KICK"]
    assert "/DRUMS/03_CLAPS/CP 01" not in sum(a.values(), [])
    with pytest.raises(PlanError):
        make_plan([], None, r, folders=["01_KICKS"])


def test_exclude_and_include_rows_by_id():
    rows = [PlanRow("upload", "/A"), PlanRow("delete", "/B", hash="0000000b"), PlanRow("keep-used", "/C")]
    set_excluded(rows, [1, 2], True)
    assert [r.action for r in rows] == ["excluded-upload", "excluded-delete", "keep-used"]
    set_excluded(rows, [1, 2], True)       # again: no change, not an error
    set_excluded(rows, [2], False)
    assert [r.action for r in rows] == ["excluded-upload", "delete", "keep-used"]
    assert summarize(rows, Transfer()).splitlines()[1].startswith("delete 1 files")
    assert "excluded: 1" in summarize(rows, Transfer())


def test_edit_can_only_turn_off_or_back_on_what_plan_chose():
    rows = [PlanRow("upload", "/A"), PlanRow("keep-used", "/C")]
    with pytest.raises(PlanError, match="row 2 is keep-used"):
        set_excluded(rows, [2], True)
    with pytest.raises(PlanError, match="row 2 is keep-used"):
        set_excluded(rows, [2], False)      # including never turns a kept sample into a delete
    with pytest.raises(PlanError, match="no row 3"):
        set_excluded(rows, [3], True)
    assert [r.action for r in rows] == ["upload", "keep-used"]


def test_case_only_twins_on_the_device_are_both_deletable(render):
    # the +Drive can hold two names that differ only by case; neither may be lost from the plan
    twins = [Listed("/WALTON/Kick A", 100, "000000a1"), Listed("/WALTON/kick a", 100, "000000a2")]
    rows = make_plan(twins, USED, None, replace=["/WALTON/Kick A", "/WALTON/kick a"])
    assert sorted(by_action(rows)["delete"]) == ["/WALTON/Kick A", "/WALTON/kick a"]
    twins = [Listed("/01_KICKS/Old", 100, "000000a1"), Listed("/01_KICKS/old", 100, "000000a2")]
    rows = make_plan(twins, USED, render, prune=True)
    assert sorted(by_action(rows)["delete"]) == ["/01_KICKS/Old", "/01_KICKS/old"]


@pytest.fixture
def tagged(tmp_path):
    """A render whose names gained a note or tempo tag since the device was synced."""
    r = tmp_path / "tagged"
    for n in ("BD_03_F#", "BD_04_A", "BD_05_C", "Loop_07_124_Dm"):
        make_wav(r / "01_KICKS" / f"{n}.wav")
    return r


# old name -> new name, as organize.manifest.renames reads them from the two masters
RENAMED = {"bd_03": "bd_03_f#", "bd_04": "bd_04_a", "bd_05": "bd_05_c", "loop_07": "loop_07_124_dm"}


def test_a_sample_whose_name_gained_a_tag_is_renamed_not_uploaded_again(tagged):
    size = (tagged / "01_KICKS" / "BD_03_F#.wav").stat().st_size
    listing = [Listed("/01_KICKS/BD_03", size, "00000031"),
               Listed("/01_KICKS/BD_04", size, "00000041"),            # a project uses it
               Listed("/01_KICKS/BD_05", size * 3, "00000051"),        # sizes differ: not the same file
               Listed("/01_KICKS/Loop_07", size, "00000071")]
    used = [UsedSample("/01_KICKS/bd_04", size, "00000041")]
    rows = make_plan(listing, used, tagged, prune=True, renamed=RENAMED)
    a = by_action(rows)
    renames = {r.device_path: r.to for r in rows if r.action == "rename"}
    assert renames == {"/01_KICKS/BD_03": "/01_KICKS/BD_03_F#", "/01_KICKS/Loop_07": "/01_KICKS/Loop_07_124_Dm"}
    assert a["upload"] == ["/01_KICKS/BD_05_C"]
    assert a["excluded-upload"] == ["/01_KICKS/BD_04_A"]     # no second copy next to the used one
    assert a["keep-used"] == ["/01_KICKS/BD_04"]
    assert a["delete"] == ["/01_KICKS/BD_05"]


def test_without_the_projects_list_or_the_manifests_nothing_is_renamed(tagged):
    size = (tagged / "01_KICKS" / "BD_03_F#.wav").stat().st_size
    listing = [Listed("/01_KICKS/BD_03", size, "00000031")]
    assert "rename" not in by_action(make_plan(listing, None, tagged, renamed=RENAMED))
    assert "rename" not in by_action(make_plan(listing, USED, tagged))


def test_same_size_loops_whose_numbers_shifted_get_the_names_the_manifests_give(tmp_path):
    r = tmp_path / "render"
    for n in ("Loop_01_124", "Loop_02_124", "Loop_03_124"):
        make_wav(r / "DRUMLOOPS" / f"{n}.wav")
    size = (r / "DRUMLOOPS" / "Loop_01_124.wav").stat().st_size
    listing = [Listed("/DRUMLOOPS/Loop_01", size, "00000001"), Listed("/DRUMLOOPS/Loop_02", size, "00000002")]
    # a new loop took number 02; the old Loop_02 is now Loop_03_124
    renamed = {"loop_01": "loop_01_124", "loop_02": "loop_03_124"}
    rows = make_plan(listing, USED, r, renamed=renamed)
    assert {x.device_path: x.to for x in rows if x.action == "rename"} == {
        "/DRUMLOOPS/Loop_01": "/DRUMLOOPS/Loop_01_124", "/DRUMLOOPS/Loop_02": "/DRUMLOOPS/Loop_03_124"}
    assert by_action(rows)["upload"] == ["/DRUMLOOPS/Loop_02_124"]


def test_a_sample_that_moved_folders_is_moved_and_one_outside_the_synced_folders_is_not(tmp_path):
    r = tmp_path / "render"
    for rel in ("VOX/chops/Vox_01.wav", "VOX/phrases/Vox_02_Am.wav", "VOX/phrases/Vox_03.wav"):
        make_wav(r / rel)
    size = (r / "VOX/chops/Vox_01.wav").stat().st_size
    listing = [Listed("/VOX/phrases/Vox_01", size, "00000001"),     # same name, new folder
               Listed("/VOX/chops/Vox_02", size, "00000002"),       # new folder and a tag
               Listed("/WALTON/Vox_03", size, "00000003")]          # hand-copied: not ours to move
    renamed = {"vox_01": "vox_01", "vox_02": "vox_02_am", "vox_03": "vox_03"}
    rows = make_plan(listing, USED, r, folders=["VOX"], prune=True, renamed=renamed)
    assert {(x.device_path, x.to, x.reason) for x in rows if x.action == "rename"} == {
        ("/VOX/phrases/Vox_01", "/VOX/chops/Vox_01", "moved"),
        ("/VOX/chops/Vox_02", "/VOX/phrases/Vox_02_Am", "moved")}
    assert by_action(rows)["upload"] == ["/VOX/phrases/Vox_03"]
    assert "delete" not in by_action(rows)


def test_manifest_renames_pair_one_name_with_one_name():
    from sample_shepherd.organize.manifest import renames
    old = {"g.wav": "KICKS/f/BD_07.wav", "a.wav": "KICKS/f/BD_03.wav", "b.wav": "KICKS/f/BD_01.wav", "c.wav": "LOOPS/f/Loop_01.wav",
           "d.wav": "PERC/f/Loop_01.wav", "e.wav": "KICKS/f/BD_02.wav", "f.wav": "KICKS/f/BD_09.wav"}
    new = {"a.wav": "KICKS/f/BD_03_F#.wav", "b.wav": "KICKS/f/BD_01.wav", "c.wav": "LOOPS/f/Loop_01_90.wav",
           "d.wav": "PERC/f/Loop_01_C.wav", "e.wav": "KICKS/g/BD_02_A.wav", "f.wav": "SNARES/f/BD_02_A.wav"}
    # Loop_01 was two samples; BD_02_A is two samples now: neither name says which sample it is
    assert renames(old, new) == {"bd_03": "bd_03_f#", "bd_01": "bd_01", "bd_07": ""}   # BD_07 was dropped


def test_a_path_that_now_holds_another_sample_is_set_aside_first(tmp_path):
    r = tmp_path / "render"
    for n in ("Loop_01", "Loop_02", "Loop_03", "Loop_04", "Gone"):
        make_wav(r / "L" / f"{n}.wav")
    size = (r / "L" / "Loop_01.wav").stat().st_size
    listing = [Listed(f"/L/{n}", size, f"0000001{i}") for i, n in enumerate(("Loop_01", "Loop_02", "Loop_03", "Gone"))]
    # a new loop took 02, the old 02 and 03 are now 03 and 04; Gone's sample was dropped and
    # another took its name
    renamed = {"loop_01": "loop_01", "loop_02": "loop_03", "loop_03": "loop_04", "gone": ""}
    rows = ordered(make_plan(listing, USED, r, prune=True, renamed=renamed))
    assert [(x.action, x.device_path, x.to) for x in rows if x.action in ("rename", "upload", "delete")] == [
        ("rename", "/L/Gone", "/L/Gone_old"), ("rename", "/L/Loop_02", "/L/Loop_02_old"),
        ("rename", "/L/Loop_03", "/L/Loop_03_old"),
        ("rename", "/L/Loop_02_old", "/L/Loop_03"), ("rename", "/L/Loop_03_old", "/L/Loop_04"),
        ("upload", "/L/Gone", ""), ("upload", "/L/Loop_02", ""),
        ("delete", "/L/Gone_old", "")]
    assert by_action(rows)["skip-exists"] == ["/L/Loop_01"]


def test_a_used_file_under_a_name_another_sample_now_has_stays_and_blocks_the_upload(tmp_path):
    r = tmp_path / "render"
    make_wav(r / "L" / "Loop_02.wav")
    size = (r / "L" / "Loop_02.wav").stat().st_size
    used = [UsedSample("/L/loop_02", size, "00000002")]
    rows = make_plan([Listed("/L/Loop_02", size, "00000002")], used, r, prune=True, renamed={"loop_02": "loop_03"})
    assert [(x.action, x.device_path) for x in rows] == [("excluded-upload", "/L/Loop_02")]


def test_a_name_twice_in_the_export_is_never_a_rename_target(tmp_path):
    r = tmp_path / "render"
    for rel in ("A/Vox_01_C.wav", "B/Vox_01_C.wav"):      # B: a folder the new master doesn't have
        make_wav(r / rel)
    size = (r / "A/Vox_01_C.wav").stat().st_size
    rows = make_plan([Listed("/A/Vox_01", size, "00000021")], USED, r, renamed={"vox_01": "vox_01_c"})
    assert "rename" not in by_action(rows)



def test_a_file_an_earlier_sync_set_aside_is_moved_on_not_uploaded_again(tmp_path):
    r = tmp_path / "render"
    make_wav(r / "L" / "Loop_03.wav")
    size = (r / "L" / "Loop_03.wav").stat().st_size
    rows = make_plan([Listed("/L/Loop_02_old", size, "00000031")], USED, r, renamed={"loop_02": "loop_03"})
    assert [(x.action, x.device_path, x.to) for x in rows] == [("rename", "/L/Loop_02_old", "/L/Loop_03")]


def test_a_taken_path_whose_device_file_has_no_hash_is_left_alone(tmp_path):
    r = tmp_path / "render"
    make_wav(r / "L" / "Loop_02.wav")
    rows = make_plan([Listed("/L/Loop_02", 1000, "")], USED, r, renamed={"loop_02": "loop_03"})
    assert [x.action for x in rows] == ["skip-exists"]


def test_moves_from_moves_a_loop_only_when_its_old_file_has_the_same_bytes(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    make_wav(old / "STEMS/LOOPS/lead/Song_other_4bar_03.wav", level=5)
    make_wav(new / "STEMS/KEYS/Song_other_4bar_03.wav", level=5)       # same audio, new folder
    make_wav(old / "STEMS/LOOPS/bass/Song_bass_4bar_01.wav", level=5)
    make_wav(new / "STEMS/BASS/Song_bass_4bar_01.wav", level=9)         # re-split: same name and size, new audio
    size = (new / "STEMS/KEYS/Song_other_4bar_03.wav").stat().st_size
    listing = [Listed("/STEMS/LOOPS/lead/Song_other_4bar_03", size, "00000011"),
               Listed("/STEMS/LOOPS/bass/Song_bass_4bar_01", size, "00000012")]
    rows = make_plan(listing, USED, new, folders=["STEMS"], prune=True, moves_from=old)
    assert [(x.device_path, x.to, x.reason) for x in rows if x.action == "rename"] == [
        ("/STEMS/LOOPS/lead/Song_other_4bar_03", "/STEMS/KEYS/Song_other_4bar_03", "moved")]
    assert by_action(rows)["upload"] == ["/STEMS/BASS/Song_bass_4bar_01"]
    assert "rename" not in by_action(make_plan(listing, USED, new, folders=["STEMS"], prune=True))


@pytest.mark.parametrize("local,device", [
    # as the Dec 25 listing shows them: a path CP1252 can carry is kept as it is...
    ("Kidd_à_Kass", "Kidd_à_Kass"), ("Äkta_ära", "Äkta_ära"), ("Loop—02", "Loop—02"), ("Señor", "Señor"),
    # ...and one with a character it can't (macOS's decomposed accents) is spelled in ASCII
    ("Fjellstro\u0308m", "Fjellstrom"), ("EnsueA\u0303±o", "EnsueA?o"),
])
def test_paths_compare_as_the_device_stores_them(tmp_path, local, device):
    r = tmp_path / "render"
    make_wav(r / "STEMS" / f"{local}.wav")
    rows = make_plan([Listed(f"/STEMS/{device}", 1000, "1")], USED, r, folders=["STEMS"], prune=True)
    assert [x.action for x in rows] == ["skip-exists"]


def test_two_export_names_the_device_would_store_alike_are_refused(tmp_path):
    r = tmp_path / "render"
    make_wav(r / "STEMS" / "Nin\u0303o.wav")          # decomposed: stored as "Nino"
    make_wav(r / "STEMS" / "Nino.wav")
    with pytest.raises(PlanError, match="would be"):
        make_plan([], USED, r, folders=["STEMS"])
