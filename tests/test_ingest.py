"""ingest: the resumable pipeline, loop slicing, filing, and its CLI, with fake tools (no
Demucs, Essentia, network or [ingest] extra needed)."""
import json
import shutil
import wave

import pytest

from conftest import make_wav
from sample_shepherd.cli import main
from sample_shepherd.ingest import pipeline, slicing

RATE = 8000          # small files; slicing doesn't care about the rate
LOUD = 2 ** 22       # 24-bit sample value, about -6 dBFS


def stem(path, seconds, loud_seconds=None):
    loud = None if loud_seconds is None else int(loud_seconds * RATE)
    return make_wav(path, rate=RATE, bits=24, frames=int(seconds * RATE), channels=2, level=LOUD, loud_frames=loud)


# ----------------------------------------------------------------------------- slicing

def test_loops_follow_the_bar_grid_and_skip_silence(tmp_path):
    # 120 BPM: a bar is 2 s. 40 s of audio, loud for the first 16 s only.
    src = stem(tmp_path / "drums.wav", 40, loud_seconds=16)
    out = slicing.cut_loops(src, tmp_path / "loops", "T drums 120", 120, 0.0, -50)
    names = sorted(p.name for p in out)
    assert names == ["T drums 120 4bar 01.wav", "T drums 120 4bar 02.wav", "T drums 120 8bar 01.wav"]
    with wave.open(str(tmp_path / "loops" / "T drums 120 8bar 01.wav")) as w:
        assert w.getnframes() == 16 * RATE and w.getsampwidth() == 3 and w.getnchannels() == 2


def test_loops_over_20_seconds_are_not_cut(tmp_path):
    # 90 BPM: 8 bars is 21.3 s, over Fourier's 20 s loop limit; 4 bars (10.7 s) still fit.
    src = stem(tmp_path / "bass.wav", 30)
    out = slicing.cut_loops(src, tmp_path / "loops", "T bass 90", 90, 0.5, -50)
    assert [p.name for p in out] == ["T bass 90 4bar 01.wav", "T bass 90 4bar 02.wav"]


def test_peak_of_silence_and_of_a_loud_file(tmp_path):
    assert slicing.file_peak_db(stem(tmp_path / "s.wav", 1, loud_seconds=0)) == float("-inf")
    assert slicing.file_peak_db(stem(tmp_path / "l.wav", 1)) == pytest.approx(-6.02, abs=0.01)


# ----------------------------------------------------------------------------- the pipeline

class FakeTools:
    """Records calls; split writes drums and bass loud and vocals silent."""

    def __init__(self, identity=None, analysis=None, fail_split=False):
        self.calls = []
        self.identity = identity or {"artist": "Artist", "title": "Title", "release": "EP", "year": 1998,
                                     "label": "Label", "styles": ["Deep House"], "source": "discogs",
                                     "confidence": 0.95, "flagged": []}
        self.analysis = analysis or {"bpm": 120.0, "bpm_source": "tags", "key": "Am", "key_source": "tags",
                                     "lufs": -8.0, "grid_start_s": 0.0, "duration_s": 32.0}
        self.fail_split = fail_split
        self.tagged = {}

    def tools(self):
        return pipeline.Tools(read_tags=self.read_tags, identify=self.identify, analyze=self.analyze,
                              split=self.split, to_wav=self.to_wav, write_tags=self.write_tags)

    def read_tags(self, src):
        self.calls.append("read_tags")
        return {"genre": "House"}

    def identify(self, src, tags, hint):
        self.calls.append("identify")
        self.hint = hint
        return dict(self.identity)

    def analyze(self, src, tags):
        self.calls.append("analyze")
        return dict(self.analysis)

    def split(self, src, out_dir):
        self.calls.append("split")
        if self.fail_split:
            raise RuntimeError("Demucs crashed")
        return {"drums": stem(out_dir / "drums.wav", 32), "bass": stem(out_dir / "bass.wav", 32),
                "vocals": stem(out_dir / "vocals.wav", 32, loud_seconds=0)}

    def to_wav(self, src, dest):
        self.calls.append("to_wav")
        shutil.copyfile(src, dest)

    def write_tags(self, wav, tags):
        self.tagged[wav.name] = tags


def noop_report(*args):
    pass


@pytest.fixture
def source(tmp_path):
    src = stem(tmp_path / "inbox" / "Artist - Title.wav", 32)
    (tmp_path / "inbox" / "Artist - Title.txt").write_text("https://samplette.io/x\nfound digging\n")
    return src


def test_a_track_is_filed_under_genre_with_stems_loops_tags_and_meta(tmp_path, source):
    before = source.read_bytes()
    fake = FakeTools()
    stems_dir = tmp_path / "stems"
    folder = pipeline.ingest_one(source, stems_dir, fake.tools(), "htdemucs_ft", -50, noop_report)

    assert folder == stems_dir / "Deep House" / "Artist - Title [120 Am]"
    assert sorted(p.name for p in folder.iterdir()) == ["bass.wav", "drums.wav", "loops", "meta.json", "mix.wav"]
    loops = sorted(p.name for p in (folder / "loops" / "drums").iterdir())
    assert loops[0] == "Artist - Title drums 120 Am 4bar 01.wav" and len(loops) == 4 + 2
    meta = json.loads((folder / "meta.json").read_text())
    assert meta["split"]["kept"] == {"bass": "bass.wav", "drums": "drums.wav"}
    assert list(meta["split"]["dropped"]) == ["vocals"]
    assert meta["hint"]["samplette_url"] == "https://samplette.io/x" and meta["flagged"] == []
    assert meta["identity"]["label"] == "Label" and meta["genre"] == "Deep House"
    assert fake.tagged["mix.wav"]["key"] == "Am" and "Artist - Title drums 120 Am 8bar 01.wav" in fake.tagged
    assert source.read_bytes() == before                          # sources are only read
    assert not (stems_dir / ".ingest" / meta["source"]["sha256"]).exists()   # work folder moved into place


def test_a_crash_keeps_finished_stages_and_a_rerun_resumes(tmp_path, source):
    stems_dir = tmp_path / "stems"
    with pytest.raises(RuntimeError, match="Demucs crashed"):
        pipeline.ingest_one(source, stems_dir, FakeTools(fail_split=True).tools(), "htdemucs_ft", -50, noop_report)
    assert not (stems_dir / "Deep House").exists()                # nothing half-filed where Fourier looks

    fake = FakeTools()
    pipeline.ingest_one(source, stems_dir, fake.tools(), "htdemucs_ft", -50, noop_report)
    assert fake.calls == ["split", "to_wav"]                      # identify and analyze weren't redone

    again = FakeTools()
    seen = []
    pipeline.ingest_one(source, stems_dir, again.tools(), "htdemucs_ft", -50, lambda *r: seen.append(r[1:3]))
    assert again.calls == [] and seen == [("file", "skipped")]


def test_an_unidentified_track_goes_to_unsorted_and_says_why(tmp_path, source):
    weak = {"artist": None, "title": None, "styles": [], "confidence": 0.4,
            "flagged": ["identity: AcoustID score 0.40 under 0.8"]}
    folder = pipeline.ingest_one(source, tmp_path / "stems", FakeTools(identity=weak).tools(),
                                 "htdemucs_ft", -50, noop_report)
    assert folder.parent.name == "Unsorted" and folder.name == "Artist - Title [120 Am]"   # from the file name
    assert json.loads((folder / "meta.json").read_text())["flagged"] == ["identity: AcoustID score 0.40 under 0.8"]


def test_no_tempo_means_no_loops_and_a_flag(tmp_path, source):
    no_bpm = {"bpm": None, "bpm_source": None, "key": None, "key_source": None, "lufs": -9.0,
              "grid_start_s": None, "duration_s": 32.0}
    folder = pipeline.ingest_one(source, tmp_path / "stems", FakeTools(analysis=no_bpm).tools(),
                                 "htdemucs_ft", -50, noop_report)
    assert folder.name == "Artist - Title" and not (folder / "loops").exists()
    assert "analysis: no tempo, so no loops" in json.loads((folder / "meta.json").read_text())["flagged"]


def test_a_tagged_tempo_the_audio_disagrees_with_is_flagged(tmp_path, source):
    a = {"bpm": 120.0, "bpm_source": "tags", "bpm_detected": 97.0, "key": "Am", "key_source": "tags",
         "lufs": -8.0, "grid_start_s": 0.0, "duration_s": 32.0}
    folder = pipeline.ingest_one(source, tmp_path / "stems", FakeTools(analysis=a).tools(), "htdemucs_ft", -50,
                                 noop_report)
    assert "tagged tempo 120 but the audio sounds like 97" in json.loads((folder / "meta.json").read_text())["flagged"][0]


def test_a_model_change_redoes_split_and_slice_only(tmp_path, source):
    stems_dir = tmp_path / "stems"
    first = FakeTools()
    first.to_wav = lambda src, dest: (_ for _ in ()).throw(RuntimeError("ffmpeg crashed"))
    with pytest.raises(RuntimeError) as e:
        pipeline.ingest_one(source, stems_dir, first.tools(), "htdemucs_6s", -50, noop_report)
    assert e.value.stage == "file"
    again = FakeTools()
    folder = pipeline.ingest_one(source, stems_dir, again.tools(), "htdemucs_ft", -50, noop_report)
    assert again.calls == ["split", "to_wav"]
    assert json.loads((folder / "meta.json").read_text())["split"]["model"] == "htdemucs_ft"


def test_a_crash_after_filing_but_before_saving_is_not_filed_twice(tmp_path, source):
    stems_dir = tmp_path / "stems"
    folder = pipeline.ingest_one(source, stems_dir, FakeTools().tools(), "htdemucs_ft", -50, noop_report)
    st = pipeline.state_for(stems_dir, source)
    st.data.pop("file")
    st.save()
    assert pipeline.ingest_one(source, stems_dir, FakeTools().tools(), "htdemucs_ft", -50, noop_report) == folder
    assert [p.name for p in folder.parent.iterdir()] == [folder.name]


def test_names_are_safe_on_every_filesystem():
    assert pipeline.safe('AC/DC: "Live"? ') == "AC DC Live"
    assert pipeline.folder_name({"artist": "A", "title": "B"}, {"bpm": 123.96, "key": "F#m"}, None) == "A - B [124 F#m]"


# ----------------------------------------------------------------------------- the command

@pytest.fixture
def cli(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SAMPLE_SHEPHERD_CONFIG", raising=False)
    conf = tmp_path / "sample-shepherd.toml"

    def _run(*args, settings='[ingest]\ninbox = "inbox"\nstems_dir = "stems"\n'):
        conf.write_text(settings)
        code = main(["--config", str(conf), *args])
        out = capsys.readouterr()
        return code, out.out + out.err
    return _run


def test_dry_run_lists_each_file_and_estimates_but_writes_nothing(cli, tmp_path, source):
    code, out = cli("ingest", "--dry-run")
    assert code == 0
    assert "to do: identify, analyze, split, slice, file" in out and "written" in out and "dry run" in out
    assert not (tmp_path / "stems").exists()


def test_stems_dir_inside_the_inbox_is_refused(cli, tmp_path, source):
    code, out = cli("ingest", "--dry-run", settings='[ingest]\ninbox = "inbox"\nstems_dir = "inbox/stems"\n')
    assert code == 2 and "must not contain each other" in out


def test_one_failing_file_does_not_stop_the_batch(cli, tmp_path, source, monkeypatch):
    stem(tmp_path / "inbox" / "Other.wav", 32)
    fake = FakeTools()
    calls = {"n": 0}

    def split(src, out_dir):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("Demucs crashed")
        return FakeTools.split(fake, src, out_dir)
    tools = fake.tools()
    tools.split = split
    monkeypatch.setattr(pipeline, "real_tools", lambda cfg: tools)
    code, out = cli("ingest")
    assert code == 1 and "1 ingested, 1 failed" in out and "RuntimeError: Demucs crashed" in out


def test_stems_build_uses_its_own_library_home_and_master(cli, tmp_path, monkeypatch):
    fourier = tmp_path / "fourier"
    fourier.write_text("")
    seen = {}

    def fake_run(cmd, env):
        seen.update(cmd=cmd, env=env)
        return type("R", (), {"returncode": 0})()
    monkeypatch.setattr("sample_shepherd.organize.fourier.subprocess.run", fake_run)
    settings = (f'work_dir = "work"\n[fourier]\ncommand = "{fourier}"\n'
                '[ingest]\nstems_dir = "stems"\n')
    assert cli("organize", "build", "--stems", settings=settings)[0] == 0
    assert seen["cmd"][1:] == ["--set", "curate_config.VENDORS=first-folder",
                               "build", "--out", str(tmp_path / "work" / "stems-master")]
    assert seen["env"]["FOURIER_LIBRARY"] == str(tmp_path / "stems")
    assert seen["env"]["FOURIER_HOME"] == str(tmp_path / "work" / "fourier-home-stems")


def test_bad_ingest_settings_are_errors(cli):
    code, out = cli("config", "show", settings='[ingest]\nmodel = "htdemucs_9s"\n')
    assert code == 2 and "model must be one of" in out


def test_a_damaged_progress_file_is_named_not_a_traceback(cli, tmp_path, source):
    st = pipeline.state_for(tmp_path / "stems", source)
    st.dir.mkdir(parents=True)
    st.path.write_text("{not json")
    code, out = cli("ingest", "--dry-run")
    assert code == 2 and f"{st.path} is damaged" in out
