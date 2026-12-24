"""Read a Spotify playlist's tracks through Spotify's Web API.

Spotify only gives a playlist's tracks to an app its owner is signed in to, so each run opens
the browser for that sign-in (OAuth with PKCE, no client secret). The access token stays in
memory: nothing is saved, and Spotify returns straight away once the app has been allowed.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Callable

AUTHORIZE = "https://accounts.spotify.com/authorize"
TOKEN = "https://accounts.spotify.com/api/token"
API = "https://api.spotify.com/v1"
#: read-only, and enough for a private playlist
SCOPE = "playlist-read-private"
SIGN_IN_SECONDS = 180
PAGE = 100          # the most items Spotify returns per request


@dataclass
class Track:
    artists: list[str]
    title: str
    url: str | None          # its Spotify page; None for a local file in the playlist


def playlist_id(text: str) -> str:
    """The id in a playlist's share link, its spotify: URI, or the id itself."""
    m = re.fullmatch(r"(?:https://open\.spotify\.com/(?:intl-\w+/)?playlist/|spotify:playlist:)?"
                     r"([A-Za-z0-9]{22})(?:\?.*)?", text.strip())
    if not m:
        raise ValueError(f"not a Spotify playlist link: {text!r} (in Spotify: Share, Copy link to playlist)")
    return m.group(1)


def _request(url: str, *, token: str | None = None, form: dict | None = None) -> dict:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(form).encode() if form else None)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        why = {403: "only a playlist you own or collaborate on can be read",
               404: "no such playlist, or it isn't visible to the account you signed in with",
               429: "too many requests; try again in a minute"}.get(e.code, e.reason)
        raise ValueError(f"Spotify refused the request ({e.code}): {why}") from None
    except urllib.error.URLError as e:
        raise ValueError(f"couldn't reach Spotify: {e.reason}") from None


def sign_in(client_id: str, *, open_browser: Callable[[str], object] = webbrowser.open,
            request=_request, seconds: float = SIGN_IN_SECONDS) -> str:
    """An access token for the account the user signs in with. Spotify sends the browser back
    to a one-off server on this computer; with PKCE it accepts any port there."""
    verifier, state = secrets.token_urlsafe(64), secrets.token_urlsafe(16)
    answer: dict[str, str] = {}

    class Callback(BaseHTTPRequestHandler):
        timeout = 1         # Chrome opens spare connections it sends nothing on; don't wait on them

        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            query = dict(urllib.parse.parse_qsl(url.query))
            # Ignore anything that isn't Spotify answering this sign-in (a favicon, another page).
            ours = url.path == "/callback" and query.get("state") == state
            if ours:
                answer.update(query)
            self.send_response(200 if ours else 404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"You can close this tab and go back to sample-shepherd." if ours else b"Not found")

        def log_message(self, *args):       # the default logs the URL, which holds the sign-in code
            pass

    with HTTPServer(("127.0.0.1", 0), Callback) as server:
        redirect = f"http://127.0.0.1:{server.server_port}/callback"
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        url = AUTHORIZE + "?" + urllib.parse.urlencode({
            "client_id": client_id, "response_type": "code", "redirect_uri": redirect, "state": state,
            "scope": SCOPE, "code_challenge_method": "S256", "code_challenge": challenge})
        print(f"opening Spotify in your browser to read the playlist. If nothing opens, go to:\n{url}",
              file=sys.stderr, flush=True)
        open_browser(url)
        deadline = time.monotonic() + seconds
        while not answer and (left := deadline - time.monotonic()) > 0:
            server.timeout = left
            server.handle_request()
    if not answer:
        raise ValueError(f"no answer from Spotify after {seconds:.0f} s; run it again and allow the sign-in")
    if "code" not in answer:
        raise ValueError(f"Spotify sign-in didn't go through: {answer.get('error', 'no code sent back')}")
    return request(TOKEN, form={"grant_type": "authorization_code", "code": answer["code"], "redirect_uri": redirect,
                                "client_id": client_id, "code_verifier": verifier})["access_token"]


def tracks(playlist: str, token: str, *, request=_request) -> tuple[list[Track], int]:
    """(tracks in playlist order, how many items had no track: episodes and removed songs)."""
    out: list[Track] = []
    left_out = offset = 0
    while True:
        page = request(f"{API}/playlists/{playlist}/items?" + urllib.parse.urlencode({"limit": PAGE, "offset": offset}),
                       token=token)
        for entry in page["items"]:
            item = entry.get("item")
            if not item or item.get("type") != "track":
                left_out += 1
                continue
            out.append(Track([a["name"] for a in item["artists"] if a.get("name")], item["name"],
                             (item.get("external_urls") or {}).get("spotify")))
        offset += PAGE
        if offset >= page["total"]:
            return out, left_out
