"""ingest's identify stage and tag cleaning. Network clients are fakes; fpcalc is tests/fake/fpcalc."""
from pathlib import Path

import pytest

from conftest import make_wav
from sample_shepherd.ingest.identify import best_acoustid_match, fingerprint, identify, release_matches
from sample_shepherd.ingest.tags import clean, normalize_key

FAKE_FPCALC = str(Path(__file__).parent / "fake" / "fpcalc")
KEYS = {"ACOUSTID_API_KEY": "ak", "DISCOGS_TOKEN": "dt"}


def acoustid_response(score, artist="Floorplan", title="Never Grow Old"):
    return {"status": "ok", "results": [{"id": "acid-1", "score": score, "recordings": [
        {"id": "mbid-1", "title": title, "artists": [{"name": artist}]}]}]}


RELEASE = {"id": 123, "title": "Victorious", "year": 2016, "labels": ["M-Plant"],
           "styles": ["Techno", "House"], "artists": ["Floorplan"],
           "tracks": [{"title": "Intro", "artists": []}, {"title": "Never Grow Old", "artists": []}]}


class Lookups:
    """Fake AcoustID and Discogs clients that record their calls."""

    def __init__(self, acoustid=None, discogs=()):
        self.acoustid, self.discogs, self.calls = acoustid, list(discogs), []

    def acoustid_lookup(self, key, fp, duration):
        self.calls.append(("acoustid", key, fp, duration))
        return self.acoustid

    def discogs_search(self, token, artist, title):
        self.calls.append(("discogs", token, artist, title))
        return self.discogs


def run_identify(tmp_path, tags, lookups, env=KEYS, min_confidence=0.8):
    src = make_wav(tmp_path / "track.wav", rate=44100, frames=44100)
    return identify(src, tags, {"notes": "Floorplan, the Victorious one"}, fpcalc=FAKE_FPCALC,
                    min_confidence=min_confidence, acoustid_lookup=lookups.acoustid_lookup,
                    discogs_search=lookups.discogs_search, env=env)


def test_tags_then_discogs_fill_release_label_styles(tmp_path):
    fakes = Lookups(discogs=[RELEASE])
    ident = run_identify(tmp_path, {"artist": "Floorplan", "title": "Never Grow Old (Original Mix)"}, fakes)
    assert ident["flagged"] == []
    assert ident["source"] == "discogs" and ident["artist"] == "Floorplan"
    assert (ident["release"], ident["year"], ident["label"], ident["styles"], ident["discogs_release"]) == \
        ("Victorious", 2016, "M-Plant", ["Techno", "House"], 123)
    # tagged files skip the fingerprint; Discogs is searched without the mix suffix
    assert fakes.calls == [("discogs", "dt", "Floorplan", "Never Grow Old")]


def test_confident_acoustid_match_sets_artist_title(tmp_path):
    fakes = Lookups(acoustid=acoustid_response(0.93), discogs=[RELEASE])
    ident = run_identify(tmp_path, {}, fakes)
    assert ident["flagged"] == []
    assert (ident["artist"], ident["title"], ident["confidence"]) == ("Floorplan", "Never Grow Old", 0.93)
    assert (ident["acoustid"], ident["musicbrainz_recording"]) == ("acid-1", "mbid-1")
    _, key, fp, duration = fakes.calls[0]
    assert key == "ak" and fp.startswith("FAKE-") and duration == 1.0


def test_weak_acoustid_match_is_flagged_not_used(tmp_path):
    fakes = Lookups(acoustid=acoustid_response(0.61), discogs=[RELEASE])
    ident = run_identify(tmp_path, {"title": "Track 1"}, fakes)
    assert ident["artist"] is None and ident["title"] is None and ident["source"] is None
    assert ident["confidence"] == 0.61
    assert "0.61, below min_confidence 0.8" in ident["flagged"][0]
    assert [c[0] for c in fakes.calls] == ["acoustid"]      # no Discogs search on a guess


def test_acoustid_match_naming_two_records_is_flagged_not_used(tmp_path):
    resp = acoustid_response(0.95)
    resp["results"][0]["recordings"].append({"id": "mbid-2", "title": "Other Song", "artists": [{"name": "Someone"}]})
    ident = run_identify(tmp_path, {}, Lookups(acoustid=resp, discogs=[RELEASE]))
    assert ident["artist"] is None and "Someone - Other Song" in ident["flagged"][0]


def test_discogs_release_that_does_not_match_is_flagged(tmp_path):
    other = {**RELEASE, "artists": ["Someone Else"]}
    ident = run_identify(tmp_path, {"artist": "Floorplan", "title": "Never Grow Old"}, Lookups(discogs=[other]))
    assert ident["release"] is None and ident["styles"] == [] and ident["discogs_release"] is None
    assert ident["source"] == "tags"
    assert len(ident["flagged"]) == 1 and "none of 1 releases" in ident["flagged"][0]


def test_missing_keys_skip_lookups_with_a_flag(tmp_path):
    fakes = Lookups()
    untagged = run_identify(tmp_path, {}, fakes, env={})
    assert any("ACOUSTID_API_KEY" in f for f in untagged["flagged"])
    tagged = run_identify(tmp_path, {"artist": "A", "title": "T"}, fakes, env={})
    assert tagged["artist"] == "A" and any("DISCOGS_TOKEN" in f for f in tagged["flagged"])
    assert fakes.calls == []


def test_acoustid_error_response_raises():
    with pytest.raises(RuntimeError, match="invalid API key"):
        best_acoustid_match({"status": "error", "error": {"code": 4, "message": "invalid API key"}})


@pytest.mark.parametrize("artist, title, release_artist, track, matches", [
    ("Floorplan", "Never Grow Old (Original Mix)", "Floorplan", "Never Grow Old", True),
    ("FLOORPLAN feat. Lady", "Never Grow Old!", "Floorplan (2)", "Never grow old", True),
    ("Floorplan & Robert Hood", "Never Grow Old", "Floorplan", "Never Grow Old", True),
    ("Floorplan", "Never Grow Old (Dub Mix)", "Floorplan", "Never Grow Old", False),
    ("Floorplan", "Never Grow Old", "Robert Hood", "Never Grow Old", False),
    ("Floorplan", "Never Grow Old", "Floorplan", "Grow Old", False),
])
def test_release_matches(artist, title, release_artist, track, matches):
    release = {"artists": [release_artist], "tracks": [{"title": track, "artists": []}]}
    assert release_matches(release, artist, title) is matches


def test_fingerprint_runs_fpcalc(tmp_path, monkeypatch):
    src = make_wav(tmp_path / "a.wav", rate=44100, frames=22050)
    fp, duration = fingerprint(src, FAKE_FPCALC)
    assert fp.startswith("FAKE-") and duration == 0.5
    monkeypatch.setenv("FAKE_FPCALC_FAIL", "a.wav")
    with pytest.raises(RuntimeError, match="Could not open"):
        fingerprint(src, FAKE_FPCALC)
    with pytest.raises(RuntimeError, match="fpcalc not found"):
        fingerprint(src, str(tmp_path / "no-fpcalc"))


@pytest.mark.parametrize("text, key", [
    ("Am", "Am"), ("A min", "Am"), ("Amin", "Am"), ("A minor", "Am"), ("8A", "Am"), ("8B", "C"),
    ("Bb maj", "A#"), ("Ebm", "D#m"), ("F♯ min", "F#m"), ("C", "C"), ("12A", "C#m"),
    ("Am/C", None), ("13A", None), ("H", None), ("", None),
])
def test_normalize_key(text, key):
    assert normalize_key(text) == key


def test_clean_types_and_drops_junk():
    assert clean({"artist": " A ", "title": "", "year": "2021-03-05", "bpm": "124,5", "key": "?"}) == \
        {"artist": "A", "year": 2021, "bpm": 124.5}
    assert clean({"bpm": "fast", "year": "n/a"}) == {}
