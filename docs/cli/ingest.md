# Ingesting purchased tracks

`sample-shepherd ingest` turns tracks you bought (Bandcamp, Beatport and so on) into stems
and loops:

- **On your computer:** whole stems and the full mix, by genre, for Ableton.
- **On the Digitakt:** 4- and 8-bar loops, curated by Fourier, under one top-level folder
  (for example `/STEMS`), apart from the rest of your library.

Finding and buying tracks (Samplette, stores) is up to you; ingest starts from the files.

## Setup

1. Install the extra and two system tools:

   ```bash
   uv tool install --reinstall 'sample-shepherd[ingest] @ git+https://github.com/julesyoungberg/sample-shepherd'
   brew install ffmpeg chromaprint      # ffmpeg decodes audio; chromaprint gives fpcalc
   ```

   The extra holds Demucs (stem splitting, brings PyTorch), Essentia (tempo, key, loudness),
   pyacoustid, discogs-client, mutagen (tags) and Modal. Essentia is AGPL-3.0 and mutagen is
   GPL-2.0+, so this extra is never bundled into the desktop app.
2. Set two environment variables (keep them out of the config file):
   - `ACOUSTID_API_KEY`: an application key from [acoustid.org](https://acoustid.org/new-application).
   - `DISCOGS_TOKEN`: a personal access token from [Discogs settings](https://www.discogs.com/settings/developers).

   Without one, that lookup is skipped and the track is flagged.
3. Add an `[ingest]` section to your config ([all settings](configuration.md#settings)):

   ```toml
   [ingest]
   inbox = "~/Music/Purchased"
   stems_dir = "~/sample-shepherd/stems"
   ```

   Both should be on a local disk: Demucs and Fourier read every file, and a cloud-synced
   folder downloads on demand. Keep `stems_dir` outside every folder in your main Fourier
   config's `library` list, or the main build picks up the loops too. Each track takes about 0.8 to 1.2 GB once loops are cut.
4. Splitting runs on your computer's GPU when PyTorch can use one (an Apple M-series Mac
   or an NVIDIA card), else on the CPU, which is about 10 times slower. Optional:
   `runner = "modal"` splits on a [Modal](https://modal.com) GPU instead. Run `modal setup`
   once to sign in. Model weights are cached in a Modal volume.

## Running it

```bash
sample-shepherd ingest --dry-run          # what's to do for each file, with a time and disk estimate
sample-shepherd ingest                    # everything in [ingest] inbox
sample-shepherd ingest ~/Downloads/x.flac # or given files and folders
```

It reads wav, aiff, flac and mp3. The inbox is only read: nothing is written next to your
purchases, and `stems_dir` may not be inside it (or the other way round).

Each file goes through five stages:

1. **identify:** the file's tags, then a Chromaprint fingerprint looked up on AcoustID,
   then Discogs for release, year, label and styles. A match AcoustID scores under
   `min_confidence`, or a Discogs release whose artist and title don't match, is flagged
   and not used. Ingest never guesses.
2. **analyze:** tempo and key from the tags when the store wrote them (Beatport does),
   otherwise detected from the audio. Loudness (LUFS) is always measured.
3. **split:** Demucs `htdemucs_ft` (drums, bass, other, vocals) or `htdemucs_6s` (adds guitar
   and piano). Stems quieter than `drop_below_db` are dropped.
4. **slice:** each stem is cut into 4- and 8-bar loops from the first beat. Loops longer
   than 20 seconds are skipped (Fourier's limit), and so are silent ones.
5. **file:** the full mix is converted to WAV, every file is tagged, and the track folder
   is moved into place.

### Hint files

Put a `.txt` or `.json` file with the same name next to a track to keep where you found it.
In a `.txt`, the first link is kept as `samplette_url` and the other lines as notes. Both end
up in `meta.json`. A hint is never used to identify the track.

### Stopping and resuming

Each stage's result is saved in `<stems_dir>/.ingest/` before the next starts. Rerun the
same command after a crash or Ctrl-C: finished stages are skipped, and finished tracks are
reported as skipped. One failing file doesn't stop the others; the command exits 1 at the
end if any failed.

To redo a track from the start (say, after adding `ACOUSTID_API_KEY` or `DISCOGS_TOKEN`, or
after fixing its tags), move its folder out of `stems_dir` and delete its progress file,
`<stems_dir>/.ingest/<sha256>.json` (the hash is in the track's `meta.json`). Changing
`[ingest] model` redoes split and slice by itself for tracks not yet filed.

## Shopping list

```bash
sample-shepherd shopping-list
```

Checks a Spotify playlist (say, one where you keep tracks to sample) against `stems_dir` and
the inbox, and lists each track as:

- **To buy:** with a Bandcamp and a Qobuz (Canadian store) search link. The links only open a
  search, so the track may not be sold there. Nothing is ever bought, and no store is signed in to.
- **In the inbox:** bought, not split yet.
- **Split:** ingest has filed its stems.

It only reads. Setup, once:

1. In the [Spotify developer dashboard](https://developer.spotify.com/dashboard), create an app with
   the redirect URI `http://127.0.0.1:8888/callback` and the Web API ticked.
   Spotify asks for a Premium account and allows one such app per person, so if you have one
   already, add the redirect URI to it instead.
2. Add its Client ID (not the secret) and the playlist's link (Share, Copy link to playlist) to
   your config:

   ```toml
   [ingest]
   playlist = "https://open.spotify.com/playlist/..."
   spotify_client_id = "..."
   ```

Each run opens your browser to sign in to Spotify, which returns by itself after the first
time. Spotify only shares a playlist's tracks with an app its owner is signed in to. The sign-in
can only read playlists, and nothing from it is saved.

A track counts as bought or split when its title and one of its artists match. Purchases are
matched by their tags (these need the `[ingest]` extra) and by file and folder names such as
`Artist - Album - 01 Title`. A near miss, like a remix or a live version, is listed as still to
buy, so check your folder before you buy. Zipped albums aren't looked into: unpack them first.

## What you get

```
<stems_dir>/
  Deep House/                         genre: the first Discogs style, else the genre tag, else Unsorted
    Artist - Title [124 Am]/
      meta.json
      mix.wav                         the full mix, WAV 44.1 kHz 24-bit
      drums.wav  bass.wav  other.wav  vocals.wav
      loops/
        drums/  Artist - Title drums 124 Am 4bar 01.wav ...
```

Every WAV is tagged with artist, title, release, year, label, genre, BPM and key. A track
that ingest couldn't identify (no confident artist and title) goes in `Unsorted`, named from its file name.

`meta.json` records where each value came from, what was dropped, and `flagged`: a list of
what a person should check. Its shape:

```json
{
  "version": 1,
  "source": {"path": "...", "sha256": "...", "format": "flac", "duration_s": 301.2},
  "hint": {"samplette_url": "...", "notes": "...", "file": "Artist - Title.txt"},
  "identity": {"artist": "...", "title": "...", "release": "...", "year": 1998, "label": "...",
               "styles": ["Deep House"], "source": "discogs", "confidence": 0.93,
               "acoustid": "...", "musicbrainz_recording": "...", "discogs_release": 12345},
  "analysis": {"bpm": 124.0, "bpm_source": "tags", "key": "Am", "key_source": "detected",
               "lufs": -8.4, "grid_start_s": 0.12, "duration_s": 301.2},
  "split": {"model": "htdemucs_ft", "kept": {"drums": "drums.wav"}, "dropped": {"vocals": -63.1}},
  "loops": {"drums": 32},
  "flagged": [],
  "genre": "Deep House",
  "tool": "sample-shepherd 0.1.0"
}
```

Keys are spelled with sharps (`A#m`, not `Bbm`), the same whether they came from tags or
were detected.

## Getting the loops onto the Digitakt

The loops get a Fourier build of their own, so your main library never sees them:

```bash
sample-shepherd organize build --stems                    # into [ingest] master
sample-shepherd export render digitakt_2_50_4 --stems --out renders/stems
sample-shepherd plan --listing listing.csv --used used.csv --export renders/stems --dest /STEMS --out stems-plan.csv
sample-shepherd sync --plan stems-plan.csv
```

`--stems` sets `FOURIER_LIBRARY` to `stems_dir` and `FOURIER_HOME` to `[ingest]
fourier_home` for that run. Your Fourier config (preset, overlay, devices) is still used and
never written. Fourier skips the whole stems and the mix (they're over 60 seconds) and sorts
the loops by kind. It also runs Fourier with `--set curate_config.VENDORS=first-folder`, so
each genre folder is a vendor and each track folder (`genre/track`) a pack, whatever layout
Fourier would detect on its own. So no genre fills more than 40% of a category, and no track
more than 20% of an instrument category. Fourier's pack-based naming rules see the genre as
the pack.

## Limits

- Loops start on the first detected beat, taken as the start of a bar. Most dance music
  starts on a downbeat; a track that doesn't gets loops that start mid-bar.
- When the tagged tempo and the detected one disagree, the tag wins and the track is
  flagged: check that its loops start on the beat.
- Time estimates in `--dry-run` are rough guesses until measured on real runs.
- On Modal, the stems come back in the function's return value. Very long tracks may need
  a change to go through a Modal volume instead.
