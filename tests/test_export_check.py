from conftest import make_wav
from sample_shepherd.export import profiles
from sample_shepherd.export.check import check_render
from sample_shepherd.util import WavInfo, wav_info


def test_bundled_profiles_resolve():
    dirs = profiles.search_dirs()
    p = profiles.resolve("digitakt_2_50_3", dirs)
    assert p.chain == ["digitakt_2_50_3", "digitakt_2_50", "digitakt_2"]
    assert (p.folder_depth, p.files_per_folder, p.sample_rate, p.bit_depth) == (3, 50, 48000, 16)
    g = profiles.resolve("generic_folder_3", dirs)
    assert (g.folder_depth, g.files_per_folder, g.sample_rate, g.bit_depth) == (3, None, 44100, 24)
    # five levels: SECTION/CATEGORY/group/subgroup/family (Fourier patches 0010 and 0011)
    p5 = profiles.resolve("digitakt_2_50_5", dirs)
    assert (p5.folder_depth, p5.files_per_folder, p5.sample_rate) == (5, 50, 48000)
    assert profiles.resolve("generic_folder_5", dirs).folder_depth == 5


def test_wav_info(tmp_path):
    assert wav_info(make_wav(tmp_path / "a.wav", 44100, 24, frames=22050, channels=2)) == WavInfo(44100, 24, 2, 0.5)
    (tmp_path / "b.wav").write_bytes(b"nope")
    assert wav_info(tmp_path / "b.wav") is None


def test_check_render(tmp_path):
    prof = profiles.Profile("t", "t", ["t"], folder_depth=2, files_per_folder=2, sample_rate=48000, bit_depth=16)
    r = tmp_path / "r"
    for i in range(3):
        make_wav(r / "KICKS" / "hard" / f"k{i}.wav")          # 3 files > 2
    make_wav(r / "SNARES" / "a" / "b" / "s.wav")                # depth 3 > 2
    make_wav(r / "HATS" / "x" / "h.wav", rate=44100, bits=24)   # wrong format
    stats, issues = check_render(r, prof)
    assert stats["files"] == 5
    probs = sorted(i.problem for i in issues)
    assert probs == ["24-bit, profile wants 16", "3 files, profile allows 2",
                     "3 folder levels, profile allows 2", "44100 Hz, profile wants 48000"]


def test_long_and_clashing_names(tmp_path):
    from sample_shepherd.export.check import default_name_limit
    prof = profiles.resolve("digitakt_2_50_3", profiles.search_dirs())
    assert default_name_limit(prof) == 32
    assert default_name_limit(profiles.resolve("generic_folder_3", profiles.search_dirs())) is None
    long = "A" * 32
    make_wav(tmp_path / "r" / "K" / f"{long}-one.wav")
    make_wav(tmp_path / "r" / "K" / f"{long}-two.wav")
    make_wav(tmp_path / "r" / "K" / "short.wav")
    _, issues = check_render(tmp_path / "r", prof, max_name_length=32)
    probs = sorted(i.problem for i in issues)
    assert probs == [f"name is 36 characters; the device keeps 32", "name is 36 characters; the device keeps 32",
                     f"same first 32 characters as {long}-one.wav"]


def test_riddim_profile_wants_mono_and_fits_the_slots(tmp_path):
    from sample_shepherd.export.check import slot_limit
    prof = profiles.resolve("ep_40_riddim", profiles.search_dirs())
    assert (prof.folder_depth, prof.sample_rate, prof.bit_depth, prof.channels) == (1, 46875, 16, "mono")
    assert slot_limit(prof) == 999
    assert slot_limit(profiles.resolve("generic_folder_3", profiles.search_dirs())) is None
    r = tmp_path / "r"
    make_wav(r / "KICKS" / "k.wav", rate=46875)
    make_wav(r / "PADS" / "p.wav", rate=46875, channels=2)
    _, issues = check_render(r, prof)
    assert [i.problem for i in issues] == ["stereo, profile wants mono"]
    prof.channels = None
    _, issues = check_render(r, prof, max_files=1)
    assert [(i.path, i.problem) for i in issues] == [(".", "2 files, the device holds 1")]
