# Commands

What each command is for, what it reads and writes, and the checks that keep your device
and its projects safe. Every flag is in the [command reference](reference.md);
[Getting started](getting-started.md) runs them in order.

## At a glance

| Command | What it does | Writes / touches |
|---|---|---|
| `config show` / `config init` | Settings in effect / write a starter config | `init`: the config file (never overwrites) |
| `tools` | Which helper tools (`elektroid-cli`, `fourier`) are installed, and what each is needed for | nothing |
| `ingest [PATH...]` | Purchased tracks to tagged stems and loops ([guide](ingest.md)) | `[ingest] stems_dir`; never the sources |
| `organize doctor` | Is Fourier installed and configured? | nothing |
| `organize build` | Runs `fourier build` (`--stems`: the ingested loops, into their own master) | Fourier's outputs |
| `organize diff OLD NEW` | What a build changed, from two masters' `manifest.json` | nothing |
| `organize patches` | Lists our patches to Fourier | nothing |
| `organize install-fourier --dir D` | Clones Fourier at the base commit, applies the patches, `uv sync` | `D` (must not exist) |
| `export profiles` | Lists device profiles | nothing |
| `export render PROFILE` | Runs `fourier render` with our profiles | the output folder |
| `export check RENDER --profile P` | Checks a render against the profile's limits | nothing |
| `export kits RENDER --out D` | 16 slots of one-shots per genre, copied from a render into `GENRES/<genre>/` | `D` (new or empty) |
| `export song-kits SONG... --name N --render R --out D` | A kit of the render's sounds closest to the hits in reference songs, into `ARTISTS/<N>/` | the stems cache; `D` (new or empty) |
| `export stems-layout RENDER --out D` | A stems render laid out by kind of sound (`DRUMS/BREAKS`, `BASS`, `KEYS`, ...) into `STEMS/`, with no BPM folders | `D` (new or empty) |
| `library index LIBRARY` | Indexes a library into SQLite for browsing, with tags from a master | the index file |
| `library ls` | Lists the indexed samples (`--tag` to filter) | nothing |
| `device ls` / `device info` | Connected devices / a device's filesystems and free space | reads the device |
| `device listing --out CSV` | Lists the sample storage: `path,size,hash` | reads the device; writes `CSV` |
| `device rmdir-empty FOLDER... --yes` | Removes folders that hold no files at any depth | **the device** |
| `projects ls` | Lists project slots | reads the device |
| `projects backup` | Downloads projects, one folder per slot, plus `backup-index.csv` | reads the device; writes the backup folder |
| `projects used --backups DIR --out CSV` | Samples the backed-up projects use | `CSV` |
| `recordings copy` | Copies new recordings from the device to the computer ([guide](recordings.md)) | reads the device; writes `[recordings] local_dir` |
| `recordings sort --master M --yes --backups DIR` | Moves copied recordings into category folders on the device | **the device** (moves only) |
| `plan ... --out CSV` | Works out what to upload and delete | `CSV` |
| `plan-edit CSV --exclude ID...` | Turns plan rows off or back on by id | `CSV` |
| `sync --plan CSV` | Carries out a plan, logging each step | **the device** |
| `volca ls` | A Volca Sample 2's filled slots and free memory | reads the Volca |
| `volca upload INPUT...` | Uploads WAVs into the Volca's empty slots | **the Volca** |
| `eval categories` | Scores category sorting (baselines, a Fourier master) against hand labels | nothing, or the `--json` file |
| `eval import-ratings RATINGS --labels CSV` | Adds your Fourier Keep/Misfiled ratings to a label file | the label file |
| `eval sample MASTER --out CSV` | A blank labeling sheet to audition | `CSV` (never overwrites) |

## Rules every command follows

- **`--dry-run` changes nothing.** Every command that writes a file or touches a device
  has it. See [dry runs and the device](#dry-runs-and-the-device) for which ones still read
  the device.
- **Nothing deletes without `--yes`.** Only `sync` deletes, and only rows of a plan you've
  written and can read.
- **One device user at a time.** Commands that talk to a device hold a per-device lock and
  stop with an error if another sample-shepherd process has it, or an `elektroid-cli` one
  started is still running (say after the app ended a stuck command). They can't see
  other programs: close Elektron Transfer and don't run `elektroid-cli` by hand meanwhile.
- **Your source library is read-only.** Fourier reads it; nothing writes to it.
- **`--json` for programs.** Put `--json` before the command (`sample-shepherd --json
  tools`) and stdout carries only JSON events, one per line; the human text goes to stderr.
  See [JSON output](#json-output).

## config

`config init` writes the starter config and refuses if the file exists. `config show`
prints every resolved setting and which file they came from. With `--json`, the `result`
event's summary carries the config file, work folder, tool commands, profile folders and
protected paths, for the app's Settings screen. See [Configuration](configuration.md).

## organize

A thin layer over [Fourier Samples](https://github.com/bvk7787/fourier-samples), run as a
separate program with the environment from `[fourier] env`.

- `organize doctor` finds the `fourier` command and runs `fourier --version`. It exits 1 if
  Fourier isn't found, with the two ways to install it.
- `organize install-fourier --dir D` prints its steps (clone, apply our patches, `uv sync`),
  then runs them. `D` must not exist. With `--dry-run` it only prints the steps.
- `organize build` runs `fourier build`; with `--dry-run`, Fourier's own dry run, which
  writes nothing. Extra Fourier arguments go after `--`. With `--json`, each line Fourier
  writes comes as a `log` event, and a `{"type": "stop"}` line on stdin gives Fourier a
  Ctrl-C (it builds into `<master>.next`, so the master is unchanged unless the stop came
  while swapping it in, which the next build finishes).
- `organize build --stems` builds only the loops from [`ingest`](ingest.md), into
  `[ingest] master`, with `FOURIER_LIBRARY` set to `[ingest] stems_dir` and its own
  `FOURIER_HOME`. `export render PROFILE --stems` renders that master.
- `organize diff OLD NEW` compares a master's `manifest.json` before and after a build
  (give each master folder or manifest file). It matches samples by their source path and
  prints how many moved (another category or file name), were added or removed, and each
  category's count before and after. To compare against the master as it was, copy its
  `manifest.json` before the build.
  It warns when the two masters read different source folders (`src_roots` in the
  manifest), since then a sample's source path can differ when the file didn't move.
- `organize patches` lists [our patches](../fourier-patches.md) to Fourier.

## export

- `export profiles` lists every profile: yours from `[export] profile_dirs` first, then the
  bundled ones.
- `export render PROFILE` runs `fourier render` with our profiles. It stops early on an
  unknown profile name. `--from` and `--out` default to Fourier's config.
- `export check RENDER --profile P` reads the render and reports what the device would
  refuse or hide: too many files in a folder, folders too deep, the wrong sample rate or
  bit depth, and (for Elektron profiles) names over 32 characters. It exits 1 if it finds
  anything, so it works in scripts, and 2 if the render folder isn't there. With `--json`, each issue is a `row` event (kind
  `issue`, with `path` and `problem`), all of them whatever `--show` says; the app's Export
  screen lists these.
- `export kits RENDER --out D` builds genre kits: one folder per genre, `GENRES/<genre>/`,
  of 16 slots to load onto a Digitakt's 16 tracks, with `--choices` sounds a slot (default
  3) to pick from by ear. Copies come from the render, so they're already in the device's
  format.
  - Genres come from the `genre:` tags in the library index (`--db`, default
    `<work_dir>/library.sqlite`). Index the master the render came from with
    `library index MASTER --genres FILE` first. Each render file is matched to its index row
    by category and file name.
  - Slots: 2 kicks, 2 snares, a clap, a closed and an open hat, 4 percs, a tom, a bass, a
    stab, a vocal and an FX. Only one-shots (`kind:loop` is skipped); each pick takes from
    the pack used least so far, so a kit mixes packs. The picks are the same on every run
    with the same inputs.
  - File names start with the slot, role and choice (`01 KICK a ...`), so a slot's choices sit
    together. A name past the device's 32 characters is cut from the middle, keeping its last
    two words, where the library puts a BPM, key or note (`12 BASS b A_very_long_bas_124_Dm`).
    `D/kits.csv` lists every pick with its pack and render path. A slot no tagged pack can fill stays short.
  - `D` must be new or empty, and outside the render (only read). `--dry-run` lists every
    pick and the total size and writes nothing.
  - To put kits on the device: `plan --export D --folders GENRES ...`, then `sync`.
- `export song-kits SONG... --name N --render R --out D` builds one kit, `ARTISTS/<N>/`, of
  the render's one-shots that sound most like the hits in some songs: say a few tracks by an
  artist. Same 16 slots, `--choices` and file names as `export kits`.
  - `--kits FILE` builds several kits in one run instead, into one `ARTISTS/` and `kits.csv`.
    The file is TOML, one line per kit: `MIRACLES = ["~/Music/a.mp3", "~/Music/b.mp3"]`.
    Built together, kits avoid sharing kicks: each kick's mean likeness to every kick hit of
    every kit is taken off its likeness first, so a kick that's like all of them doesn't win
    every kit.
  - `--vary TOMS`, `SUB`, `STABS` or `FX` (repeat for several; off by default) does the same
    for that category, over the hits that can fill it. Without it, a few toms, basses, stabs
    and FX sounds can land in most kits.
  - The songs are only references. They're read, never copied into a library, a master, a
    render or the device. Their stems and hits are kept in `<work_dir>/reference/<sha256>/`,
    so a second kit from the same song doesn't split it again.
    The command refuses to run when that folder is inside, or holds, a library source folder
    (the master's `src_roots`) or `[ingest] stems_dir`, since the next `organize` would take
    the stems in as samples.
  - Each song is split into stems with ingest's Demucs settings (`[ingest] model` and
    `runner`; needs the `[ingest]` extra). The `--hits` loudest hits of each stem (default
    16) are searched for in
    Fourier's CLAP index, which needs Fourier patch 0015 (`fourier search --json`, see
    [Fourier patches](../fourier-patches.md)).
  - A drums hit is cut from its onset to the next one (at most 0.6 s). Bass, vocal and
    other hits are cut to 1 s whatever comes next, so a vocal or a bass note isn't matched
    as a clipped one-shot.
  - A drums hit with at least 60% of its energy below 150 Hz is a kick hit. It's cut to 0.5 s
    instead, keeping only the part below 200 Hz after the next onset, so the kick's tail
    stays and the drums that follow drop out. A kick cut short only matches short, gated
    kicks.
  - Each hit votes for its 10 closest sounds in the render, among the categories its stem can
    fill: kick hits for `KICKS`, other drums hits for the other drum categories, bass for
    `SUB`, vocals for `VOX`, other for `STABS` and `FX`. A sound's score is its likeness summed over its votes, so a sound like many
    hits in the songs beats one like a single hit, and a slot takes its role's top scorers.
  - Roles that are rarely a hit's closest match (open hats, toms) can run short. Their
    remaining slots take sounds from a second vote, where each hit votes for its 10 closest
    sounds of each role. These only come after every sound the main vote ranked. The main
    vote reads each hit's 300 closest library sounds; the second reads 1,000, so long toms
    and open hats are found.
  - Only clean kicks get votes: more than half their energy below 150 Hz, at least 0.25 s
    long, and falling by 30 dB from their loudest 20 ms to their last 60 ms without rising
    again by 3 dB. Open hats, toms, `SUB`, `STABS`, `VOX` and `FX` only take sounds at least
    0.3 s long. Each sound a hit matches is checked once per run.
  - Library sounds the render doesn't hold don't count; the index (`--db`) and the master's
    manifest trace each one to its render file. A role no hit came close to stays short. The run says how
    many matched sounds are in the master and in the render, and stops with the likely cause
    when none are in the render.
  - Fourier is checked for `search --json` before anything is split. `--dry-run` lists the
    songs with a rough time estimate and writes nothing. To put the kit on the device:
    `plan --export D --folders ARTISTS ...`, then `sync`.
- `export stems-layout RENDER --out D` lays out a stems render (`export render --stems`) by
  the kind of sound, for `STEMS/` on the device. BPM and key stay in the file names; no
  folder is named by BPM.
  - Folders: `DRUMS/BREAKS`, `DRUMS/TOPS`, `DRUMS/PERCUSSION`, `BASS`, `VOCALS`, `KEYS`,
    `GUITAR`, `HORNS-WINDS`, `STRINGS`, `SYNTHS`, `TEXTURES-FX` and `OTHER`. The names are
    one table, `FOLDERS` in `export/stems_layout.py`.
  - The stem a loop was cut from decides first: bass, vocals, guitar and keys (piano).
    Guitar and piano stems need `[ingest] model = "htdemucs_6s"`. Fourier's category never
    decides, since it partly comes from file names: a song called "Crash No Crash" doesn't
    make its loops cymbals.
  - Drum loops and loops of the "other" stem are sorted by CLAP: the loop's sound against a
    text description of each kind, FX included, with Fourier's `search --json` (patch
    0015). Raw likeness differs from one description to the next, so each kind's scores are
    compared among the loops of the same stem (z-scores). A loop goes to a kind only when it
    stands out for that kind, clearly more than for the next, and at least 0.05 above the
    kind's average likeness (so a kind nothing really matches takes no loops); otherwise drums
    go to `BREAKS` and the rest to `OTHER`. The run says how
    many got no CLAP score, and stops when none did (the search's paths don't match the
    stems folder). Fourier's `SLICE` copies of drum loops are left out.
  - Fourier routes vocal loops to `VOX`, which takes one-shots only, so `VOCALS` also takes
    the `--vocals` loudest 4-bar vocal loops of each track (default 2), never two next to
    each other, straight from `[ingest] stems_dir`. They're converted to 48 kHz 16-bit WAV
    with ffmpeg, as the render's loops are, and named like them:
    `Marcus_Fjellstr~vocals_90.4_Dm_4bar_01`.
  - A folder of more than 50 loops (the Digitakt profiles' limit) splits by how bright its
    loops sound, darkest first: `deep`, `dark`, `warm`, `bright`, `airy` (or fewer of
    these). Brightness is zero crossings a second in the middle 2 s of the loop. The cut-offs
    are fixed per kind (`BRIGHTNESS_CUTS` in `export/stems_layout.py`), so "dark" means the
    same every run and a loop keeps its part when others are added. A part still over 50,
    and a kind with no cut-offs, splits in file-name order into parts named by their first
    and last names, such as `01_Ama-Ben`, so a track's loops stay together. Fourier's folder
    names aren't used, since they partly come from song titles.
  - `--master` defaults to `[ingest] master`. `D` must be new or empty, and outside the
    render, the master and the stems folder. Two files the device would store under one
    path (letter case or accents aside) stop the run before anything is copied. `--dry-run` prints the count per folder and
    writes nothing.
  - To put it on the device: `plan --export D --folders STEMS --moves-from OLD --used U
    --prune ...`, then `sync`. `OLD` is the export the device's `STEMS/` was synced from;
    keep it until that sync is done. A loop whose old file has the same bytes is moved
    instead of uploaded again. A re-split track's loop can keep its name with new audio, so
    names alone never decide.
## library

- `library index LIBRARY` reads a library folder (a Fourier master, or any folder of samples)
  and writes a SQLite index of it: one row per audio file in a `samples` table, with its
  path and folder (relative to the library), category, duration, sample rate, channels,
  size and SHA-256 content hash. The desktop app's library browser reads this file.
- The library is only read. The index can't go inside it: `--db` defaults to
  `<work_dir>/library.sqlite`, and an index path inside the library is refused.
- A rerun only reads files that are new or whose size or modification time changed, and
  drops rows for files that are gone. One index holds one library; pass another `--db`
  for another.
- A file it can't read (a broken symlink, no read permission) is skipped and listed on
  stderr; the rest is still indexed.
- The category is the first folder named after one (`KICKS/...`, or `DRUMS/01_KICKS/...` in
  a four-level render). Files in no category folder have none.
- Duration, sample rate and channels come from the WAV header; for other formats they're
  empty.
- `--ratings $FOURIER_HOME/ratings.json` fills the `rating` column with your Fourier review
  verdict (`keep`, `drop` or `misfiled`), matched by the master path each rating records.
  The file is only read. Ratings are applied on every run that passes the flag, so a new
  rating reaches files that didn't change; a run without it keeps the ratings already there.
- Tags: when the library is a Fourier master (it has `manifest.json`), every sample gets
  tags, written `source:value`. `pack:` is its source pack folder; `kind:` Fourier's labels
  (`oneshot`, `loop`, `pad`, ...); `ableton:` the Ableton tags in the file; `sound:` the
  words of Fourier's family name (`clicky`, `long-tail`, `dark`). With `--genres FILE`,
  `genre:` tags too: the file (start from
  [`examples/genres.toml`](../../examples/genres.toml)) gives each genre keywords to find at
  the start of a word in pack names (`amen` finds "Amen Breaks", not "Flamenco"), and a
  `[packs]` list for packs whose name doesn't say; a `[packs]` name that's no pack in the
  manifest gets a warning. Sub-genres are just more genres. Tags are rebuilt on every run of
  a master, except that a run without `--genres` keeps the genre tags already there (the
  app's Index button runs without it). Tags match the master's `CATEGORY/...` layout; the
  "N tagged" count shows if a master's files didn't match.
- `--dry-run` prints how many files it would add, update and remove, how many are rated
  and tagged, and how much it would read to hash them, and writes nothing.
- `library ls` prints every indexed sample, one per line, sorted by path: path, category,
  duration, channels, rating, size and tags. It only reads the index (`--db`, same default).
  `--tag T` keeps only samples with that tag, whole (`genre:UKG`) or by value (`ukg`), in
  any case; repeat it to need all of several.
  With `--json`, each sample is a `row` event with every column but the modification
  time; the app's library browser loads its table from these. The `result` summary has
  `samples` (the count) and `root`, the indexed folder each `path` is relative to.

## device

All read-only except `rmdir-empty`.

- `device ls`: connected devices and their numbers. Put the number in `[device] id`.
- `device info`: the device's filesystems, and each storage's size, used and free space
  when the device reports them (Elektroid rounds these to 4 significant digits). Without a
  `sample` filesystem, sample sync isn't supported (see
  [supported devices](../../README.md#supported-devices)).
- `device listing --out CSV`: every file in the sample storage with its size and content
  hash. `plan` reads it. `--root` lists one folder only. With `--json`, each file is a `row`
  event (kind `listing`); see [JSON output](#json-output).
- `device rmdir-empty FOLDER... --yes`: removes each named folder, and the folders under it,
  when none of them holds a file. `sync` deletes files only, so a folder it emptied stays on
  the device until this removes it.
  - A folder with a file anywhere under it is kept, and the run says how many files it holds.
    Each folder is listed again right before it goes, deepest first, because Elektroid
    deletes a folder with everything in it.
  - A listing line it can't read stops the run, since that line could be a file. Only a
    "No such file" answer counts as a folder that isn't there.
  - It refuses `/`, `.` and `..` in a path, and any folder that is, holds or sits in a
    `[sync] protected` folder.
  - Don't sample to the +Drive or run the Elektroid app while it runs: a file added between
    its check and its delete would go with the folder.
  - `--dry-run` lists what it would remove. Without `--dry-run` it needs `--yes`.

## projects

- `projects ls`: the project slots on the device.
- `projects backup`: downloads every project into `<out>/<slot>/`, with
  `backup-index.csv` (SHA-256 of each file) and the device's full slot list. Each project
  downloads into a `.part` folder and is renamed when complete, so a stopped backup never
  leaves a half-written project. Run it again to finish: it skips slots already backed up.
  `--slots` backs up only some slots, and doesn't write the slot list. Copy the backup off
  your computer, and **never test a backup by restoring it**: a restore overwrites the
  project on the device.
- `projects used --backups DIR --out CSV`: reads the backups (not the device) and lists
  every sample the projects use, by path and content hash. It **refuses a backup that
  can't be shown to hold every slot**, because samples only a missing project uses would
  look deletable. `--allow-partial` overrides that; use it only if you're sure. It also
  stops on a project whose package has no sample list but does hold sample files, rather
  than treating it as "uses nothing". A package with neither (the Digitakt II's way of
  saving a project that uses no samples) counts as using none.

## recordings

Copies what you record on the device to the computer, then sorts it into category folders on
the device. The steps, the config and copying when you plug in are in the
[recordings guide](recordings.md).

- `recordings copy`: downloads each recording in `[recordings] device_dir` that isn't in
  `<local_dir>/recordings.csv` yet. It only reads the device. `--if-connected` exits quietly
  when the device isn't connected or is busy, for running on a timer.
- `recordings sort --master M`: moves each copied recording still in `device_dir` to
  `[recordings] sorted_dir/<CATEGORY>/...`, by the category master `M` gave its copy. It only
  makes folders and moves files, never deletes. `--dry-run` reads the device and lists the
  moves; without it, it needs `--yes` and `--backups DIR`, a complete `projects backup` from
  the last day.

## plan

Reads a listing, an export and the project usage, and writes a plan CSV. It doesn't touch
the device.

### How `plan` decides

- **Upload** each export file whose device path (folder plus name, no extension) isn't on the
  device. Paths compare as the device stores them, letter case aside. Elektroid sends a path
  in CP1252, so `Señor` and `Kidd_à` stay as they are; a path with a character CP1252 lacks
  (such as macOS's decomposed accents) is spelled in ASCII instead (`Fjellstrom`). Two
  export files the device would store under one path stop the plan. `--folders` limits it to some top-level folders, and `--dest` puts them under a device
  folder.
- **Rename or move** a device file instead of uploading it again, when a rebuild gave the
  same sample a new name (`BD_03` became `BD_03_F#`), a new folder, or both. This needs
  `--masters OLD NEW`: the master the device's files came from and the one the export came
  from (each a folder or its `manifest.json`). A file is renamed or moved only when:
  - both manifests name the same sample under the old and new file name, and no other sample
    shares either name in its master;
  - the old name is on the device once, under the synced folders;
  - both files are about the same size (within 2%).

  Names and sizes alone aren't enough: same-length loops have the same size, and a folder's
  numbers can shift. Without `--masters`, a new path is an upload.
  Renames also need `--used`: a file a project uses stays where it is, since the project
  would lose it. Its new path becomes an `excluded-upload` row instead, so there's no
  duplicate. The plan's `reason` says `renamed` or `moved`. A new name that's in the export
  twice (say, a folder from another build) is an upload, since neither copy can be told
  apart.
- **A path that now holds another sample.** Fourier gives a file name to a new sample once
  its owner moved to another folder or was dropped, so a device path the export still has
  can hold the old sample's audio. With `--masters`, the plan sees this: the old file is
  renamed aside first (`<name>_old`, reason `makes way for another sample`), then moved on
  to its sample's new path, or deleted after the uploads with `--prune` (without it, it
  stays as `<name>_old`). The path's new sample is then moved in or uploaded. Every such
  file goes aside before any other rename runs, so swaps and shifted numbers work in any
  order. If a project uses the old file, it stays, and the new sample's upload there is
  `excluded-upload`. A device file with no content hash in the listing is left alone, since
  `sync` can't recheck it. A later plan reads a leftover `<name>_old` under its old name, so
  it's moved on rather than its sample uploaded again.
- **Delete candidates** come only from what you ask for: `--prune` (device files inside the
  synced folders that the export doesn't have), and `--replace CSV` (a list of device paths,
  for example from your own matching). Without either, the plan only uploads.
- A candidate is **kept** if a project uses it (same path, ignoring case, or the same content
  hash), or if it's under a protected path (`[sync] protected`, `/factory` by default).
  `--prune` and `--replace` need `--used`: without it, or with an empty one, `plan` stops
  with an error.
- Every row is in the CSV with its reason (and, for delete candidates, the device's content
  hash): `upload`, `delete`, `rename` (with the new path in `to`), `skip-exists`, `keep-used`, `keep-protected`, `skip-missing`.
  You can delete rows before syncing. A delete row you add by hand needs its `hash` from the
  listing, or `sync` refuses it.

With `--prune`, the folders you name with `--folders` are the delete scope. Name category
folders under their section (`DRUMS/01_KICKS`), not a whole section: `--folders DRUMS` would
make all of `/DRUMS` on the device fair game. If you keep your own folders called `DRUMS`,
`FX`, `LOOPS`, `TONAL` or `VOX` (ignoring case), always pass `--folders` with `--prune`.

`plan` prints a summary with a time estimate from `[transfer]`.

## plan-edit

Turns plan rows off or back on by id, and rewrites the plan CSV in place. A row's id is its
number in the CSV, counting from 1 after the header (`--json` row events carry it as `id`).

```
sample-shepherd plan-edit plan.csv --exclude 4 7 --include 2
```

- `--exclude` turns an `upload`, `delete` or `rename` row into `excluded-upload`,
  `excluded-delete` or `excluded-rename`.
  `sync` skips excluded rows.
- `--include` turns an excluded row back on.
- Any other row is an error, so editing can only drop work the plan chose, never add it. A
  bad id changes nothing. Excluding a row that's already excluded is fine.
- Rows keep their order, so ids stay the same after an edit.

## sync

Carries out a plan on the device.

- **Renames first, then uploads, deletes last.** Deletes run only after every upload in the plan has
  succeeded.
- **Uploads never overwrite.** A file whose name is already in its device folder is skipped.
- **Deletes need `--yes` and `--used`.** Without `--yes`, `sync` lists the deletes and
  stops. Each delete is checked again the way `plan` checks it (protected paths, paths and
  content hashes projects use), and a delete row without the content hash from the listing
  is refused, so a stale or hand-edited plan can't slip one through. Refused deletes are
  logged and skipped, and don't change the exit code. `--no-delete` runs only the uploads.
- **Renames need `--used`** and are checked again like deletes. A rename never replaces a
  file already at the new path, and is skipped if the old file is gone. A missing target
  folder is created. The first rename within a folder and the first move to another folder
  are each checked on the device (at the new path, gone from the old); if that check or that
  rename fails, `sync` stops. A file that can't be set aside (failed or refused) stops `sync`
  too, before anything that needs its path runs; rerun with the same log.
- **Resumable.** Each step is logged to `<plan>-log.csv` (or `--log`). Stop it any time
  (Ctrl-C, a dropped cable) and run the same command again: it skips what the log lists as
  done. After 20 failed steps it stops; fix the cause and rerun.

`sync --dry-run` prints the summary and time estimate and sends nothing.

## volca

For the Korg Volca Sample 2 over USB, through `elektroid-cli`. The Volca has no folders: 200
numbered slots, one mono sample each, sharing a fixed memory. Elektroid converts
each sample to the Volca's format (16-bit mono at 31250 Hz) as it uploads. The original
Volca Sample, which loads over an audio cable, isn't supported.

- **Finds the Volca itself.** It's the device `elektroid-cli ld` names "volca sample";
  `--device N` picks another.
- **What to upload:** WAV files, folders of them (searched recursively, in sorted order), or
  CSVs with a `path` column, in the order given. They fill the empty slots, lowest first.
- **Never replaces a filled slot.** A sample whose name (cut to the Volca's 24 characters) is
  already in a slot with the same size is skipped. One with the same name and another size
  is left alone and reported: clear that slot on the Volca, or rename the file.
- **Checks it all fits first.** Too few empty slots, too little free memory, or two files
  with the same name on the Volca stop it before anything is sent.
- **Resumable.** Stop it any time and run the same command again: what's on the Volca is
  skipped.

`volca upload --dry-run` reads the Volca's slots and prints which file goes in which slot,
the size and a time estimate, and sends nothing. The estimate uses `[transfer]`, measured on
the Digitakt II; the Volca's own speed isn't measured yet.

## eval

Measures how well samples land in the right category. Reads label CSVs, Fourier manifests
and ratings only; never audio, the library or a device. Details and how to read the numbers:
[evaluation.md](../evaluation.md).

- `eval categories` runs the baselines (`majority`, `name`, `folder`, `rules`) and any
  `--predictions` (a Fourier master folder or a `path,category` CSV) on a label set, the
  bundled seed set by default. `--provenance listened rated-keep rated-misfiled` limits it to
  human labels, the only ones that measure real accuracy. `--fail-under rules=0.9` exits 1
  below a floor.
- `eval import-ratings` turns Keep and Misfiled ratings into labels (a Misfiled's label is
  where it belongs). A human label replaces a rule-made one for the same path.
- `eval sample` draws random placed samples from each category of a master into a sheet with
  the category left blank, so you aren't anchored by Fourier's pick. Fill it in by ear, then
  pass it as `--labels`.

## tools

Shows where `elektroid-cli` and `fourier` are, Fourier's version, and which commands need
each. It finds `elektroid-cli` but never runs it, so it can't disturb a connected device.

## JSON output

With `--json`, every command writes one JSON object per line to stdout and nothing else.
This is how the desktop app runs the CLI. The shapes are in
[`src/sample_shepherd/events.schema.json`](../../src/sample_shepherd/events.schema.json):

```json
{"v": 1, "type": "start", "cmd": "tools", "dry_run": false}
{"v": 1, "type": "row", "kind": "tool", "name": "fourier", "found": true, "path": "/usr/local/bin/fourier", "version": "fourier 0.1.2", "enables": ["organize", "export render"]}
{"v": 1, "type": "result", "ok": true, "exit": 0, "summary": {"missing": []}}
```

- `v` is the schema version. It changes when an event changes in a way that breaks a reader.
- Every run starts with `start` and ends with either `result` or `error` (`code` is one of
  `user_error`, `device_busy`, `device_error`, `stopped`, or `internal` for a bug, whose
  traceback goes to stderr). Exit codes are the same as without `--json`.
- The one exception: bad arguments are rejected before any event is written, so stdout is
  empty and the exit code is 2. The usage message is on stderr.
- If the reader closes its end of the pipe, the CLI stops writing events and finishes
  quietly.
- `row` events carry a command's data. These commands send them:
  - `tools`: one `"kind": "tool"` row per tool (above).
  - `plan`: one `"kind": "plan"` row per plan row, with the plan CSV's columns and in its
    order. The `result` summary has counts per action, `upload_bytes`, `delete_bytes`,
    `folders`, `est_seconds`, `excluded`, and `out` (the plan CSV, or `null` on a dry run).
    Each row has an `id` for `plan-edit`.
  - `plan-edit`: the same rows and summary, after the edit.
  - `device listing`: one `"kind": "listing"` row per file, with the CSV's columns, in path
    order, after a `progress` event per folder it reads
    ([below](#progress-and-stopping-a-sync)). The `result` summary has `files`, `bytes` and
    `out` (the CSV).
  - `device info`: one `"kind": "storage"` row per storage (`+Drive`, `RAM`) with `name`,
    and `size`, `used` and `free` in bytes. None if the device doesn't report them.
  - `export check` and `library ls`: see their sections above.
  - `organize diff`: one `"kind": "change"` row per sample that changed, in `src` order,
    with `change` (`moved`, `added` or `removed`), `src` (its path under the source root)
    and `before` and `after` (`CATEGORY/path` in each master, `null` where it's absent).
    The `result` summary has `moved`, `added`, `removed`, `unchanged`, and `categories`:
    each category's `[before, after]` count.

  `library index` sends no rows, but a `progress` event after each file it reads
  ([below](#progress-and-stopping-a-sync)); its `result` summary has `added`, `updated`,
  `unchanged`, `removed`, `skipped` (unreadable files) and `db` (the index file).

  The other commands send `start` and `result` or `error`, and their human text on stderr.
- Anything else that writes to stdout (a stray print, Fourier, any child process) is sent to
  stderr instead, so the stream always parses.

### Progress and stopping a sync

- `library index` sends a `progress` event after each file it reads: `done` and `total`
  (files to read this run: new or changed), `bytes` read, and `eta_s` (seconds left, `null`
  until something is read). Unchanged files aren't read, so they don't count.
- `device listing` sends a `progress` event after each folder it reads: `done` (folders
  read), `total` (folders found so far, so it grows as the walk finds subfolders), `bytes`
  (of the files listed so far) and `eta_s`, always `null`.
- `sync` sends a `progress` event after each upload: `done` and `total` (uploads this run,
  not counting ones the log already has as done), `bytes` sent, and `eta_s` (seconds left,
  `null` until something is sent). Its `result` summary has the counts from the human
  `done:` line and `log`, the log CSV.
- To stop a sync, write `{"type": "stop"}` and a newline to its stdin. It finishes the file
  in flight (never cutting `elektroid-cli` off mid-transfer), then ends with an `error`
  event with `code` `stopped` and exit code 130, as Ctrl-C does. Rerun to resume.
- `device listing` takes the same stop line. It stops after the folder in flight and writes
  no CSV, so a rerun starts over.
- `library index` takes it too. It stops after the file in flight, keeps the files it read
  in the index and drops files that are gone from the library, so a rerun goes on from
  there. Ctrl-C does the same.

## Dry runs and the device

`--dry-run` never changes anything. For `device ls`, `device info` and `projects ls` it
doesn't contact the device either; it prints the `elektroid-cli` command it would run.
`device listing --dry-run`, `device rmdir-empty --dry-run`, `recordings copy --dry-run`,
`recordings sort --dry-run` and `projects backup --dry-run` do read the device (one folder
listing, the project list) to give you counts and a time estimate, so don't run them while
another program is transferring.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done. |
| 1 | Finished, but found problems: `export check` issues, failed `sync` steps, Fourier not found. |
| 2 | Stopped with an error: a usage error, a missing file, deletes without `--yes` or `--used`, the device lock held, or `sync` stopping after 20 failures. The message says what to fix. |
| 3 | The device returned an error. |
| 130 | Interrupted. Logged work is kept; rerun to resume. |
