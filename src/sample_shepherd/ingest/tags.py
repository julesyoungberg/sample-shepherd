"""Read a source's tags and write ours into WAVs, with mutagen (the `[ingest]` extra).

Keys, in and out: artist, title, album, year (int), label, genre, bpm (float), key ("Am",
"F#", "A#m": sharps only, so one key has one spelling in folder names and tags).
"""
from __future__ import annotations

import re
from pathlib import Path

#: our key -> its ID3 frame (MP3, WAV and AIFF all carry ID3)
ID3_FRAMES = {"artist": "TPE1", "title": "TIT2", "album": "TALB", "year": "TDRC", "label": "TPUB",
              "genre": "TCON", "bpm": "TBPM", "key": "TKEY"}
#: our key -> Vorbis comment names (FLAC), first one present wins
VORBIS_NAMES = {"artist": ("artist",), "title": ("title",), "album": ("album",), "year": ("date", "year"),
                "label": ("label", "organization", "publisher"), "genre": ("genre",), "bpm": ("bpm",),
                "key": ("initialkey", "key")}

NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_NOTE_INDEX = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
#: Camelot wheel number -> (minor "A", major "B") as indexes into NOTES
_CAMELOT = {1: (8, 11), 2: (3, 6), 3: (10, 1), 4: (5, 8), 5: (0, 3), 6: (7, 10), 7: (2, 5),
            8: (9, 0), 9: (4, 7), 10: (11, 2), 11: (6, 9), 12: (1, 4)}
_KEY = re.compile(r"([A-G])\s*(#|♯|b|♭|sharp|flat)?\s*(m|min|minor|maj|major|M)?", re.I)


def read_tags(path: Path) -> dict:
    """The tags a wav, aiff, flac or mp3 carries, cleaned; unreadable values are left out."""
    import mutagen
    from mutagen.id3 import ID3

    f = mutagen.File(path)
    tags = f.tags if f is not None else None
    if tags is None:
        return {}
    raw = {}
    if isinstance(tags, ID3):
        for key, frame_id in ID3_FRAMES.items():
            frame = tags.get(frame_id)
            if frame and frame.text:
                raw[key] = str(frame.text[0])
    else:
        for key, names in VORBIS_NAMES.items():
            for name in names:
                if tags.get(name):
                    raw[key] = str(tags[name][0])
                    break
    return clean(raw)


def clean(raw: dict) -> dict:
    """Raw tag strings -> our keys and types. A year, bpm or key that won't parse is dropped."""
    out = {}
    for k, v in raw.items():
        v = v.strip()
        if not v:
            continue
        if k == "year":
            m = re.match(r"\d{4}", v)
            if m:
                out[k] = int(m.group(0))
        elif k == "bpm":
            try:
                bpm = float(v.replace(",", "."))
            except ValueError:
                continue
            if bpm > 0:
                out[k] = bpm
        elif k == "key":
            key = normalize_key(v)
            if key:
                out[k] = key
        else:
            out[k] = v
    return out


def normalize_key(text: str) -> str | None:
    """"A min", "Amin", "A minor", "8A", "Bb maj", "F♯m" -> "Am", "Am", "Am", "Am", "A#", "F#m".
    None for anything else: a wrong key is worse than none."""
    text = text.strip()
    m = re.fullmatch(r"(1[0-2]|[1-9])\s*([AB])", text, re.I)
    if m:
        minor, major = _CAMELOT[int(m.group(1))]
        return NOTES[minor] + "m" if m.group(2).upper() == "A" else NOTES[major]
    m = _KEY.fullmatch(text)
    if not m:
        return None
    letter, accidental, quality = m.groups()
    i = _NOTE_INDEX[letter.upper()]
    if accidental:
        i += 1 if accidental.lower() in ("#", "♯", "sharp") else -1
    is_minor = quality is not None and quality != "M" and quality.lower() in ("m", "min", "minor")
    return NOTES[i % 12] + ("m" if is_minor else "")


def write_tags(wav: Path, tags: dict) -> None:
    """Write our keys into the WAV's ID3 chunk. Keys missing from `tags` are left as they are."""
    from mutagen import id3
    from mutagen.wave import WAVE

    w = WAVE(wav)
    if w.tags is None:
        w.add_tags()
    for key, frame_id in ID3_FRAMES.items():
        if tags.get(key) not in (None, ""):
            value = tags[key]
            if key == "bpm":
                value = str(int(round(value)))   # TBPM is an integer by the ID3 spec
            w.tags.setall(frame_id, [getattr(id3, frame_id)(encoding=3, text=[str(value)])])
    w.save()
