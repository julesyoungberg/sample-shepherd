"""shopping-list: matching a playlist against stems_dir and the inbox, reading the playlist, and
the command. Spotify is a fake: no test opens a browser or the network."""
import json
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request

import jsonschema
import pytest

from sample_shepherd import events
from sample_shepherd.cli import main
from sample_shepherd.ingest import shopping, spotify
from sample_shepherd.ingest.spotify import Track

ID = "0123456789abcdefABCDEF"


def track(artist, title):
    return Track([artist] if isinstance(artist, str) else artist, title, "https://open.spotify.com/track/x")


def buy(inbox, *paths):
    for p in paths:
        (inbox / p).parent.mkdir(parents=True, exist_ok=True)
        (inbox / p).write_bytes(b"")


def filed(stems_dir, folder, artist, title, source="/gone/x.flac"):
    d = stems_dir / folder
    d.mkdir(parents=True)
    (d / "meta.json").write_text(json.dumps({"identity": {"artist": artist, "title": title}, "source": {"path": source}}))
    return d


# ----------------------------------------------------------------------------- matching

@pytest.mark.parametrize("path, artist, title", [
    ("The Lamps - Night Bus - 03 Slow Rain.flac", "The Lamps", "Slow Rain"),            # Bandcamp
    ("The Lamps - Night Bus/03 - Slow Rain.flac", "The Lamps", "Slow Rain"),            # album folder
    ("The Lamps/Night Bus/1-03 Slow Rain.mp3", "The Lamps", "Slow Rain"),
    ("Slow Rain/03. The Lamps - Slow Rain.wav", "The Lamps", "Slow Rain - Remastered 2011"),
    ("The Lamps - Slow Rain (Special Edition).flac", "The Lamps", "Slow Rain - Special Edition"),
    ("Magnus Ostrom - I'm Awake.flac", "Magnus Öström", "I\u2019m Awake"),
    ("10 Ft. Lamp - 99 Rains.flac", "10 Ft. Lamp", "99 Rains"),                         # numbers that aren't track numbers
    ("Ann Lee & Bo - Slow Rain.flac", ["Bo", "Ann Lee"], "Slow Rain feat. Cy"),
    ("山下 - 雨.flac", "山下", "雨"),
])
def test_a_purchase_is_found_by_its_file_name(tmp_path, path, artist, title):
    buy(tmp_path, path)
    [row] = shopping.rows([track(artist, title)], {}, shopping.inbox_tracks(tmp_path))
    assert (row["status"], row["path"], row["bandcamp"]) == ("inbox", str(tmp_path / path), None)


@pytest.mark.parametrize("path, artist, title", [
    ("The Lamps - Slow Rain - 02 Other Song.flac", "The Lamps", "Slow Rain"),           # the album's name, not the track's
    ("Someone Else - Slow Rain.flac", "The Lamps", "Slow Rain"),
    ("The Lamps - Slow Rain (Bo Remix).flac", "The Lamps", "Slow Rain"),
    ("山下 - 雨.flac", "山下", "雪"),
    ("Slow Rain.flac", "The Lamps", "Slow Rain"),                                       # no artist to check
])
def test_a_near_miss_is_still_to_buy(tmp_path, path, artist, title):
    buy(tmp_path, path)
    [row] = shopping.rows([track(artist, title)], {}, shopping.inbox_tracks(tmp_path))
    assert (row["status"], row["path"]) == ("to-buy", None)


def test_tags_find_a_purchase_its_file_name_does_not(tmp_path):
    buy(tmp_path, "dl_8841.flac")
    inbox = shopping.inbox_tracks(tmp_path, read_tags=lambda p: {"artist": "The Lamps", "title": "Slow Rain"})
    assert shopping.rows([track("The Lamps", "Slow Rain")], {}, inbox)[0]["status"] == "inbox"


def test_split_wins_over_inbox_and_a_damaged_meta_is_reported(tmp_path):
    # ingest leaves the source in the inbox, so a split track is usually in both places
    buy(tmp_path / "inbox", "The Lamps - Slow Rain.flac")
    done = filed(tmp_path / "stems", "Dub/The Lamps - Slow Rain [90 Am]", "The Lamps", "Slow Rain")
    unknown = filed(tmp_path / "stems", "Unsorted/Bo - Dusk", None, None, source="/gone/Bo - Dusk.wav")
    bad = filed(tmp_path / "stems", "Dub/Bad", "x", "y") / "meta.json"
    bad.write_text("{")
    split, damaged = shopping.split_tracks(tmp_path / "stems")
    got = shopping.rows([track("The Lamps", "Slow Rain"), track("Bo", "Dusk")], split,
                        shopping.inbox_tracks(tmp_path / "inbox"))
    assert [(r["status"], r["path"]) for r in got] == [("split", str(done)), ("split", str(unknown))]
    assert damaged == [str(bad)]


def test_store_links_search_for_the_artist_and_title():
    links = shopping.store_links(track(["AC/DC", "Bo"], "Rain & Sun? (Remastered)"))
    assert links == {"bandcamp": "https://bandcamp.com/search?q=AC%2FDC+Rain+%26+Sun%3F&item_type=t",
                     "qobuz": "https://www.qobuz.com/ca-en/search/tracks/AC%2FDC%20Rain%20%26%20Sun%3F"}


# ----------------------------------------------------------------------------- Spotify

@pytest.mark.parametrize("text", [ID, f"spotify:playlist:{ID}", f"https://open.spotify.com/playlist/{ID}?si=abc",
                                  f"https://open.spotify.com/intl-fr/playlist/{ID}"])
def test_playlist_links(text):
    assert spotify.playlist_id(text) == ID


@pytest.mark.parametrize("text", ["To Sample", f"https://open.spotify.com/album/{ID}", f"https://evil.example/playlist/{ID}"])
def test_other_links_are_refused(text):
    with pytest.raises(ValueError, match="not a Spotify playlist link"):
        spotify.playlist_id(text)


def test_every_page_is_read_and_items_that_are_not_tracks_are_counted():
    def item(n):
        return {"item": {"type": "track", "name": f"T{n}", "artists": [{"name": "A"}], "external_urls": {"spotify": "u"}}}
    pages = {0: [item(n) for n in range(99)] + [{"item": None}],
             100: [{"item": {"type": "episode", "name": "E"}},
                   {"item": {"type": "track", "name": "Local", "artists": [{"name": ""}], "external_urls": {}}}]}
    asked = []

    def request(url, token):
        asked.append((url, token))
        return {"total": 102, "items": pages[int(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["offset"][0])]}

    tracks, left_out = spotify.tracks(ID, "tok", request=request)
    assert len(tracks) == 100 and left_out == 2 and tracks[-1] == Track([], "Local", None)
    assert [t for _, t in asked] == ["tok", "tok"] and asked[0][0].startswith(f"{spotify.API}/playlists/{ID}/items?")


def browser(answer):
    """A browser that goes straight back to the redirect address with `answer(state)`."""
    def visit(url):
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).items()}
        visit.asked = q

        def go():
            address = urllib.parse.urlsplit(q["redirect_uri"])
            # Chrome opens spare connections it sends nothing on; they mustn't block the answer
            idle = socket.create_connection((address.hostname, address.port))
            for path in ("/favicon.ico", f"/callback?{urllib.parse.urlencode({'code': 'forged', 'state': 'wrong'})}",
                         f"/callback?{urllib.parse.urlencode(answer(q['state']))}"):
                try:
                    opener.open(q["redirect_uri"].removesuffix("/callback") + path, timeout=5).read()
                except urllib.error.HTTPError:
                    pass
            idle.close()
        threading.Thread(target=go, daemon=True).start()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return visit


def test_sign_in_trades_the_code_spotify_sent_back_for_a_token():
    import base64
    import hashlib
    sent = {}

    def request(url, form):
        sent.update(form, url=url)
        return {"access_token": "tok"}

    visit = browser(lambda state: {"code": "c1", "state": state})
    assert spotify.sign_in("client", open_browser=visit, request=request, seconds=20) == "tok"
    assert sent["url"] == spotify.TOKEN and sent["code"] == "c1"         # not the forged one
    assert visit.asked["scope"] == "playlist-read-private" and visit.asked["client_id"] == "client"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(sent["code_verifier"].encode()).digest()).rstrip(b"=").decode()
    assert visit.asked["code_challenge"] == challenge and sent["redirect_uri"] == visit.asked["redirect_uri"]


def test_a_refused_or_unanswered_sign_in_is_an_error():
    refuse = browser(lambda state: {"error": "access_denied", "state": state})
    with pytest.raises(ValueError, match="access_denied"):
        spotify.sign_in("client", open_browser=refuse, seconds=20)
    with pytest.raises(ValueError, match="no answer from Spotify"):
        spotify.sign_in("client", open_browser=lambda url: None, seconds=0.05)


# ----------------------------------------------------------------------------- the command

SETTINGS = f'[ingest]\ninbox = "inbox"\nstems_dir = "stems"\nplaylist = "{ID}"\nspotify_client_id = "client"\n'


@pytest.fixture
def cli(tmp_path, monkeypatch, capfd):
    conf = tmp_path / "c.toml"
    monkeypatch.setattr(spotify, "sign_in", lambda client_id: f"token for {client_id}")
    monkeypatch.setattr(spotify, "tracks", lambda playlist, token: (
        [track("The Lamps", "Slow Rain"), track("Bo", "Dusk"), track("Cy", "Dawn")], 1))
    buy(tmp_path / "inbox", "Bo - Dusk.flac")
    filed(tmp_path / "stems", "Dub/The Lamps - Slow Rain", "The Lamps", "Slow Rain")

    def _run(*args, settings=SETTINGS):
        conf.write_text(settings)
        code = main(["--config", str(conf), *args])
        return code, *capfd.readouterr()
    return _run


def test_the_command_lists_what_to_buy_first(cli):
    code, out, err = cli("shopping-list")
    assert code == 0 and "3 tracks: 1 split, 1 in the inbox, 1 to buy" in out
    assert out.index("Cy - Dawn") < out.index("bandcamp.com/search") < out.index("Bo - Dusk") < out.index("Slow Rain")
    assert "Spotify removed): 1" in err


def test_json_rows_match_the_schema(cli):
    code, out, _ = cli("--json", "shopping-list")
    got = [json.loads(line) for line in out.splitlines()]
    schema = json.loads(events.schema_path().read_text())
    for e in got:
        jsonschema.validate(e, schema)
    assert [e["status"] for e in got if e["type"] == "row"] == ["split", "inbox", "to-buy"]
    assert got[-1]["summary"] == {"split": 1, "inbox": 1, "to-buy": 1, "tracks": 3}


def test_missing_settings_are_named(cli):
    code, out, err = cli("shopping-list", settings='[ingest]\ninbox = "inbox"\n')
    assert code == 2 and "set playlist, spotify_client_id, stems_dir under [ingest]" in err
