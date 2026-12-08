---
name: sample-shepherd
description: Use the sample-shepherd CLI safely to organize a sample library, export it per device, and sync it to an Elektron sampler (Digitakt, Rytm, Model:Samples) or a Korg Volca Sample 2 without losing project samples.
---

# sample-shepherd

`sample-shepherd` curates a sample library, renders it for each instrument, and syncs it to
hardware samplers. A sync can delete samples from a device that the person's projects need,
so this skill is mostly about doing that safely.

Docs: https://github.com/julesyoungberg/sample-shepherd (start at `docs/cli/getting-started.md`).
Every flag: `docs/cli/reference.md`, or `sample-shepherd <command> --help`.

## Rules

Follow these every time, whatever the person's wording.

- **Dry run first.** Every command that writes files or touches a device takes `--dry-run`.
  Run it, show the person what it says (including the time and size estimate), and only then
  run it for real.
- **`--yes` needs the person's go-ahead.** It's the only way anything gets deleted. Show them
  the plan's delete rows and the dry run's summary, and ask in so many words before you add it.
  Approval for one plan doesn't carry over to another.
- **Back up projects before any sync,** and never "test" a backup by restoring it: a restore
  overwrites the project on the device.
- **Never change project files on the device** by hand or with `elektroid-cli`. Projects find
  their samples by hash and size, so moving, renaming or deleting a sample a project uses
  breaks the project.
- **Source libraries are read-only.** Never write, move or rename anything in the person's
  sample packs. Outputs go to the folders their config names.
- **One program talks to the device at a time.** Ask the person to close Elektron Transfer.
  Don't run `elektroid-cli` yourself while sample-shepherd runs.
- **Don't edit `plan.csv` to sneak a row through.** `sync` checks every delete again against
  `--used`. To skip rows, use `plan-edit --exclude`.

## Setup

```bash
uv tool install git+https://github.com/julesyoungberg/sample-shepherd
sample-shepherd config init --dry-run
sample-shepherd config init          # then edit ~/.config/sample-shepherd/config.toml
sample-shepherd config show
sample-shepherd tools                # are elektroid-cli and fourier installed?
```

- Sync needs `elektroid-cli` (Elektroid, GPLv3, a separate program). On macOS it's built
  from source; the README has the steps.
- Organize and export render need Fourier Samples, the patched build:
  `sample-shepherd organize install-fourier --dir ~/opt/fourier-samples` (dry run first).
- Ask the person before installing any system package.

## The flow

Each step's output feeds the next. The person can stop after export if they only want a
library for Ableton Live or XO.

1. **Organize** (Fourier curates the packs into a *master*):

   ```bash
   sample-shepherd organize doctor
   sample-shepherd organize build --dry-run
   sample-shepherd organize build
   ```

2. **Export** (render the master for a device profile, then check it):

   ```bash
   sample-shepherd export profiles
   sample-shepherd export render digitakt_2_50_4 --out renders/digitakt --dry-run
   sample-shepherd export render digitakt_2_50_4 --out renders/digitakt
   sample-shepherd export check renders/digitakt --profile digitakt_2_50_4
   ```

3. **Back up** the device's projects and list the samples they use:

   ```bash
   sample-shepherd device info
   sample-shepherd projects backup --out backups/today --dry-run
   sample-shepherd projects backup --out backups/today
   sample-shepherd projects used --backups backups/today --out used.csv
   ```

   Ask the person to copy the backup folder somewhere off the computer too. If
   `projects used` says the backup is incomplete, fix the backup; don't reach for
   `--allow-partial` without asking.

4. **Plan** (reads files only):

   ```bash
   sample-shepherd device listing --out listing.csv
   sample-shepherd plan --listing listing.csv --used used.csv --export renders/digitakt --folders DRUMS/01_KICKS DRUMS/02_SNARES --prune --out plan.csv
   ```

   - Without `--prune` or `--replace`, a plan only uploads. Start there unless the person
     asked to remove old samples.
   - With `--prune`, the folders named in `--folders` are what may be deleted. Name category
     folders (`DRUMS/01_KICKS`), never a whole section like `DRUMS`, which would put every
     device folder of that name in scope.
   - Summarize `plan.csv` for the person: uploads, deletes, kept-because-used, time.

5. **Sync**:

   ```bash
   sample-shepherd sync --plan plan.csv --used used.csv --dry-run
   sample-shepherd sync --plan plan.csv --no-delete
   sample-shepherd sync --plan plan.csv --used used.csv --yes
   ```

   Run the last line only after the person approves the deletes. Sync is resumable: if it
   stops, run the same command again and it carries on from `plan-log.csv`.

## Device notes

- **Elektron +Drive sample sync** works on Digitakt I and II, Analog Rytm I and II and
  Model:Samples. Only the Digitakt II keeps stereo; the others store mono. Syntakt and
  Digitone have no sample folders to sync. `device info` shows what a device supports.
- **Digitakt II limits:** use the `digitakt_2_50*` profiles (at most 50 files a folder);
  `export check` flags names over 32 characters, the wrong rate or bit depth, and folders
  that are too deep. A project can load about 400 MB of samples into RAM.
- **Transfers are slow:** about 75 KiB/s plus 1.6 s per file over USB. Tell the person the
  estimate before a long sync, and don't cancel one halfway without reason.
- **Korg Volca Sample 2** has numbered slots, not folders: `volca ls`, then
  `volca upload --dry-run` with WAV files or folders. It fills empty slots only and never
  replaces a filled one.
- **TE EP-40 riddim** has 999 numbered slots: `export render ep_40_riddim`, then
  `ep upload RENDER --dry-run`. It picks from each category in turn until slots or
  `--max-mb` run out, fills empty slots only, and needs `[ep] command` set.

## For programs

Put `--json` before the command (`sample-shepherd --json plan ...`) to get one JSON event per
line on stdout and the human text on stderr. Each run ends with a `result` event that says
whether it worked.
