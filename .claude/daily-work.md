budget_minutes: 30

# Daily work log

One entry per run of the "Daily Project Work: Sample Shepherd" task (weekday and weekend
triggers share this file). Newest last.

## 2026-11-08 (Sunday, weekend run)

- Minutes used: about 30 of 60. Subagents: 0.
- Shipped: draft PR "Add --json event stream and `tools` command" (desktop app milestone 1,
  first two items): `src/sample_shepherd/events.py`, `events.schema.json`, global `--json`,
  `tools`, docs, tests.
- State found: tests green on main (after `uv pip install -e '.[dev]'`; plain `uv run pytest`
  fails to import the package in a fresh checkout). No open issues. Open PRs #10 and #11 are
  in the agent review loop, left alone.
- Next: `row`/`progress`/`warn` events for the other commands (`plan` rows first, then
  `sync` progress and cooperative stop on stdin), then `library index`. App scaffold and the
  /dev/style page after that.
- Open questions for Jules (from docs/desktop-app-plan.md, still open): design direction
  (field manual vs console), bundling Fourier, Apple Developer ID, Windows in v1, license.
- Budget: first run, no change.

## 2026-11-09 (Monday, weekday run)

- Minutes used: about 25 of 60 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Stream plan rows and totals as --json events" (desktop app plan, CLI piece 4,
  first half): `plan --json` row events, `plan.totals()`, schema, docs, one test.
- State found: tests green on main, no open PRs or issues. PR #12 merged.
- Next: `sync --json` progress events and cooperative stop on stdin (the plan's "Cancel is
  cooperative"), then `plan edit` (needs row ids), then `library index`. App scaffold and
  the /dev/style page after that.
- Open questions for Jules (docs/desktop-app-plan.md, still open): design direction, bundling
  Fourier, Apple Developer ID, Windows in v1, license.
- Budget: only two runs logged, no change.

## 2026-11-10 (Tuesday, weekday run)

- Minutes used: about 30 of 60 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Report sync progress and stop a sync from the app" (desktop app plan, CLI
  piece 1 and "Cancel is cooperative"): `progress` events, a `{"type": "stop"}` line on
  stdin stops `sync` between files, sync `result` summary, docs, two tests.
- State found: tests green on main, no issues. PR #13 (plan rows, the 2026-11-09 run's) was
  approved and left to its author; it merged during this run, and only this log needed a
  hand merge.
- Next: `plan edit` (needs row ids), then `library index`. App scaffold and the /dev/style
  page after that (the scaffold adds Node and Rust tooling, so check with Jules first).
- Open questions for Jules (docs/desktop-app-plan.md, still open): design direction, bundling
  Fourier, Apple Developer ID, Windows in v1, license.
- Budget: 30, 25 and 30 minutes of 60; not all under half, so no change.

## 2026-11-11 (Wednesday, weekday run)

- Minutes used: about 25 of 60 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add plan-edit: turn plan rows off or back on by id" (desktop app plan, CLI
  piece 4, second half): `id` on plan row events, `plan-edit --exclude/--include`,
  `excluded-upload`/`excluded-delete` actions, schema, docs, three tests. Named `plan-edit`
  rather than `plan edit` because `plan` already takes flags and can't also have
  subcommands; the app plan doc says `plan-edit` now.
- State found: tests green on main, no open PRs or issues.
- Next: `library index` (SQLite cache of the master, read-only). Then the app scaffold and
  /dev/style page, which add Node and Rust tooling, so check with Jules first.
- Open questions for Jules (docs/desktop-app-plan.md, still open): design direction, bundling
  Fourier, Apple Developer ID, Windows in v1, license.
- Budget: 30, 25 and 25 minutes of 60; not all under half, so no change.

## 2026-11-12 (Thursday, weekday run)

- Minutes used: about 25 of 60 (active work; review wait not counted). Subagents: 0.
- Shipped: PR #16 "Add library index: a read-only SQLite index of a library"
  (https://github.com/julesyoungberg/sample-shepherd/pull/16; desktop app plan, CLI piece 2):
  `library index LIBRARY --db`, incremental by size and mtime, category from folder names,
  WAV duration/rate/channels, SHA-256, guards against an index inside the library or of
  another library, docs, three tests. Separate refactor commit: `wav_info` in util.py.
- State found: tests green on main, no open PRs or issues.
- Next: fill the index's `rating` column from Fourier's ratings.json (needs the master's
  manifest.json `out` format confirmed against a real master). Then the app scaffold and
  /dev/style page, which add Node and Rust tooling, so check with Jules first.
- Open questions for Jules: OK to add Node and Rust tooling for the app scaffold? Plus the
  ones in docs/desktop-app-plan.md: design direction, bundling Fourier, Apple Developer ID,
  Windows in v1, license.
- Budget: 30, 25 and 25 minutes of 60; 30 isn't under half, so no change.

## 2026-11-13 (Friday, weekday run)

- Minutes used: about 25 of 60 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Fill the library index's rating from Fourier's ratings.json" (desktop app
  plan, CLI piece 2, the rating column): `library index --ratings`, `load_ratings`, docs, one
  new test and the CLI test extended. The open question from the last run (how a source-path
  rating maps to a master file) answered itself: each rating in ratings.json records `out`,
  its path in the master, as config/ratings-snapshot.json shows.
- State found: tests green on main, no open PRs or issues. `graphify` isn't installed in the
  cloud container, so the graph wasn't rebuilt.
- Next: the app scaffold and /dev/style page, which add Node and Rust tooling, so they wait
  for Jules's OK. Nothing CLI-side is left in milestone 1 of docs/desktop-app-plan.md.
- Open questions for Jules: OK to add Node and Rust tooling for the app scaffold? Plus the
  ones in docs/desktop-app-plan.md: design direction, bundling Fourier, Apple Developer ID,
  Windows in v1, license.
- Budget: 25, 25 and 25 minutes of 60; 30 is half, and 25 is under it, so all three ran
  under half: lowered budget_minutes from 60 to 45.

## 2026-11-14 (Saturday, weekend run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR #23 "Report library index progress as --json events"
  (https://github.com/julesyoungberg/sample-shepherd/pull/23; for the app's library screen,
  milestone 2): a `progress` event after each file `library index` reads, same shape as
  `sync`'s; schema descriptions, docs, one test.
- State found: tests green on main, no open PRs or issues. Many old `claude/project-thread-*`
  branches on the remote from merged PRs; left alone (deleting them is Jules's call).
- Next: the app scaffold and /dev/style page, which add Node and Rust tooling, so they wait
  for Jules's OK. Small CLI follow-up if needed: stop a `library index` run from the app.
- Open questions for Jules: OK to add Node and Rust tooling for the app scaffold? Plus the
  ones in docs/desktop-app-plan.md: design direction, bundling Fourier, Apple Developer ID,
  Windows in v1, license.
- Budget: 25, 25 and 20 minutes; 25 isn't under half of 45, so no change.

## 2026-11-15 (Sunday, weekend run)

- Minutes used: about 10 of 45 (active work). Subagents: 0.
- Shipped: nothing new. Tests green on main (112 passed), docs/cli/reference.md current.
- State found: PR #23 (library index progress events, the 2026-11-14 run's) was approved
  but not merged; its thread merged it after a nudge. No open issues.
- Considered and skipped: a cooperative stop for `library index`. It only reads the library
  and writes its own SQLite cache, so the app can simply kill it; `sync` is the only command
  that needs a stop line.
- Next: the app scaffold and /dev/style page, still waiting for Jules's OK on Node and Rust
  tooling (asked again as a decision card). Nothing CLI-side is left in milestone 1.
- Open questions for Jules: the Node and Rust OK, plus those in docs/desktop-app-plan.md:
  design direction, bundling Fourier, Apple Developer ID, Windows in v1, license.
- Budget: 25, 20 and 10 minutes of 45; 25 isn't under half, so no change.

## 2026-11-16 (Monday, weekday run)

- Minutes used: about 30 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add the app frontend scaffold and the /dev/style page" (milestone 1 of
  docs/desktop-app-plan.md): `app/` with SvelteKit SPA and Tailwind v4 tokens, the style
  sheet at `/dev/style` (surfaces, type, category palette, buttons, inputs, table, canvas
  waveform, Paper/Console toggle), Playwright tests, app/README.md, doc updates.
- Found while testing: Tailwind v4 drops theme variables no utility uses, so the category
  colors rendered transparent; fixed with `@theme static`. Two first-pick colors (snare, hat)
  were under 3:1 on paper; the palette now shares one lightness at about 4:1 on both themes.
- Skipped: the Tauri shell (`src-tauri/`). Building it needs WebKitGTK dev packages, a
  system dependency the cloud container lacks, so it can't be checked here. Bits UI,
  TanStack and d3 wait until a screen needs them. Playwright runs Chromium, not WebKit as
  the plan says, because only Chromium is installed in cloud sessions.
- Next: the Tauri shell, checked on Jules's Mac or with WebKitGTK installed (needs Jules's
  OK); color-blind check of the category palette; screenshot baselines.
- Open questions for Jules: pick the look on /dev/style (Paper or Console first); OK to
  install WebKitGTK in the cloud environment, or build the shell on the Mac? Plus those in
  docs/desktop-app-plan.md.
- Budget: 20, 10 and 30 minutes of 45; 30 isn't under half, so no change.

## 2026-11-17 (Tuesday, weekday run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add library ls: list the indexed samples, as --json rows for the app"
  (milestone 2 of docs/desktop-app-plan.md). The plan said the browser "queries" the index
  but not how; `library ls --json` streams one `row` event (kind `sample`) per sample, in
  line with "one process per command". Schema, docs and one test.
- State found: tests green on main (pytest and `pnpm check`), no open PRs or issues.
- Next: the Library screen in `app/` (virtual table, folder tree, filters) fed by these
  rows from a fixture until the Tauri shell exists. The Tauri shell still waits on
  WebKitGTK in the cloud env or a build on Jules's Mac.
- Open questions for Jules: Paper or Console look on /dev/style; WebKitGTK in the cloud
  environment or build the shell on the Mac. Plus those in docs/desktop-app-plan.md.
- Budget: 10, 30 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-18 (Wednesday, weekday run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add the Library screen: folder tree, sample table and filters" (milestone 2
  of docs/desktop-app-plan.md). `/library` in `app/` reads a recorded `library ls --json`
  run; filters by text, folder, category, channels and rating. Fourier's 19 categories map
  onto the 10 palette colors in `app/src/lib/library.js`.
- Skipped: TanStack Virtual (the table renders at most 500 rows, marked as a shortcut);
  the inspector, waveforms and audition, which need audio from the Tauri shell.
- State found: tests green on main, no open PRs or issues.
- Next: the library terrain (d3-hierarchy icicle) from the same rows, or the Tauri shell
  once WebKitGTK or the Mac is available.
- Open questions for Jules: Paper or Console look (screenshots of both in project files,
  app-style/); WebKitGTK in the cloud environment or build the shell on the Mac.
- Budget: 30, 25 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-19 (Thursday, weekday run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR #28 "Refuse a --db that isn't a library index instead of a traceback"
  (https://github.com/julesyoungberg/sample-shepherd/pull/28), the known gap from 11-17.
  PR #29 "Add the library terrain: folders as bands sized by sample count"
  (https://github.com/julesyoungberg/sample-shepherd/pull/29), milestone 2 visual 4.
  Screenshots in project files, app-style/terrain-*.png.
- Choice: the terrain is positioned buttons laid out in `library.js`, not SVG with
  `d3-hierarchy`: no new dependency, and keyboard reachable. The plan says so now.
- State found: tests green on main, no open PRs or issues.
- Next: what's left of milestone 2 (waveforms, audition, inspector) needs audio from the
  Tauri shell, which still waits on WebKitGTK in the cloud env or a build on Jules's Mac.
  Without it: TanStack Virtual for the table, or start milestone 3 screens from fixtures.
- Open questions for Jules: Paper or Console look; WebKitGTK in the cloud environment or
  build the shell on the Mac.
- Budget: 25, 25 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-20 (Friday, weekday run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add export check --json issue rows and the Export check screen" (milestone 3
  of docs/desktop-app-plan.md). `export check --json` sends every issue as a `row` (kind
  `issue`), not only the first `--show`; `/export` in `app/` lists them from a recorded run.
  Screenshots in project files, app-style/export-*.png.
- Skipped: clicking an issue through to the Library (the index holds master paths, not
  render paths); the render step with its dry run, which needs Fourier from the shell.
- State found: tests green on main, no open PRs; issue #30 still open (no user path hits it).
- Next: the Organize screen from a recorded `organize build` run (needs `--json` rows for
  what moved), or the Tauri shell once WebKitGTK or the Mac is available.
- Open questions for Jules: Paper or Console look; WebKitGTK in the cloud environment or
  build the shell on the Mac.
- Budget: 25, 25 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-22 (Sunday, weekend run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Keep library.index() from adding tables to a db that isn't an index"
  (fixes issue #30). `index()` checks an existing db before creating its tables.
- Tried and stopped: wiring the Library screen to the real CLI through the Tauri shell.
  It needs `@tauri-apps/api` (Tauri's own JS package for `invoke()`), a new dependency,
  so it waits on Jules.
- State found: tests green on main, no open PRs; #30 was the only open issue.
- Next: once Jules OKs `@tauri-apps/api`, a `library_ls` Rust command that runs
  `sample-shepherd --json library ls` from PATH and feeds `/library`. After that the
  PyInstaller sidecar build, which is also a new dependency.
- Open questions for Jules: OK to add `@tauri-apps/api` (app) and PyInstaller (build only)?
- Budget: 25, 25 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-23 (Monday, weekday run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add the Sync plan screen: totals, the plan flow and every row" (milestone 4
  of docs/desktop-app-plan.md). `/plan` in `app/` reads a recorded `plan-edit --json` run.
  The flow is positioned buttons laid out in `plan.ts` (no `d3-sankey`, so no new
  dependency); bands are bytes on one scale, and clicking one filters the rows.
  Screenshots in project files, app-style/plan-*.png.
- Skipped: excluding rows from the screen (needs the sidecar); the +Drive map and Device
  screen (no recorded listing fixture yet).
- State found: tests green on main, no open PRs or issues. Yesterday's question on
  `@tauri-apps/api` and PyInstaller is still unanswered.
- Next: the Device screen's +Drive map from a recorded `device listing` CSV, or the
  sidecar wiring once Jules OKs the two dependencies.
- Open questions for Jules: OK to add `@tauri-apps/api` (app) and PyInstaller (build only)?
- Budget: 25, 25 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-24 (Tuesday, weekday run)

- Minutes used: about 35 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add device listing --json rows and the Device screen's +Drive map"
  (milestone 4 of docs/desktop-app-plan.md). `device listing --json` sends each file as a
  `listing` row. `/device` in `app/` draws the map from a recorded run on the fake device,
  marked from the plan fixture (used outlined, deletes hatched). Screenshot in project
  files, app-style/device-dark.png.
- Skipped: free space on the map (needs capacity from `device info`), canvas drawing,
  project slots and the Backup button (need the sidecar).
- State found: tests green on main, no open PRs or issues. The `@tauri-apps/api` and
  PyInstaller question is still unanswered.
- Note: a stray remote branch `claude/device-drive-map` (same commit as this PR) couldn't
  be deleted from the cloud session; safe to delete.
- Next: `device info --json` with capacity so the map can show free space, or the sidecar
  wiring once Jules OKs the two dependencies.
- Open questions for Jules: OK to add `@tauri-apps/api` (app) and PyInstaller (build only)?
- Budget: 25, 25 and 35 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-25 (Wednesday, weekday run)

- Minutes used: about 35 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Show the +Drive's free space: device info reads df". `device info` runs
  `elektroid-cli df` and prints each storage's size, used and free; `--json` sends them as
  `storage` rows. `/device` in `app/` adds a space strip (each folder's share of the drive,
  then free space) from a recorded run. Screenshot in project files, app-style/device-dark.png.
- Skipped: canvas drawing, project slots and the Backup button (need the sidecar); the
  `info` key/value lines as `--json` events (no screen needs them yet).
- State found: tests green on main, no open PRs or issues. The `@tauri-apps/api` and
  PyInstaller question is still unanswered.
- Next: the sidecar wiring once Jules OKs the two dependencies; until then, the Organize
  screen from a recorded `organize build` run (needs `--json` rows for what moved).
- Open questions for Jules: OK to add `@tauri-apps/api` (app) and PyInstaller (build only)?
- Budget: 25, 35 and 35 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-26 (Thursday, weekday run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR #43 "Print sizes in KiB/MiB/GiB in both the CLI and the app" (closes #42,
  filed by Jules). `fmt_bytes` and the app's `formatSize` now share one rule, binary
  units as elektroid-cli prints them; transfer rates print in KiB/s.
- State found: tests green on main, no open PRs; #42 the only open issue. Jules approved
  `@tauri-apps/api` and PyInstaller on 2026-11-25.
- Next: the sidecar wiring, now unblocked: a Rust command that runs
  `sample-shepherd --json library ls` and feeds `/library` through `@tauri-apps/api`.
  Then the PyInstaller sidecar build.
- Open questions for Jules: none new.
- Budget: 35, 35 and 20 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-27 (Friday, weekday run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR #44 "Run library ls through the Tauri shell for the Library screen". The
  shell's one command, `library_ls`, runs `sample-shepherd --json library ls` from `PATH`;
  `/library` loads through `src/lib/sidecar.ts` and shows the CLI's error. A browser still
  gets the recorded run. Checked in a real window under Xvfb with a stand-in CLI;
  screenshot in project files, app-shell/library-from-cli-linux.png.
- No `@tauri-apps/api`: `withGlobalTauri` gives the page `invoke` without a package.
- State found: tests green on main, no open PRs or issues.
- Next: the PyInstaller sidecar build (`app/sidecar/`) and spawning it by its resolved
  path; then commands for the export, plan and device screens.
- Open questions for Jules: none new.
- Budget: 35, 20 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-28 (Saturday, weekend run)

- Minutes used: about 35 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Bundle the CLI in the app as a PyInstaller sidecar". `app/sidecar/build.py`
  builds the CLI as a onedir folder (about 40 MB), with the same data files the wheel
  force-includes, read from `pyproject.toml`. `pnpm tauri build --config
  src-tauri/tauri.sidecar.conf.json` bundles it, and the shell runs it in place of `PATH`.
  New `build` extra: `pyinstaller>=6` (approved 2026-11-25). Checked in a real window under
  Xvfb with no CLI on `PATH`; screenshot in project files, app-shell/library-from-sidecar-linux.png.
- Skipped: building the sidecar on macOS or Windows (no machine here), signing, a CI build.
- State found: tests green on main, no open PRs or issues.
- Next: confirm the sidecar keeps its executable bit in real installers (.deb, AppImage,
  .dmg; only `--no-bundle` was checked), with the first macOS build.
- Next: commands for the export, plan and device screens through the shell, then streaming
  events and cancel (`run_cli` in docs/desktop-app-plan.md).
- Open questions for Jules: none new.
- Budget: 20, 25 and 35 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-29 (Sunday, weekend run)

- Minutes used: about 40 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Read the Device screen from the CLI in the desktop window". The shell gains
  `device_listing` (its CSV goes to the app's data folder) and `device_info`; `/device`
  runs them one after the other, since the CLI's device lock refuses a second command
  meanwhile (found by a real-window run against the fake device). Screenshot in project
  files, app-shell/device-from-cli-linux.png.
- Skipped: the plan marks still come from a recorded run (needs a plan CSV picked in the
  app); no progress while the listing runs (needs streaming events).
- State found: tests green on main, no open PRs or issues.
- Next: streaming events and cancel (`run_cli` in docs/desktop-app-plan.md), so long device
  commands show progress; then the Setup screen from `tools --json`.
- Open questions for Jules: none new.
- Budget: 25, 35 and 40 minutes of 45; not all under half or at the cap, so no change.

## 2026-11-30 (Monday, weekday run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add the Setup screen from a recorded tools run". `/setup` in `app/` lists
  each helper tool `tools --json` looked for, its path and version, the commands it's
  needed for, and marks a missing one. Screenshot in project files, app-style/setup-dark.png.
- Skipped: running `tools` through the shell. PR #46 (from the 2026-11-29 run, still in
  review) gives the shell's commands one shared helper; adding a fourth command before it
  merges would conflict. Fourier's model download and its research-use notice wait for
  Jules's answer on bundling Fourier.
- State found: tests green on main, PR #46 open, no open issues.
- Next: a `tools` shell command once #46 merges; then streaming events and cancel
  (`run_cli` in docs/desktop-app-plan.md).
- Open questions for Jules: none new.
- Budget: 35, 40 and 20 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-01 (Tuesday, weekday run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Run tools through the Tauri shell for the Setup screen". The shell gains a
  read-only `tools` command; `/setup` loads through `runCli` like `/library` and shows the
  CLI's error. The CLI's missing-tool line now points to the README's Prerequisites, as
  `/setup` does (a nit from #47's review).
- Skipped: a real-window screenshot (Playwright stand-in and `cargo test` cover it; the
  real `tools --json` stdout was checked by hand).
- State found: tests green on main. PRs #46 and #47 were approved but unmerged for a day
  or two; their threads merged them when asked. Author threads seem to stall after an
  approval that lands while they're idle.
- Next: streaming events and cancel (`run_cli` in docs/desktop-app-plan.md), so long device
  commands show progress.
- Open questions for Jules: none new.
- Budget: 40, 20 and 20 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-02 (Wednesday, weekday run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add the Sync screen from a recorded sync run". `/sync` in `app/` shows how
  far a `sync --json` run got (progress bar, files, bytes sent, time left while running)
  and how it ended: counts and log path, the resume note when stopped, or the CLI's error.
  The fixture is a run stopped after 5 of 12 uploads. Screenshot in project files,
  app-style/sync-dark.png. Also fixed the start page's stale Setup link text.
- Skipped: running `sync` through the shell, and Stop and Resume buttons. Both need the
  shell to stream events and write the stop line (`run_cli` and `cancel` in
  docs/desktop-app-plan.md), plus the plan-to-sync safety flow (typed delete count, `--yes`).
- State found: tests green on main, no open PRs or issues.
- Next: streaming events and cancel in the shell (`tokio::process`, a Tauri Channel), first
  used by `/sync` and the Device screen's listing.
- Open questions for Jules: none new.
- Budget: 20, 20 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-03 (Thursday, weekday run)

- Minutes used: about 35 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Stream device listing progress to the Device screen". `device listing --json`
  sends a `progress` event per folder (folders read, found so far, bytes listed). The shell
  reads the CLI's stdout line by line and `device_listing` streams each event to the page
  through a Tauri channel, so `/device` shows how far the listing got. Checked in a real
  window under Xvfb against the fake device.
- Skipped: cancel (`{"type":"stop"}` on stdin, kill after a timeout). The shell still
  starts every command with no stdin; `device listing` doesn't check a stop flag yet.
- State found: tests green on main, no open PRs or issues.
- Next: cancel in the shell, then `sync` through the shell with the plan-to-sync safety
  flow (typed delete count, `--yes`) and Stop.
- Open questions for Jules: none new.
- Budget: 20, 25 and 35 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-04 (Friday, weekday run)

- Minutes used: about 30 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Stop the Device screen's listing". `device listing --json` takes the stop
  line on stdin and stops after the folder in flight (no CSV written). The shell starts
  commands with a piped stdin; a `cancel` command writes the stop line to the streamed
  command and kills it if it's still running after 10 s. `/device` shows a Stop button
  while the listing runs.
- Skipped: a real-window check under Xvfb (Rust tests cover the stop line and the kill;
  Playwright covers the button). The CLI's stop message says "rerun to resume", which fits
  sync better than listing.
- State found: tests green on main, no open PRs or issues.
- Next: `sync` through the shell with the plan-to-sync safety flow (typed delete count,
  `--yes`) and Stop, reusing `cancel`.
- Open questions for Jules: none new.
- Budget: 25, 35 and 30 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-05 (Saturday, weekend run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Keep the device locked while a killed CLI's elektroid-cli finishes". The
  device lock's file handle is inheritable and `elektroid-cli` runs with `close_fds=False`,
  so when the app's Stop has to kill the CLI, the `elektroid-cli` it started holds the lock
  until its file is done. This was the fix the plan asked for before `sync` uses the kill.
- Skipped: `sync` through the shell. It needs a real plan first, and the Plan screen still
  reads a recorded run; running `plan` from the app needs the export folder, the `projects
  used` CSV and the device folder as inputs, which no screen picks yet.
- State found: tests green on main, no open PRs or issues.
- Next: the Plan screen running `plan` through the shell (inputs from the listing the
  Device screen writes, plus picked export and used CSV), then `sync` with the typed
  delete count and Stop. A sync Stop needs a grace period longer than one file's transfer.
- Open questions for Jules: none new.
- Budget: 35, 30 and 20 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-06 (Sunday, weekend run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Make the sync plan from the Plan screen". `/plan` has an export folder and
  an optional used samples CSV (kept between visits) and a Make plan button. In the desktop
  window it runs `plan --json` through a new read-only shell command against the listing
  the Device screen wrote; the plan CSV goes next to it in the app's data folder.
- Skipped: a file picker (Tauri's dialog plugin is a new dependency, so typed paths for
  now), `--prune`, `--folders` and `--replace`, and the Device screen's marks still come
  from the recorded plan. No real-window check under Xvfb (cargo test pins the arguments).
- State found: tests green on main. PR #53 (ingest) is another thread's; left alone.
- Next: the Device screen marks from the app's own plan; `sync` through the shell with the
  typed delete count and Stop (grace period longer than one file's transfer).
- Open questions for Jules: OK to add Tauri's dialog plugin (`tauri-plugin-dialog` and its
  JS package) for real folder and file pickers?
- Budget: 30, 20 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-07 (Monday, weekday run)

- Minutes used: about 35 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Show a picked sample and its waveform in the Library inspector". Clicking a
  row shows the sample's metadata in an inspector on the right; in the desktop window the
  shell's new `peaks` command reads the WAV in Rust (`app/src-tauri/src/peaks.rs`, 8 to
  32-bit PCM and 32-bit float, no new crate) and the inspector draws it with `Waveform`.
  `library ls --json` now puts the index's `root` in its result summary, so the app can
  find each file.
- Skipped: audition (needs an audio path through the shell), peak caching, mini strips in
  table rows, AIFF and FLAC waveforms.
- State found: tests green on main. Open PRs from other threads, left alone: #53 (ingest),
  #54 (Plan screen runs `plan`, from the 2026-12-06 run, which left no log entry), #56, #57.
- Next: audition in the inspector (Space and arrow keys). `sync` through the shell waits
  on #54.
- Open questions for Jules: none new.
- Budget: 30, 20 and 35 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-08 (Tuesday, weekday run)

- Minutes used: about 30 of 45 (active work, ten of it Fourier's own suite; review wait not
  counted). Subagents: 0.
- Shipped: PR "Fourier patch 0013: adaptive folders split and trim by the budget" for issue
  #66. A group splits by the files the budget gives it, not by its pool, and the largest
  folders give way whenever folders are adaptive. All 13 patches apply to the base and
  Fourier's suite passes (2071 passed).
- Skipped: a real build on Jules's library with `size = "6GB"` (needs the Mac); folding the
  fix into patch 0004 (would mean rebasing 0005 to 0012).
- State found: tests green on main. Open PRs from other threads, left alone: #67, #68, #69.
- Next: audition in the Library inspector needs native playback (`symphonia` and `rodio`
  crates per docs/desktop-app-plan.md), which is a new dependency for Jules to OK.
- Open questions for Jules: OK to add the `symphonia` and `rodio` Rust crates for audition?
  Still open: Tauri's dialog plugin for folder and file pickers.
- Budget: 20, 25, 35 and 30 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-09 (Wednesday, weekday run)

- Minutes used: about 30 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR #71 "Audition samples in the Library inspector"
  (https://github.com/julesyoungberg/sample-shepherd/pull/71). Play button in the inspector;
  Space plays or stops, Up and Down pick the next row and play it. The shell's new `audio`
  command returns the file's bytes and the webview plays them with Web Audio (no CSP change,
  no new package). Also fixed `selected` being a deep-state proxy, which hid the row highlight.
- Skipped: audible check (no sound out in the cloud), streaming long files, volume, loop.
- State found: tests green on main. Issue #66 and open PRs #67 to #70 belong to other
  threads; left alone. No log entry for 2026-12-08.
- Next: the Device screen's marks from the app's own plan; `sync` through the shell with the
  typed delete count and Stop (grace period longer than one file's transfer).
- Open questions for Jules: OK to add Tauri's dialog plugin for real folder and file pickers?
  (asked 2026-12-06, still open).
- Budget: 25, 35 and 30 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-10 (Thursday, weekday run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR #72 "Mark the Device screen's map from the Plan screen's last plan"
  (https://github.com/julesyoungberg/sample-shepherd/pull/72). The map's used and delete
  marks come from the plan made on `/plan` this session, not a recorded fixture. With no
  plan nothing is marked, and the two screens link to each other.
- Skipped: keeping the plan across app restarts (a stale plan shouldn't mark a fresh listing).
- State found: tests green on main. The 2026-12-08 and 2026-12-09 log entries sit on their
  open PRs (#70, #71), not on main yet. Issue #66 and PRs #67 to #71 belong to other
  threads; left alone.
- Next: `sync` through the shell with the typed delete count and Stop (grace period longer
  than one file's transfer).
- Open questions for Jules: OK to add Tauri's dialog plugin for real folder and file pickers?
  (asked 2026-12-06, still open).
- Budget: 30, 30 and 20 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-11 (Friday, weekday run)

- Minutes used: about 30 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Run the sync from the Sync screen". In the desktop window `/sync` runs the
  Plan screen's last plan through a new shell command `sync`, streaming progress, with Stop
  (5 minute grace, longer than one file's transfer). A plan with deletes asks for their
  number typed back; Rust passes `--yes` and the used CSV only when it matches the plan,
  and with nothing typed runs `--no-delete`. Making a new plan removes the old sync log, so
  a resume never skips a new plan's upload by an old plan's entry.
- Skipped: a real-window check under Xvfb and any run against a device (Jules does the
  first real run, per the plan's milestone 5). No check that the plan is fresher than the
  device listing; the CLI never overwrites and rechecks deletes.
- State found: tests green on main. Open PRs #66 to #72 belong to other threads; left
  alone. #67, #70, #71 and #72 show an approved verdict but aren't merged yet.
- Next: the Device screen's marks (PR #72) and this PR's Sync screen share the Plan screen's
  plan; once both merge, re-read the listing after a sync so the map isn't stale.
- Open questions for Jules: OK to add Tauri's dialog plugin for real folder and file
  pickers? (asked 2026-12-06, still open).
- Budget: 30, 20 and 30 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-12 (Saturday, weekend run)

- Minutes used: about 25 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Run the export check from the Export screen". You type the render folder
  and profile; in the desktop window Check runs `export check --json` through the shell's
  new `export_check` command. Also fixed `export check` passing a missing folder as
  "0 files, OK": it now exits 2 with an error.
- Skipped: a profile picker (needs a CLI command that lists profiles); a real-window check
  under Xvfb.
- State found: tests green on main. PR #73 (Sync screen, the 2026-12-11 run, no log entry on
  main yet) and #67 to #70 belong to other threads; left alone. Issue #66 has PR #70.
- Next: once #73 merges, nothing on the Device screen writes yet: Backup button. Then the
  Organize screen (milestone 3).
- Open questions for Jules: OK to add Tauri's dialog plugin for real folder and file pickers?
  (asked 2026-12-06, still open).
- Budget: 30, 20 and 25 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-13 (Sunday, weekend run)

- Minutes used: about 35 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Index the library from the Library screen". In the desktop window the
  Library screen takes a folder, runs `library index` through the shell's new
  `library_index` command with progress and Stop, then lists again. `library index` now
  takes the stop line: it stops after the file in flight and keeps what it read. Also
  dropped the plan's open question on the license (GPL-3.0-or-later is in LICENSE).
- Skipped: a dry run before indexing (it writes only the index), a folder picker (waits on
  the dialog plugin question), a real-window check under Xvfb.
- State found: tests green on main. PRs #67 to #70, #73 and #74 and issue #66 belong to
  other threads; left alone.
- Next: the Organize screen (needs a "what moved" summary from `organize build`, a CLI
  piece the plan doesn't spec yet); the Settings screen.
- Open questions for Jules: OK to add Tauri's dialog plugin for real folder and file pickers?
  (asked 2026-12-06, still open).
- Budget: 30, 20 and 35 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-14 (Monday, weekday run)

- Minutes used: about 30 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Show what an organize build changed". New `organize diff OLD NEW` reads two
  masters' `manifest.json` and reports each sample that moved, was added or removed, and
  each category's count before and after, with `--json` rows (`kind: change`) for the
  Organize screen.
- Skipped: "dropped duplicates" (the manifest doesn't record them, as far as the code here
  knows); saving the old manifest automatically before `organize build`; the screen itself
  (three app PRs are still open and would conflict).
- State found: tests green on main. Seven open PRs from other threads (#67 to #70, #73 to
  #75). #67, #70 and #75 have an approved verdict and #73 and #74 have changes requested,
  but their author threads ended before the review came and never woke. Asked the
  coordinator to wake them. Left the PRs alone.
- Next: the Organize screen on `organize diff`, once the app PRs merge. `organize diff`
  should warn when the two manifests have different `src_roots` (review note on #76).
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy? OK to add Tauri's dialog plugin (asked
  2026-12-06, still open)?
- Budget: 25, 35 and 30 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-15 (Tuesday, weekday run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Library index follow-ups" (issue #77). Ctrl-C during `library index` keeps
  the files read so far, as the app's Stop does, instead of rolling back the whole run. A
  stopped run also drops index rows for files gone from the library. With no folder saved,
  the Library screen's folder field starts as the indexed folder.
- Skipped: more than one library per index (needs its own design, as #77 says).
- State found: tests green on main. Open PRs #67 and #68 belong to other threads; left alone.
- Next: `organize diff` warns when the two manifests have different `src_roots` (review
  note on #76); then the Organize screen on `organize diff`.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy? OK to add Tauri's dialog plugin (asked
  2026-12-06, still open)?
- Budget: 35, 30 and 20 minutes of 45; not all under half or at the cap, so no change.

## 2026-12-16 (Wednesday, weekday run)

- Minutes used: about 15 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Warn when organize diff compares masters with different source folders"
  (review note on #76). `organize diff` sends a `warn` event and prints a warning when the
  two manifests' `src_roots` differ, since samples match by their path inside a source folder.
- State found: tests green on main. Open PRs #67 and #68 belong to other threads; left alone.
- Next: the Organize screen on `organize diff`; the Settings screen.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy? OK to add Tauri's dialog plugin (asked
  2026-12-06, still open)?
- Budget: 30, 20 and 15 minutes of 45; not all under half (30 isn't) or at the cap, so no change.

## 2026-12-17 (Thursday, weekday run)

- Minutes used: about 20 of 45 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Show what an organize build changed on the Organize screen". New `/organize`
  screen: two typed masters (kept for next time), Compare runs `organize diff --json`
  through the shell's new `organize_diff` command, then shows the summary, each category's
  count before and after, each change, and the CLI's warning when source folders differ.
- Skipped: running `organize build` from the screen (long Fourier run with dry run first;
  needs streaming and Stop), links from each change to the Library, a folder picker.
- State found: tests green on main. Open PRs #67 and #68 belong to other threads; left alone.
- Next: run `organize build` (dry run first) from the Organize screen; the Settings screen.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy? OK to add Tauri's dialog plugin (asked
  2026-12-06, still open)?
- Budget: 15, 20 and 20 minutes of 45, all under half, so budget_minutes goes from 45 to 30.

## 2026-12-18 (Friday, weekday run)

- Minutes used: about 25 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Add the Settings screen". New `/settings` screen: pick the theme (Console or
  Paper, kept and applied on every screen), see the config's paths read-only from
  `config show --json` (its summary now carries them), and the keyboard shortcuts.
- Skipped: editing paths from the app (needs a CLI command that writes the config; nobody
  has asked), editable shortcuts, running `organize build` from the Organize screen (Fourier's
  output has no JSON events yet, so it needs its own design).
- State found: tests green on main. Open PRs #67, #68 and #81 belong to other threads; left alone.
- Next: `organize build` from the Organize screen (dry run first), which needs `--json`
  events wrapped around Fourier's output.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy? (The dialog plugin question is in PR #81.)
- Budget: 20 of 45, 20 of 45 and 25 of 30; not all under half or at the cap, so no change.

## 2026-12-19 (Saturday, weekend run)

- Minutes used: about 30 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Run organize build from the Organize screen". With `--json`, `organize build`
  sends each line Fourier writes as a new `log` event. The Organize screen gets Dry run and
  Build buttons (Build only after a dry run that went through) and shows Fourier's output as
  it comes, through the shell's new streamed `organize_build` command.
- Skipped: Stop for a build (the CLI would have to stop Fourier part way; unknown whether
  that leaves a half-written master), progress bars (Fourier has no structured progress),
  `--stems` builds from the screen.
- State found: tests green on main. Open PRs #67, #68 and #81 belong to other threads; left alone.
- Next: decide whether a build can be stopped safely (read Fourier's build loop); `--stems`
  on the Organize screen.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 20 of 45, 25 of 30 and 30 of 30; not all under half or at the cap with work left
  at each, so no change.

## 2026-12-20 (Sunday, weekend run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Build the ingested loops from the Organize screen". An Ingested loops checkbox
  runs `organize build --stems` (dry run first). Build needs a dry run of the same kind, so
  switching the checkbox after a dry run turns Build off.
- Skipped: Stop for a build (still unknown whether stopping Fourier part way leaves a
  half-written master; needs a read of Fourier's build loop).
- State found: tests green on main. Open PRs #67, #68 and #81 belong to other threads; left alone.
- Next: read Fourier's build loop to decide if a build can be stopped safely.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 25 of 30, 30 of 30 and 15 of 30; not all under half or at the cap, so no change.

## 2026-12-21 (Monday, weekday run)

- Minutes used: about 25 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Stop an organize build from the Organize screen". Read Fourier's build loop
  (fourier-samples 131ee62, `cli/build.py`, `cli/_app.py`): a build writes into
  `<master>.next`, swaps in only at the end with a resumable swap mark, and Ctrl-C prints
  what it kept. So on the stop line the CLI sends Fourier SIGINT (to its own process group),
  and the screen gets a Stop button. `cancel` now takes the shell command's name, so each
  screen's Stop stops only its own run.
- Skipped: Windows (killpg is POSIX; marked as a shortcut in `organize/fourier.py`).
- State found: tests green on main. Open PRs #67, #68 and #81 belong to other threads; left alone.
- Next: links from each change on the Organize screen to the Library; editing config paths
  from Settings if Jules wants it.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 30 of 30, 15 of 30 and 25 of 30; not all under half or at the cap, so no change.

## 2026-12-22 (Tuesday, weekday run)

- Minutes used: about 30 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Turn sync plan rows off and on from the Plan screen". Each upload and delete
  on the Plan screen gets a Sync box that runs `plan-edit --exclude` or `--include` on that
  row through the shell's new `plan_edit` command; the rows and totals follow, and a failed
  edit shows the CLI's error and leaves the box as it was. The sync log is kept.
- Skipped: excluding many rows at once (one call per box; nobody has asked for bulk), links
  from each Organize change to the Library (the diff's source paths and the library index's
  paths may not line up; needs a look first).
- State found: tests green on main. Open PRs #67, #68 and #81 belong to other threads; left alone.
- Next: links from each Organize change to the Library; editing config paths from Settings
  if Jules wants it.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 15, 25 and 30 of 30; not all under half or at the cap, so no change.

## 2026-12-23 (Wednesday, weekday run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Link each Organize change to its sample in the Library". The After path of each
  moved or added sample opens `/library?q=<path>`, and the Library starts with that path in
  its filter. Both sides are master-relative paths, so the link finds the sample when the
  Library indexes the new master. Removed samples get no link.
- Skipped: the Before path (the old master is usually not the one indexed).
- State found: tests green on main. Open PRs #67, #68 and #81 belong to other threads; left alone.
- Next: editing config paths from Settings if Jules wants it; README screenshots and
  `docs/app/` guides from the Playwright fixtures (roadmap). If it confuses in practice: a
  hint on the Library when a linked path matches nothing (another master is indexed).
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 25, 30 and 15 of 30; not all under half or at the cap, so no change.

## 2026-12-24 (Thursday, weekday run)

- Minutes used: about 20 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "App guide: find a sample in the Library". The first page in `docs/app/`
  (index, filter, audition), linked from `docs/README.md`, with a screenshot from the new
  `pnpm docs:screenshots` in `app/` (its own Playwright config and folder, not part of
  `pnpm test`; it fakes the desktop window with the recorded library run).
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: one guide per screen in the same shape (Organize, Export check, Plan, Device, Sync,
  Setup, Settings), then README screenshots from the same script.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 30, 15 and 20 of 30; not all under half or at the cap, so no change.

## 2026-12-25 (Friday, weekday run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "App guide: sort the library with Organize". `docs/app/organize.md` (build,
  dry run, stop, compare two masters, links to the Library), linked from `docs/README.md`, with
  a screenshot from a new `docs-screenshots/organize.spec.ts` (plain browser, recorded runs).
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: guides for Export check, Plan, Device, Sync, Setup and Settings in the same shape,
  then README screenshots from the same script.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 15, 20 and 15 of 30; not all under half or at the cap, so no change.

## 2026-12-26 (Saturday, weekend run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "App guide: check a render with Export check". `docs/app/export.md` (check a
  render, what each issue means, what to do), linked from `docs/README.md`, with a screenshot
  from a new `docs-screenshots/export.spec.ts` (plain browser, recorded check).
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: guides for Plan, Device, Sync, Setup and Settings in the same shape, then README
  screenshots from the same script.
- Open questions for Jules: should `organize build` keep a copy of the old manifest so the
  app can show the diff without a manual copy?
- Budget: 20, 15 and 15 of 30; not all under half or at the cap, so no change.

## 2026-12-27 (Sunday, weekend run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "App guide: plan a sync with the Plan screen". `docs/app/plan.md` (make a plan,
  read the flow and rows, turn rows off), linked from `docs/README.md`, with a screenshot from
  a new `docs-screenshots/plan.spec.ts` (plain browser, recorded plan).
- Found: the Plan screen runs `plan` without `--prune` or `--masters`, so its plans only
  upload, and its Used samples CSV field changes nothing. The guide says so.
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: guides for Device, Sync, Setup and Settings in the same shape, then README screenshots.
- Open questions for Jules: should the Plan screen offer deletes (`--prune`) and renames
  (`--masters`), or drop the Used samples CSV field? Should `organize build` keep a copy of
  the old manifest so the app can show the diff without a manual copy?
- Budget: 15, 15 and 15 of 30; not all under half or at the cap, so no change.

## 2026-12-28 (Monday, weekday run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "App guide: see what's on the +Drive with the Device screen". `docs/app/device.md`
  (read the +Drive, read the map, what the marks mean), linked from `docs/README.md`, with a
  screenshot from a new `docs-screenshots/device.spec.ts` (makes the recorded plan, then opens
  the Device screen so the marks show).
- Found: the map's marks come from the last plan made on the Plan screen, which plans uploads
  only, so in the desktop window the map never shows marks. The guide says so.
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: guides for Sync, Setup and Settings in the same shape, then README screenshots.
- Open questions for Jules: should the Plan screen offer deletes (`--prune`) and renames
  (`--masters`), or drop the Used samples CSV field? Should `organize build` keep a copy of
  the old manifest so the app can show the diff without a manual copy?
- Budget: 15, 15 and 15 of 30; all at half, not under it, so no change.

## 2026-12-29 (Tuesday, weekday run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "App guide: send a plan to the device with the Sync screen". `docs/app/sync.md`
  (run a sync, stop and resume, deletes), linked from `docs/README.md`, with a screenshot from
  a new `docs-screenshots/sync.spec.ts` (plain browser, recorded stopped run).
- Found: the delete question on the Sync screen never shows in the desktop window, since the
  Plan screen plans uploads only. The guide says so.
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: guides for Setup and Settings in the same shape, then README screenshots.
- Open questions for Jules: should the Plan screen offer deletes (`--prune`) and renames
  (`--masters`), or drop the Used samples CSV field? Should `organize build` keep a copy of
  the old manifest so the app can show the diff without a manual copy?
- Budget: 15, 15 and 15 of 30; all at half, not under it, so no change.

## 2026-12-30 (Wednesday, weekday run)

- Minutes used: about 15 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "App guides: Setup and Settings screens". `docs/app/setup.md` (check tools,
  what to do when one is missing) and `docs/app/settings.md` (look, paths, shortcuts), linked
  from `docs/README.md`, with screenshots from new `docs-screenshots/setup.spec.ts` and
  `settings.spec.ts` (plain browser, recorded output).
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: every app screen now has a guide. README screenshots from the same script (Jules asked
  for screenshots in the README once the app UI exists).
- Open questions for Jules: should the Plan screen offer deletes (`--prune`) and renames
  (`--masters`), or drop the Used samples CSV field? Should `organize build` keep a copy of
  the old manifest so the app can show the diff without a manual copy?
- Budget: 15, 15 and 15 of 30; all at half, not under it, so no change.

## 2026-12-31 (Thursday, weekday run)

- Minutes used: about 10 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "README: Desktop app section with screenshots". Library and Plan screenshots
  from `docs/app/images/` plus links to the screen guides and `app/README.md`.
  `tests/test_readme_links.py` also checks `raw/main/` image links point to real files.
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: every app screen has a guide and the README shows the app. Remaining roadmap items
  mostly need Jules (publishing, landing page deploy) or the open questions below.
- Open questions for Jules: should the Plan screen offer deletes (`--prune`) and renames
  (`--masters`), or drop the Used samples CSV field? Should `organize build` keep a copy of
  the old manifest so the app can show the diff without a manual copy?
- Budget: 15, 15 and 10 of 30; not all under half, so no change.

## 2027-01-01 (Friday, weekday run)

- Minutes used: about 10 of 30 (active work; review wait not counted). Subagents: 0.
- Shipped: PR "Roadmap: desktop app screens and guides are done". `docs/roadmap.md` said the
  Tauri shell was next and the guides and README screenshots were still to come; it now lists
  what's left (Setup and Settings writing the config, packaging, later visualizations). Also
  drops "Open-source the repository": the repo is public with a GPL-3.0 LICENSE.
- State found: tests green on main. Open PRs #67, #68 and #88 belong to other threads; left alone.
- Next: packaging (milestone 6) waits on the plan's open questions for Jules. Most other
  roadmap items need Jules (publishing, landing page deploy).
- Open questions for Jules: Fourier in the app, Apple Developer ID, Windows build (plan's open
  questions). Should the Plan screen offer deletes (`--prune`) and renames (`--masters`)?
  Should `organize build` keep a copy of the old manifest for the diff?
- Budget: 15, 10 and 10 of 30; not all under half, so no change.
