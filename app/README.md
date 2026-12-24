# Desktop app

The sample-shepherd desktop app: a SvelteKit single-page app that will run inside a Tauri
shell. The plan, stack and design direction are in
[docs/desktop-app-plan.md](../docs/desktop-app-plan.md).

What exists:

- The frontend scaffold: SvelteKit in SPA mode (`adapter-static`, `ssr = false`) and
  Tailwind v4.
- `/dev/style`, the style sheet: tokens, type, the category palette, buttons, inputs, a
  table and a waveform, in both themes (Console, the dark default, and Paper). Every
  later screen reuses these pieces.
- `/setup`, the Setup screen: each helper tool `tools --json` looked for (elektroid-cli,
  Fourier), where it is, and the commands it's needed for. A missing one points to the
  README's install steps. In the desktop window it runs `tools --json`; in a browser it
  reads a recorded run. The CLI's error shows under the header.
- `/library`, the Library screen: folder tree, the terrain (folders as nested bands, each
  as wide as its share of the samples, colored by category), sample table, and filters by
  text, category, channels and rating. In the desktop window it runs `library ls --json`;
  in a browser (`pnpm dev`, `pnpm test`) it reads a recorded run. The CLI's error shows
  above the table. Picking a sample shows it in the inspector on the right: its metadata
  and, in the desktop window, its waveform (WAVs only, read by the shell's `peaks`) and a
  Play button. Space plays or stops the picked sample; Up and Down pick the row above or
  below and play it. The shell's `audio` reads the file (WAV, AIFF or FLAC) and the
  webview decodes and plays it. In the desktop window, Index runs `library index` on the
  folder typed or chosen above the table (kept for next time), shows files read so far with a Stop
  button, then lists the library again. A stopped index keeps the files it read; the next
  Index goes on from there.
- `/organize`, the Organize screen: what a build changed, from `organize diff --json`. You
  type or choose an old master (a copy kept from before the build) and the new one; the screen keeps
  both for next time. It shows the summary, each category's count before and after, and
  each sample that moved, was added or was removed. The CLI's warning when the two masters
  read different source folders shows above them. In the desktop window Compare runs
  `organize diff --json`; in a browser it shows a recorded run.
- `/export`, the Export check: every issue `export check --json` found in a render, sorted
  by path, with the file and folder counts. You type or choose the render folder and type the profile it
  was rendered with (a name from `config/devices/`); the screen keeps them for next time.
  In the desktop window Check runs `export check --json`; in a browser it shows a recorded
  run. The CLI's error, such as an unknown profile or a folder that isn't there, shows
  under the form.
- `/plan`, the Sync plan: the plan's totals, two flows (the export into the device, and
  what's on the device to its fate) with each action as wide as its bytes, and every row
  and its reason. Clicking a band filters the rows. You type or choose the export folder and,
  optionally, the `projects used` CSV (without it nothing is deleted); the screen keeps
  them for next time. In the desktop window Make plan runs `plan --json` against the
  Device screen's last listing; in a browser it shows a recorded run. Each upload and
  delete has a Sync box: unticking it turns the row off in the plan CSV (`plan-edit
  --exclude`), ticking it turns it back on, and the totals follow.
- `/device`, the Device screen: the +Drive's space strip and map, one cell per sample. In
  the desktop window it runs `device listing --json`, then `device info --json` (one at a
  time, since the CLI locks the device); in a browser it reads recorded runs. While the
  listing runs, the screen shows its folders read and bytes listed so far. Either
  command's error shows under the header. The marks for used and deleted samples come from
  the last plan the Plan screen made in this session; with none, nothing is marked.
- `/sync`, the Sync screen: how far a `sync --json` run got (files, bytes sent, time left
  while it runs) and how it ended: the counts and log path when done, the resume note when
  stopped, or the CLI's error. In the desktop window it runs the Plan screen's last plan
  through the shell (`sync`), with Stop. A plan with deletes asks for their number typed
  back before it passes `--yes` and the used CSV; with nothing typed it only uploads. In a
  browser it shows a recorded run, stopped partway.
- `/settings`, the Settings screen: the theme (Console or Paper, kept for next time and
  applied on every screen), the paths from `config show --json` (read-only: it names the
  config file to edit), and the keyboard shortcuts. In a browser it shows a recorded run.

- `src-tauri/`, the Tauri 2 shell: a native window that loads the built frontend. Each
  of its commands runs one `sample-shepherd --json` command and hands the events to the
  page (`src/lib/sidecar.ts`). `library_index`, `device_listing` and `sync` also stream each event to the page as
  it arrives, through a Tauri channel, and `cancel` stops them. Commands are named one by one,
  so the webview can't run arbitrary ones: `library_ls`, `library_index` (which only reads the library and writes
  the index in the CLI's work folder), `device_listing` (which writes its CSV to the app's
  data folder, as `device listing --out` requires), `plan` (which reads that CSV and
  writes the plan CSV next to it, starting a new sync log), `plan_edit` (which rewrites only that plan CSV, one row at a time, and keeps the sync log), `device_info`, `export_check` (which only reads the
  render), `organize_diff` (which only reads the two manifests), `config_show` and `tools` only read. `sync` is the one that writes to the device: it runs that plan CSV, and passes
  `--yes` only when the typed delete count matches the plan (`sync_deletes` gives the count). `peaks`
  runs no CLI: it reads one WAV and returns its waveform (`src-tauri/src/peaks.rs`). The other screens
  still read recorded runs.

- `sidecar/build.py`: builds the CLI with PyInstaller as a folder (`onedir`) in
  `src-tauri/sidecar/sample-shepherd/`. A build made with `tauri.sidecar.conf.json`
  bundles that folder and runs it. Otherwise the window runs `sample-shepherd` from
  `PATH`, so install the CLI first (`uv pip install -e .` in the repo root, or `pipx`).
  `PATH` only works when the app starts from a shell (`pnpm tauri dev`, or the binary
  from a terminal): a macOS app opened from Finder gets the system `PATH`.

## Run it

```bash
cd app
pnpm install
pnpm exec playwright install chromium   # first time only, for pnpm test
pnpm dev        # http://localhost:5173/dev/style, reloads as you edit
pnpm check      # Svelte and TypeScript checks; fails on any type error
pnpm test       # Playwright: builds, serves on port 4173, runs tests/
```

### The desktop window (Tauri)

Needs Rust (`rustup`) and, on Linux, WebKitGTK and the other packages in
[Tauri's prerequisites](https://v2.tauri.app/start/prerequisites/). macOS needs only the
Xcode command line tools. The `sample-shepherd` cloud environment installs the Linux
packages in its setup script.

```bash
pnpm tauri dev                  # window on the dev server, reloads as you edit
pnpm tauri build --no-bundle    # release binary in src-tauri/target/release/
pnpm tauri build                # installers (.dmg, .deb, ...) in src-tauri/target/release/bundle/
(cd src-tauri && cargo test)    # Rust tests: how a failed or missing CLI comes back, which CLI runs
```

To ship the CLI inside the app, build the sidecar first, on the OS you're building for
(PyInstaller can't cross-compile), then pass the sidecar config:

```bash
uv pip install -e '.[build]'                                     # in the repo root
.venv/bin/python app/sidecar/build.py                            # about 40 MB folder
pnpm tauri build --config src-tauri/tauri.sidecar.conf.json      # in app/
```

A sidecar in `src-tauri/sidecar/`, or one an earlier build copied into
`src-tauri/target/release/`, runs in place of the CLI on `PATH`. After changing the CLI,
rebuild the sidecar or delete both folders, or the window keeps running the old code.

On a Linux machine with no display, run the binary under Xvfb (`xvfb-run`).

## Where things are

- `src/app.css`: the design tokens (`@theme`), dark ("console", the default) and light
  ("paper") values, and the button and field styles.
- `src/lib/categories.ts`: the sample categories, in display order. Each has a
  `--color-cat-*` token.
- `src/lib/Waveform.svelte`: draws peaks on a canvas, one lane per channel.
- `src/lib/PathPicker.svelte`: the Choose button beside each path field. In the desktop
  window it opens the native folder or file picker (Tauri's dialog plugin) and fills the
  field; typing still works. A browser shows no button.
- `src/routes/dev/style/+page.svelte`: the style sheet.
- `src/lib/events.ts`: types for the CLI's `--json` events, copied from
  `src/sample_shepherd/events.schema.json`. Change both together; a pytest
  (`tests/test_app_event_types.py`) fails when they differ.
- `src/lib/library.ts`: parses `library ls --json` rows, builds the folder tree, filters
  samples, lays out the terrain (`icicle`), and maps Fourier's categories (KICKS, PADS, ...) onto the palette.
- `src/lib/fixtures/library-ls.jsonl`: the recorded run, made by indexing a throwaway
  library of generated WAVs. Re-record it if the `sample` row changes.
- `src/routes/library/+page.svelte`: the Library screen.
- `src/lib/export.ts`: parses `export check --json` issues and the run's counts.
- `src/lib/fixtures/export-check.jsonl`: a recorded `export check --profile digitakt_2_50_3`
  run on a render of generated WAVs with one of each kind of issue. Re-record it if the
  `issue` row changes.
- `src/routes/export/+page.svelte`: the Export check screen.
- `src/lib/organize.ts`: parses `organize diff --json` changes, warnings and counts.
- `src/lib/fixtures/organize-diff.jsonl`: a recorded `organize diff` run on two
  hand-written manifests with moves within and across categories, adds and a removal.
  Re-record it if the `change` row changes.
- `src/routes/organize/+page.svelte`: the Organize screen.
- `src/lib/fixtures/tools.jsonl`: a recorded `tools` run with elektroid-cli found and
  Fourier missing (paths edited to a neutral home folder). Re-record it if the `tool` row
  changes.
- `src/routes/setup/+page.svelte`: the Setup screen.
- `src/lib/plan.ts`: parses `plan --json` rows and totals, and lays out the flows.
- `src/lib/fixtures/plan.jsonl`: a recorded `plan-edit --exclude 8` run on a plan made with
  `--prune` and `--replace` from a hand-written listing and usage list and a render of
  empty files, so every action but `excluded-upload` shows up. Re-record it if the `plan`
  row changes.
- `src/routes/plan/+page.svelte`: the Sync plan screen.
- `src/lib/device.ts`: parses `device listing --json` rows, takes each sample's mark (used
  by a project, or deleted) from the plan's rows, and lays out the +Drive map. Reads the
  +Drive's size and free space from `device info --json`.
- `src/lib/fixtures/device-listing.jsonl`: a recorded `device listing` run on the fake
  device (`tests/fake/elektroid-cli`) holding the plan fixture's device files plus three
  outside any synced folder. Sizes are rounded as Elektroid prints them. Re-record it if the
  `listing` row changes.
- `src/lib/fixtures/device-info.jsonl`: a recorded `device info` run on that same fake
  device, with `FAKE_ELEKTROID_DRIVE_BYTES=4194304` (a 4 MiB +Drive) so free space shows.
- `src/routes/device/+page.svelte`: the Device screen's space strip (each folder's share of
  the drive, then free space) and +Drive map. Positioned elements for
  now; the plan's canvas comes when a full drive is too slow.
- `tests/library.spec.ts`: the Library screen lists the fixture, its filters work, and
  the terrain sizes folders by sample count, and a picked sample shows in the inspector. In
  a stand-in desktop window it shows what the CLI sent, or its error, and the picked
  sample's waveform or why it can't be drawn, plays samples from the keyboard, and
  indexes a folder with progress and Stop.
- `tests/export.spec.ts`: Check waits for a folder and profile, then lists every issue in
  the fixture, sorted, and the screen keeps both for next time.
- `tests/organize.spec.ts`: Compare waits for both masters, then lists every change and
  each category's counts, and the screen keeps both paths for next time.
- `tests/setup.spec.ts`: the Setup screen shows each tool's path and uses, and marks the
  missing one. In a stand-in desktop window it shows what the CLI sent, or its error.
- `tests/plan.spec.ts`: the Sync plan lists every row with its totals, and the flow sizes
  actions by bytes and filters on click. With a stand-in for the dialog plugin, Choose fills
  a folder field and a CSV field, and a cancelled picker leaves the typed path.
- `tests/device.spec.ts`: the +Drive map draws every sample sized by bytes and marks used
  and deleted ones; the space strip sizes folders against the drive's capacity. In a
  stand-in desktop window it shows what the CLI sent, or either command's error, and never
  runs two device commands at once.
- `tests/style.spec.ts`: the style sheet renders, and every category color keeps 3:1
  contrast on both backgrounds (the WCAG minimum for graphics).
- `src-tauri/tauri.conf.json`: the window, the content security policy (only the app's
  own files; inline styles allowed because Svelte sets them) and the bundle icons.
- `src-tauri/src/main.rs`: the Rust commands the webview may call (`library_ls`, `library_index` and the rest), and
  which CLI they run (the bundled sidecar, else `PATH`).
- `src-tauri/src/peaks.rs`: waveform peaks from a WAV (8 to 32-bit PCM, 32-bit float),
  for the inspector.
- `src-tauri/tauri.sidecar.conf.json`: adds the sidecar folder to the bundle's resources.
  Kept out of `tauri.conf.json` because Tauri fails the build when a resource is
  missing, and dev builds have no sidecar.
- `src-tauri/capabilities/default.json`: which of Tauri's own plugins the webview may
  call. The core defaults, plus the dialog plugin's open dialog (no save or message dialogs).
- `src-tauri/icons/`: made from `static/favicon.svg` with `pnpm tauri icon static/favicon.svg`.
