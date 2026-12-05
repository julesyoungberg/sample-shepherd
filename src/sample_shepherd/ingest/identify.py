"""Who made a track: its tags, else a Chromaprint fingerprint looked up on AcoustID, then
Discogs for release, year, label and styles.

A weak or mismatched result is flagged for a person to check, never used as a guess. Keys
come from ACOUSTID_API_KEY and DISCOGS_TOKEN; a missing one skips that lookup with a flag.
A network error raises, so the stage isn't saved and a rerun tries again.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import unicodedata
from itertools import islice
from pathlib import Path

USER_AGENT = "sample-shepherd/0.1"
#: Discogs releases checked per track; each costs one request
DISCOGS_CANDIDATES = 5


def identify(source: Path, tags: dict, hint: dict | None, *, fpcalc: str, min_confidence: float,
             acoustid_lookup=None, discogs_search=None, run=subprocess.run, env=os.environ) -> dict:
    """The meta.json "identity" object for `source`. `hint` is context for a person reading
    meta.json and is never used to set a field. `source` in the result names the last lookup
    that set or confirmed artist and title."""
    acoustid_lookup = acoustid_lookup or _acoustid_lookup
    discogs_search = discogs_search or _discogs_search
    ident = {"artist": None, "title": None, "release": None, "year": None, "label": None, "styles": [],
             "source": None, "confidence": None, "acoustid": None, "musicbrainz_recording": None,
             "discogs_release": None, "flagged": []}
    flagged = ident["flagged"]

    if tags.get("artist") and tags.get("title"):
        ident.update(artist=tags["artist"], title=tags["title"], source="tags")
    elif not env.get("ACOUSTID_API_KEY"):
        flagged.append("AcoustID lookup skipped: set ACOUSTID_API_KEY to identify untagged files")
    else:
        fp, duration = fingerprint(source, fpcalc, run)
        best = best_acoustid_match(acoustid_lookup(env["ACOUSTID_API_KEY"], fp, duration))
        if best is None:
            flagged.append("AcoustID found no match")
        elif best["score"] < min_confidence:
            ident["confidence"] = best["score"]
            flagged.append(f"AcoustID best match \"{best['artist']} - {best['title']}\" scored "
                           f"{best['score']:.2f}, below min_confidence {min_confidence}; not used")
        elif best["others"]:
            ident["confidence"] = best["score"]
            flagged.append(f"AcoustID's best match names more than one record (\"{best['artist']} - "
                           f"{best['title']}\", {', '.join(best['others'])}); not used")
        else:
            ident.update(artist=best["artist"], title=best["title"], source="acoustid",
                         confidence=best["score"], acoustid=best["acoustid"],
                         musicbrainz_recording=best["recording"])

    if not (ident["artist"] and ident["title"]):
        flagged.append("no artist and title: tag the file or add them by hand")
    elif not env.get("DISCOGS_TOKEN"):
        flagged.append("Discogs lookup skipped: set DISCOGS_TOKEN to get release, label and styles")
    else:
        releases = discogs_search(env["DISCOGS_TOKEN"], primary_artist(ident["artist"]),
                                  strip_mix(ident["title"]))
        match = next((r for r in releases if release_matches(r, ident["artist"], ident["title"])), None)
        if match is None:
            flagged.append(f"Discogs: none of {len(releases)} releases found matched "
                           f"\"{ident['artist']} - {ident['title']}\"; release, label and styles not set")
        else:
            ident.update(release=match["title"], year=match.get("year") or None,
                         label=(match.get("labels") or [None])[0], styles=list(match.get("styles") or []),
                         discogs_release=match["id"], source="discogs")
    return ident


# ----------------------------------------------------------------------------- fingerprint

def fingerprint(source: Path, fpcalc: str, run=subprocess.run) -> tuple[str, float]:
    """(fingerprint, duration in seconds) from Chromaprint's `fpcalc -json`."""
    try:
        r = run([fpcalc, "-json", str(source)], capture_output=True, text=True)
    except FileNotFoundError:
        raise RuntimeError(f"fpcalc not found ({fpcalc}): install Chromaprint, or set "
                           f"[ingest] fpcalc to its path") from None
    if r.returncode != 0:
        raise RuntimeError(f"fpcalc failed on {source}: {r.stderr.strip() or f'exit {r.returncode}'}")
    try:
        out = json.loads(r.stdout)
        return str(out["fingerprint"]), float(out["duration"])
    except (ValueError, KeyError, TypeError):
        raise RuntimeError(f"fpcalc gave unexpected output for {source}: {r.stdout[:200]!r}") from None


def best_acoustid_match(response: dict) -> dict | None:
    """The highest-scoring recording with a title and artists in an AcoustID lookup response
    (meta=recordings), as {score, acoustid, recording, artist, title, others}. `others` lists
    the other names the same fingerprint carries: one fingerprint can match several records."""
    if response.get("status") != "ok":
        err = response.get("error") or {}
        raise RuntimeError(f"AcoustID lookup failed: {err.get('message') or response.get('status')}")
    best = None
    for result in response.get("results") or []:
        for rec in result.get("recordings") or []:
            artists = rec.get("artists") or []
            if not (rec.get("title") and artists):
                continue
            if best is None or result["score"] > best["score"]:
                best = {"score": float(result["score"]), "acoustid": result.get("id"), "recording": rec.get("id"),
                        "artist": "".join(a["name"] + a.get("joinphrase", "") for a in artists),
                        "title": rec["title"]}
    if best:
        top = next(r for r in response["results"] if r.get("id") == best["acoustid"])
        names = {f"{''.join(a['name'] + a.get('joinphrase', '') for a in rec['artists'])} - {rec['title']}"
                 for rec in top.get("recordings") or [] if rec.get("title") and rec.get("artists")}
        mine = norm(f"{best['artist']} - {best['title']}")
        best["others"] = sorted(n for n in names if norm(n) != mine)
    return best


# ----------------------------------------------------------------------------- matching

_MIX = re.compile(r"\s*[(\[](original|extended|original extended|club)( mix)?[)\]]\s*$", re.I)
_FEAT = re.compile(r"\s*[(\[]?\b(feat|ft|featuring)\b\.?.*$", re.I)
_ARTIST_SPLIT = re.compile(r"\s*(?:,|&|\+|\bx\b|\band\b|\bvs\b\.?|\bwith\b|\bfeat\b\.?|\bft\b\.?|\bfeaturing\b)\s*",
                           re.I)


def norm(text: str) -> str:
    """Lowercase ASCII words only: accents, punctuation and spacing don't decide a match."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"\s*\(\d+\)$", "", text)          # Discogs's "Name (2)" disambiguation
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower().replace("&", " and ")).split())


def strip_mix(title: str) -> str:
    """"Track (Original Mix)" -> "Track"; "feat." credits dropped too. Remixes keep their name."""
    return _MIX.sub("", _FEAT.sub("", title)).strip() or title


def artist_names(artist: str) -> set[str]:
    return {norm(a) for a in _ARTIST_SPLIT.split(artist) if norm(a)}


def primary_artist(artist: str) -> str:
    return _ARTIST_SPLIT.split(artist)[0].strip() or artist


def release_matches(release: dict, artist: str, title: str) -> bool:
    """True when a track on the release has our title and our main artist credited on it
    (or on the release, when the track names none)."""
    want_title, want_artist = norm(strip_mix(title)), norm(primary_artist(artist))
    for track in release.get("tracks") or []:
        if norm(strip_mix(track.get("title") or "")) != want_title:
            continue
        credited = set()
        for a in track.get("artists") or release.get("artists") or []:
            credited |= artist_names(a)
        if want_artist in credited:
            return True
    return False


# ----------------------------------------------------------------------------- network clients

def _acoustid_lookup(api_key: str, fp: str, duration: float) -> dict:
    import acoustid
    try:
        return acoustid.lookup(api_key, fp, duration, meta=["recordings"], timeout=30)
    except acoustid.WebServiceError as e:
        raise RuntimeError(f"AcoustID lookup failed (network or service error): {e}") from e


def _discogs_search(token: str, artist: str, title: str) -> list[dict]:
    """Up to DISCOGS_CANDIDATES releases with this artist and track, as plain dicts."""
    import discogs_client
    import requests
    client = discogs_client.Client(USER_AGENT, user_token=token)
    try:
        return [{"id": r.id, "title": r.title, "year": r.year,
                 "labels": [re.sub(r"\s*\(\d+\)$", "", label.name) for label in r.labels], "styles": r.styles or [],
                 "artists": [a.name for a in r.artists],
                 "tracks": [{"title": t.title, "artists": [a.name for a in t.artists]} for t in r.tracklist]}
                for r in islice(client.search(type="release", artist=artist, track=title), DISCOGS_CANDIDATES)]
    except (discogs_client.exceptions.DiscogsAPIError, requests.RequestException) as e:
        raise RuntimeError(f"Discogs lookup failed (network or service error): {e}") from e
