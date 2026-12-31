# Configuration

sample-shepherd works without a config file: every setting has a default. You'll want one
to say where `elektroid-cli` and Fourier are, and where your backups and plans should go.

```bash
sample-shepherd config init             # writes ~/.config/sample-shepherd/config.toml
sample-shepherd config init --dry-run   # just says where it would write
sample-shepherd config show             # the file in effect and every resolved setting
```

`config init` copies [examples/sample-shepherd.toml](../../examples/sample-shepherd.toml),
which has a comment on every setting, and never overwrites an existing file. Run
`config show` after any edit to check the result.

## Where the file is looked up

The first of these that exists wins; the others are ignored, not merged.

1. `--config PATH`
2. `$SAMPLE_SHEPHERD_CONFIG`
3. `sample-shepherd.toml` in the current folder (handy for one config per library)
4. `$XDG_CONFIG_HOME/sample-shepherd/config.toml` (`~/.config/...` by default)

`--config` and `$SAMPLE_SHEPHERD_CONFIG` must point at a file that exists, so a typo fails
loudly instead of silently falling back. Unknown settings are errors too: an unknown
section, or an unknown key at the top level or inside a section (say `protect` instead of
`protected` under `[sync]`). Only `[fourier] env` is free-form.

## Settings

Paths can use `~` and `$VARS`. Relative paths are read from the config file's folder, not
the folder you run the command in.

| Setting | Default | What it's for |
|---|---|---|
| `work_dir` | the current folder | Where backups go when a command isn't given a path (`projects backup` writes `<work_dir>/backups/<date>`). |
| `[device] backend` | `"elektron"` | The device family. Elektron (through `elektroid-cli`) is the only one so far. |
| `[device] id` | `1` | The device number from `sample-shepherd device ls`. `0` is the computer itself. |
| `[elektroid] cli` | `"elektroid-cli"` | A name on `PATH`, or the path to the one you built. |
| `[fourier] command` | `"fourier"` | A name on `PATH`, or the patched build from `organize install-fourier` (`<dir>/.venv/bin/fourier`). |
| `[fourier] env` | none | Environment for every Fourier run, usually `FOURIER_HOME` (its database and state) and `FOURIER_CONFIG` (your Fourier config). |
| `[export] profile_dirs` | none | Extra folders of device profiles, searched before the bundled ones. See [adding a profile](../adding-a-profile.md). |
| `[sync] protected` | `["/factory"]` | Device paths `plan` never deletes from. Add your own recordings and anything that lives only on the device. |
| `[transfer] bytes_per_second` | `77000` | Transfer speed, for time estimates only. |
| `[transfer] seconds_per_call` | `1.6` | Fixed cost per `elektroid-cli` call, for estimates only. `sync` prints your measured speed; put it here. |
| `[ingest] inbox` | none | Folder of purchased tracks for [`ingest`](ingest.md). Only read. |
| `[ingest] stems_dir` | none | Where `ingest` writes genre and track folders. The library for `organize build --stems`. |
| `[ingest] master` | `<work_dir>/stems-master` | Fourier's curated output for ingested loops (`organize build --stems`). |
| `[ingest] fourier_home` | `<work_dir>/fourier-home-stems` | `FOURIER_HOME` for the stems build, kept apart from the main build's. |
| `[ingest] model` | `"htdemucs_ft"` | Demucs model: `htdemucs_ft` (4 stems) or `htdemucs_6s` (adds guitar and piano). |
| `[ingest] runner` | `"local"` | Where Demucs runs: `local` (this computer: its GPU when PyTorch can use one, an Apple M-series or NVIDIA, else the CPU) or `modal` (a GPU on Modal). |
| `[ingest] drop_below_db` | `-50` | A stem or loop whose peak is under this (dBFS) counts as silent and is dropped. |
| `[ingest] min_confidence` | `0.8` | An AcoustID match scoring under this is flagged, not used. |
| `[ingest] fpcalc` | `"fpcalc"` | Chromaprint's fingerprint tool: a name on `PATH`, or a path. |
| `[recordings] device_dir` | none | Device folder the device saves new recordings to, for [`recordings`](recordings.md). Not `/`, and not inside `sorted_dir`. |
| `[recordings] local_dir` | none | Where `recordings copy` puts the copies. Give it to Fourier as a library folder. |
| `[recordings] sorted_dir` | `"/RECORDINGS"` | Device folder `recordings sort` moves recordings into, by category. |

## Flags override the file

`--work-dir`, `--device` and `--elektroid-cli` override their settings for one run. They go
before the command:

```bash
sample-shepherd --device 2 device info
```

## Environment variables

| Variable | Effect |
|---|---|
| `SAMPLE_SHEPHERD_CONFIG` | The config file (step 2 above). |
| `ACOUSTID_API_KEY` | `ingest`: an AcoustID application key (free, from acoustid.org). Without it, fingerprint lookups are skipped and flagged. |
| `DISCOGS_TOKEN` | `ingest`: a personal access token from your Discogs settings. Without it, release, label and genre lookups are skipped and flagged. |
| `SAMPLE_SHEPHERD_LOCK_DIR` | Where the per-device lock file goes. Default `$XDG_RUNTIME_DIR`, else the system temp folder. Every sample-shepherd process that shares a device must use the same folder. |

A fuller real-world example: [examples/original-build.toml](../../examples/original-build.toml),
the config the first Digitakt II library build used.
