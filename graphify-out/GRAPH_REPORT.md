# Graph Report - sample-shepherd  (2026-12-07)

## Corpus Check
- 158 files · ~95,769 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: .patch 11, .jsonl 7, (none) 5)

## Summary
- 1555 nodes · 3148 edges · 91 communities (70 shown, 21 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 168 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6bfe0f7e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- drive_match.py
- make_plan
- Working notes: Digitakt II library build
- cli.py
- report.py
- projects.py
- dataclasses
- BUDGETS
- site/package.json
- test_eval.py
- main
- conftest.py
- config.py
- elektron.py
- test_cli_fake_device.py
- MemoryDevice
- Device
- Desktop app plan
- Roadmap
- test_json_events.py
- ElektronDevice
- CLAUDE.md repo rules
- make_wav
- sample-shepherd README
- pipeline.py
- cli_reference.py
- Evaluating category sorting
- content.js
- Device session 1 checklist
- digitakt_2_50.yaml
- digitakt_2_50_3.yaml
- digitakt_2_50_4.yaml
- generic_folder_3.yaml
- generic_folder_4.yaml
- fourier.py
- Patch 0009 section folders (CATEGORY_SECTIONS)
- test_legacy_scripts.py
- pytest
- main.rs
- test_ingest_identify.py
- site/src/routes/+page.svelte
- install-graphify.sh
- util.py
- Claude graphify instructions (.claude/CLAUDE.md)
- +layout.js
- Landing Page Favicon (framed orange square)
- sample-shepherd
- test_ingest.py
- os
- device/+page.svelte
- pathlib
- labels.py
- app/package.json
- library/+page.svelte
- library.py
- plan/+page.svelte
- split.py
- test_ingest_split.py
- tauri.conf.json
- sidecar.ts
- read_csv
- volca.py
- @playwright/test
- events.ts
- test_volca.py
- style/+page.svelte
- Storage
- sync/+page.svelte
- compilerOptions
- collections
- sample-shepherd: handoff to the project coordinator
- export.ts
- digitakt_2_50_5.yaml
- generic_folder_5.yaml
- Ingesting purchased tracks
- scripts
- default.json
- DeviceInfo
- README.md
- style.spec.ts
- allowBuilds
- app/src/routes/+layout.svelte
- site/src/routes/+layout.svelte
- @tailwindcss/vite@^4.0.0
- ssr
- sample-shepherd-app

## God Nodes (most connected - your core abstractions)
1. `make_wav()` - 45 edges
2. `build_parser()` - 34 edges
3. `_out()` - 28 edges
4. `Working notes: Digitakt II library build` - 28 edges
5. `ElektronDevice` - 25 edges
6. `run_sync()` - 25 edges
7. `read_csv()` - 22 edges
8. `Device` - 21 edges
9. `BUDGETS` - 20 edges
10. `DeviceError` - 20 edges

## Surprising Connections (you probably didn't know these)
- `SAMPLE_SHEPHERD_LOCK_DIR per-device lock folder` --conceptually_related_to--> `device_lock()`  [INFERRED]
  docs/cli/configuration.md → src/sample_shepherd/util.py
- `Sync safety: per-device lock, --yes gate on rm/rmdir` --conceptually_related_to--> `device_lock()`  [INFERRED]
  docs/research-fourier-elektroid.md → src/sample_shepherd/util.py
- `Device interface (sample_shepherd.sync.device.Device)` --references--> `Device`  [EXTRACTED]
  docs/adding-a-device.md → src/sample_shepherd/sync/device.py
- `Adding a device family` --references--> `get_backend()`  [EXTRACTED]
  docs/adding-a-device.md → src/sample_shepherd/sync/device.py
- `Safety invariants in the code` --references--> `device_lock()`  [EXTRACTED]
  CLAUDE.md → src/sample_shepherd/util.py

## Import Cycles
- 1-file cycle: `app/src-tauri/src/main.rs -> app/src-tauri/src/main.rs`
- 1-file cycle: `app/src-tauri/src/peaks.rs -> app/src-tauri/src/peaks.rs`

## Hyperedges (group relationships)
- **CLI user guides** — docs_cli_getting_started, docs_cli_configuration, docs_cli_commands, docs_cli_reference [EXTRACTED 1.00]
- **CLI pieces the desktop app needs** — docs_cli_commands_json_output, docs_cli_commands_library_index, docs_cli_commands_plan_edit, docs_cli_commands_cooperative_stop, docs_desktop_app_plan_sidecar_protocol [EXTRACTED 1.00]
- **Library build phases 0 to 2c** — docs_history_phase0_report, docs_history_phase1_report, docs_history_phase2_report, docs_history_phase2b_plan, docs_history_phase2b_report, docs_history_phase2c_plan [EXTRACTED 1.00]
- **Device deletion safety guards** — docs_history_working_notes_matching_rule, docs_research_fourier_elektroid_used_samples_not_available, docs_research_fourier_elektroid_sync_safety_notes, scripts_delete_replaced, scripts_delete_list [INFERRED 0.75]
- **Fourier local patch series 0001-0009** — docs_history_phase1_report_sd_vendor_prefix_patch, docs_history_phase2b_plan_patch_0004_adaptive_folders, docs_history_phase2b_report_patch_0005_tempo_groups, docs_history_phase2b_report_patch_0006_foley_materials, docs_history_phase2c_plan_patch_0007_tonal_names, docs_history_phase2c_plan_patch_0008_finer_groups, docs_history_working_notes_digitakt_2_50_4_profile [INFERRED 0.85]
- **Sync safety guards (dry-run, --yes, project-use protection, device lock)** — claude_safety_invariants, readme_safety_first, docs_cli_commands_how_plan_decides, src_sample_shepherd_util_device_lock, docs_adding_a_device_empty_sample_list_rule [INFERRED 0.85]

## Communities (91 total, 21 thin omitted)

### Community 0 - "drive_match.py"
Cohesion: 0.14
Nodes (16): main(), DriveFile, load_drive(), load_sources(), Match, Matcher, _md5(), new_paths() (+8 more)

### Community 1 - "make_plan"
Cohesion: 0.12
Nodes (25): cmd_plan(), cmd_plan_edit(), _emit_plan_rows(), export_files(), load_plan(), load_replace(), make_plan(), ordered() (+17 more)

### Community 2 - "Working notes: Digitakt II library build"
Cohesion: 0.05
Nodes (51): Phase 0 report: setup and inspection, CLAP model (laion/clap-htsat-unfused), Device path locks set at publish v1 / render --release, Fourier Samples (pinned 131ee62), Phase 1 test subset (480 files, 4 packs), Source library: Samples/sample packs (44,396 audio files), Samples/Sounds folder (undecided source), Phase 1 report: test run on 4 packs (+43 more)

### Community 3 - "cli.py"
Cohesion: 0.09
Nodes (43): build_parser(), cmd_config_init(), cmd_config_show(), cmd_device_info(), progress(), cmd_device_ls(), cmd_eval_categories(), cmd_eval_import() (+35 more)

### Community 4 - "report.py"
Cohesion: 0.13
Nodes (9): path_key(), align(), load_predictions(), by_provenance(), _f(), format_report(), results_json(), run() (+1 more)

### Community 5 - "projects.py"
Cohesion: 0.18
Nodes (12): cmd_projects_used(), completeness(), device_path(), _get(), hash_hex(), load_used(), read_manifest(), sha256() (+4 more)

### Community 6 - "dataclasses"
Cohesion: 0.07
Nodes (18): bootstrap_ci(), ClassStats, evaluate(), Result, check_render(), default_name_limit(), Issue, bundled_dir() (+10 more)

### Community 7 - "BUDGETS"
Cohesion: 0.07
Nodes (28): advanced, BUDGETS, DIR_CAPS, FOLDER_ADAPTIVE, FOLDER_MIN_FILES, FOLDER_TARGET_FILES, GROUP_MIN_FOLDERS, MAX_PER_FAMILY (+20 more)

### Community 8 - "site/package.json"
Cohesion: 0.10
Nodes (25): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, svelte@^5.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, @sveltejs/vite-plugin-svelte@^5.0.0, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+17 more)

### Community 9 - "test_eval.py"
Cohesion: 0.10
Nodes (17): manifest(), run(), _run(), test_baselines(), test_cli_eval_predictions_json_and_dry_run(), test_cli_import_ratings(), test_cli_sample_refuses_overwrite(), test_csv_predictions_and_abstain() (+9 more)

### Community 10 - "main"
Cohesion: 0.14
Nodes (6): main(), Events, test_missing_elektroid_is_a_clear_error(), run_json(), _run(), test_a_crash_still_ends_the_stream_with_an_error()

### Community 11 - "conftest.py"
Cohesion: 0.12
Nodes (11): add_slot(), fake_device(), make_project(), no_retry_sleep(), private_lock_dir(), test_entry_without_file_name(), test_missing_samples_list_with_samples_in_the_zip_is_an_error(), test_not_a_zip() (+3 more)

### Community 12 - "config.py"
Cohesion: 0.14
Nodes (11): _check_keys(), Config, example_config(), find_config_file(), _hint(), Ingest, _ingest(), load() (+3 more)

### Community 13 - "elektron.py"
Cohesion: 0.17
Nodes (12): DeviceError, parse_info(), parse_project_ls(), parse_sample_ls(), _subprocess_runner(), parse_human_size(), test_info_filesystems(), test_project_ls_fixed_columns() (+4 more)

### Community 14 - "test_cli_fake_device.py"
Cohesion: 0.10
Nodes (11): calls(), run(), _run(), test_export_check_cli(), test_full_flow(), test_interrupted_backup_is_redone(), test_listing_backup_and_used_only_read_the_device(), test_plan_expands_home_in_export_and_used() (+3 more)

### Community 16 - "Device"
Cohesion: 0.09
Nodes (4): Device, Entry, get_backend(), ProjectSlot

### Community 17 - "Desktop app plan"
Cohesion: 0.14
Nodes (16): Daily work log, Daily Project Work: Sample Shepherd task, Open questions for Jules (design, bundling Fourier, Developer ID, Windows, license, Node/Rust tooling), PR #16 Add library index, Stopping a sync via {"type":"stop"} on stdin, --json event stream (start/row/progress/result/error), library index command, plan-edit command (+8 more)

### Community 18 - "Roadmap"
Cohesion: 0.19
Nodes (13): Roadmap, Desktop app (desktop-app-plan.md), Landing page (site/, not deployed), TUI or web page for reviewing plans, Publish CLI to PyPI and choose a license, More devices: SDS samplers, Landing page README, src/app.css design tokens (field manual direction) (+5 more)

### Community 19 - "test_json_events.py"
Cohesion: 0.09
Nodes (7): test_device_listing_stops_between_folders_when_asked(), test_export_check_streams_every_issue(), test_ingest_dry_run_sends_a_row_per_file(), test_library_index_reports_progress_for_each_file_it_reads(), test_library_ls_streams_each_indexed_sample(), test_plan_streams_each_row_and_totals(), test_sync_reports_progress_and_stops_between_files_when_asked()

### Community 21 - "CLAUDE.md repo rules"
Cohesion: 0.15
Nodes (4): CLAUDE.md repo rules, Adding a device family, Device interface (sample_shepherd.sync.device.Device), App testing plan

### Community 22 - "make_wav"
Cohesion: 0.23
Nodes (11): make_wav(), rows(), snapshot(), test_cli_library_index_dry_run_writes_nothing(), test_index_fills_ratings_from_fourier_ratings_json(), test_index_reads_the_master_and_updates_incrementally(), test_index_refuses_a_db_inside_the_master_or_another_masters_db(), test_index_skips_unreadable_files_and_indexes_the_rest() (+3 more)

### Community 23 - "sample-shepherd README"
Cohesion: 0.30
Nodes (14): Adding a device profile, Commands guide, Exit codes (0,1,2,3,130), Configuration guide, SAMPLE_SHEPHERD_LOCK_DIR per-device lock folder, Config file lookup order, Config settings table (work_dir, device, elektroid, fourier, export, sync protected, transfer), Getting started: sample packs to a synced Digitakt II (+6 more)

### Community 24 - "pipeline.py"
Cohesion: 0.06
Nodes (29): analyze(), combine(), _essentia_detect(), _first_fitting_tick(), format_key(), same_tempo(), duration_guess(), estimate() (+21 more)

### Community 25 - "cli_reference.py"
Cohesion: 0.35
Nodes (6): _flag(), render(), _row(), _subcommands(), _table(), _walk()

### Community 26 - "Evaluating category sorting"
Cohesion: 0.20
Nodes (11): Packaging per OS and license collection, Evaluating category sorting, Baselines: majority, name, folder, rules, Growing a real test set (import-ratings, eval sample), Label provenance (folder-rule, documented, synthetic, listened, rated), Metrics: accuracy with bootstrap CI, coverage, acc|decided, macro-F1, Offering patches upstream, Elektroid elektroid-cli (GPLv3) (+3 more)

### Community 27 - "content.js"
Cohesion: 0.18
Nodes (9): changelog, credits, devices, docs, faq, features, pitch, REPO (+1 more)

### Community 28 - "Device session 1 checklist"
Cohesion: 0.20
Nodes (7): Elektron Digitakt II, How plan decides (upload, delete candidates, keep-used, keep-protected), Organize -> export -> backup -> plan -> sync workflow, Device session 1 checklist, +Drive listing capture, scripts/ legacy one-off scripts, Supported devices table

### Community 29 - "digitakt_2_50.yaml"
Cohesion: 0.25
Nodes (7): extends, status, value, id, name, paths, files_per_folder

### Community 30 - "digitakt_2_50_3.yaml"
Cohesion: 0.25
Nodes (7): extends, status, value, id, name, paths, folder_depth

### Community 31 - "digitakt_2_50_4.yaml"
Cohesion: 0.25
Nodes (7): extends, status, value, id, name, paths, folder_depth

### Community 32 - "generic_folder_3.yaml"
Cohesion: 0.25
Nodes (7): extends, status, value, id, name, paths, folder_depth

### Community 33 - "generic_folder_4.yaml"
Cohesion: 0.25
Nodes (7): extends, status, value, id, name, paths, folder_depth

### Community 34 - "fourier.py"
Cohesion: 0.07
Nodes (17): data_args(), main(), cmd_organize_patches(), cut_loops(), file_peak_db(), _full_scale(), peak_db(), _samples() (+9 more)

### Community 35 - "Patch 0009 section folders (CATEGORY_SECTIONS)"
Cohesion: 0.50
Nodes (5): Profile extends: chain and value/status fields, Patch 0004 adaptive folders (FOLDER_ADAPTIVE, folder_depth 3), Patch 0009 section folders (CATEGORY_SECTIONS), Fourier patch series 0001-0009, Bundled device profiles (digitakt_2_50, _3, _4, generic_folder_3/_4)

### Community 37 - "pytest"
Cohesion: 0.13
Nodes (6): test_an_elektroid_cli_left_running_keeps_the_device_lock(), test_bad_setting_inside_a_section_is_an_error(), test_device_lock_is_exclusive(), test_fmt_bytes_uses_binary_units_like_elektroid(), test_parse_human_size(), test_unknown_setting_is_an_error()

### Community 38 - "main.rs"
Cohesion: 0.07
Nodes (27): a_crash_with_no_events_is_an_error_with_stderr(), a_failed_command_keeps_its_event_stream(), cancel(), cli(), device_info(), device_listing(), each_line_is_handed_over_before_the_command_ends(), library_ls() (+19 more)

### Community 39 - "test_ingest_identify.py"
Cohesion: 0.09
Nodes (22): artist_names(), best_acoustid_match(), _discogs_search(), fingerprint(), identify(), norm(), primary_artist(), release_matches() (+14 more)

### Community 42 - "util.py"
Cohesion: 0.10
Nodes (14): Guard, join(), norm(), _done(), run_sync(), SyncStopped, AppendLog, estimate_seconds() (+6 more)

### Community 47 - "test_ingest.py"
Cohesion: 0.10
Nodes (19): cli(), _run(), FakeTools, noop_report(), source(), stem(), test_a_crash_after_filing_but_before_saving_is_not_filed_twice(), test_a_crash_keeps_finished_stages_and_a_rerun_resumes() (+11 more)

### Community 48 - "os"
Cohesion: 0.12
Nodes (13): main(), ls(), main(), parse_size(), main(), tree(), ls_names(), main() (+5 more)

### Community 49 - "device/+page.svelte"
Cohesion: 0.10
Nodes (21): Cell, driveMap(), FolderBar, folderCategory(), ListingSummary, Mark, marksFrom(), parseDrive() (+13 more)

### Community 50 - "pathlib"
Cohesion: 0.13
Nodes (10): category_of(), main(), named(), why_out_ids(), _rx(), schema_types(), test_events_ts_matches_the_schema(), test_recorded_fixtures_match_the_schema() (+2 more)

### Community 51 - "labels.py"
Cohesion: 0.14
Nodes (15): folder(), _folder_category(), majority(), name(), named(), _parts(), rules(), words() (+7 more)

### Community 52 - "app/package.json"
Cohesion: 0.11
Nodes (25): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, svelte@^5.0.0, svelte-check@^4.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, @sveltejs/vite-plugin-svelte@^5.0.0, tailwindcss@^4.0.0 (+17 more)

### Community 53 - "library/+page.svelte"
Cohesion: 0.10
Nodes (23): Where things are, SampleRow, Band, Filters, filterSamples(), Folder, folderTree(), icicle() (+15 more)

### Community 54 - "library.py"
Cohesion: 0.14
Nodes (11): category_of(), Changes, _check_paths(), _check_root(), _connect_ro(), index(), load_ratings(), root() (+3 more)

### Community 55 - "plan/+page.svelte"
Cohesion: 0.11
Nodes (17): PlanRow, $lib/fixtures/plan.jsonl?raw, Action, Band, FLOWS, flows(), formatDuration(), parsePlan() (+9 more)

### Community 56 - "split.py"
Cohesion: 0.16
Nodes (7): separate(), demucs_command(), local_device(), split(), _split_local(), _split_modal(), to_wav()

### Community 57 - "test_ingest_split.py"
Cohesion: 0.13
Nodes (13): detected(), run_ok(), run(), test_detection_fills_in_missing_tags(), test_disagreeing_tempo_keeps_tag_and_starts_grid_on_a_tick_that_fits_it(), test_local_device_prefers_a_gpu(), test_local_split_runs_demucs_on_the_local_device_and_moves_stems_in(), test_no_tempo_without_tags_or_beats() (+5 more)

### Community 58 - "tauri.conf.json"
Cohesion: 0.11
Nodes (18): app, security, windows, withGlobalTauri, build, beforeBuildCommand, beforeDevCommand, devUrl (+10 more)

### Community 59 - "sidecar.ts"
Cohesion: 0.14
Nodes (12): CliEvent, ErrorEvent, Channel, CliRun, inDesktopApp(), readPeaks(), runCli(), stopCli() (+4 more)

### Community 60 - "read_csv"
Cohesion: 0.17
Nodes (8): cmd_device_listing(), watch_for_stop(), collect(), Listed, load(), write(), read_csv(), write_csv()

### Community 61 - "volca.py"
Cohesion: 0.20
Nodes (10): collect_files(), find_volca(), parse_slot_ls(), Plan, plan_uploads(), Slot, Upload, volca_bytes() (+2 more)

### Community 63 - "events.ts"
Cohesion: 0.14
Nodes (13): Event, IngestRow, ListingRow, ResultEvent, StartEvent, StorageRow, ToolRow, WarnEvent (+5 more)

### Community 64 - "test_volca.py"
Cohesion: 0.24
Nodes (10): run(), slots(), test_plan_fills_empty_slots_in_order_and_skips_names_already_there(), test_plan_flags_a_same_named_slot_of_another_size(), test_plan_needs_wavs(), test_plan_refuses_what_wont_fit(), test_plan_rejects_names_the_volca_would_show_twice(), test_upload_end_to_end() (+2 more)

### Community 65 - "style/+page.svelte"
Cohesion: 0.21
Nodes (8): categories, Category, { peaks, category, height = 64 }, fakePeaks(), rows, surfaces, theme, typeScale

### Community 66 - "Storage"
Cohesion: 0.23
Nodes (4): Storage, parse_df(), VolcaSample2, test_df_storage_sizes()

### Community 67 - "sync/+page.svelte"
Cohesion: 0.22
Nodes (8): ProgressEvent, $lib/fixtures/sync.jsonl?raw, formatSize(), parseSync(), SyncSummary, counts, { progress: p, summary, error }, state

### Community 68 - "compilerOptions"
Cohesion: 0.22
Nodes (8): compilerOptions, allowJs, checkJs, forceConsistentCasingInFileNames, skipLibCheck, strict, extends, include

### Community 69 - "collections"
Cohesion: 0.42
Nodes (3): main(), walk_render(), why_reasons()

### Community 70 - "sample-shepherd: handoff to the project coordinator"
Cohesion: 0.22
Nodes (8): Facts learned about the Digitakt II (OS 1.15), Layout on disk: don't break it, Live operation (as of 2026-11-06, about 21:30): don't interfere, Rules from Jules (standing), sample-shepherd: handoff to the project coordinator, Suggested first steps, The goal: make it general and shareable, What exists today

### Community 71 - "export.ts"
Cohesion: 0.29
Nodes (5): IssueRow, CheckSummary, parseCheck(), $lib/fixtures/export-check.jsonl?raw, { issues, summary }

### Community 72 - "digitakt_2_50_5.yaml"
Cohesion: 0.25
Nodes (7): extends, status, value, id, name, paths, folder_depth

### Community 73 - "generic_folder_5.yaml"
Cohesion: 0.25
Nodes (7): extends, status, value, id, name, paths, folder_depth

### Community 74 - "Ingesting purchased tracks"
Cohesion: 0.25
Nodes (8): Getting the loops onto the Digitakt, Hint files, Ingesting purchased tracks, Limits, Running it, Setup, Stopping and resuming, What you get

### Community 75 - "scripts"
Cohesion: 0.29
Nodes (7): scripts, build, check, dev, preview, tauri, test

### Community 76 - "default.json"
Cohesion: 0.33
Nodes (5): description, identifier, permissions, $schema, windows

### Community 79 - "DeviceInfo"
Cohesion: 0.50
Nodes (3): DeviceInfo, parse_ld(), test_ld()

### Community 80 - "README.md"
Cohesion: 0.50
Nodes (3): Desktop app, Run it, The desktop window (Tauri)

### Community 82 - "style.spec.ts"
Cohesion: 0.67
Nodes (3): contrast(), luminance(), sections

## Knowledge Gaps
- **42 isolated node(s):** `PATH`, `sample-shepherd-app`, `$lib/fixtures/device-listing.jsonl?raw`, `$lib/fixtures/device-info.jsonl?raw`, `$lib/fixtures/export-check.jsonl?raw` (+37 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 603 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Documentation index` connect `sample-shepherd README` to `Working notes: Digitakt II library build`, `README.md`, `Desktop app plan`, `Roadmap`, `CLAUDE.md repo rules`, `Device session 1 checklist`?**
  _High betweenness centrality (0.162) - this node is a cross-community bridge._
- **What connects `PATH`, `sample-shepherd-app`, `$lib/fixtures/device-listing.jsonl?raw` to the rest of the system?**
  _42 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `drive_match.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13793103448275862 - nodes in this community are weakly interconnected._
- **Why does `Working notes: Digitakt II library build` connect `Working notes: Digitakt II library build` to `drive_match.py`, `collections`, `os`, `sample-shepherd README`, `Device session 1 checklist`?**
  _High betweenness centrality (0.159) - this node is a cross-community bridge._
- **Should `make_plan` be split into smaller, more focused modules?**
  _Cohesion score 0.11746031746031746 - nodes in this community are weakly interconnected._
- **Why does `Desktop app` connect `README.md` to `library/+page.svelte`?**
  _High betweenness centrality (0.153) - this node is a cross-community bridge._
- **Should `Working notes: Digitakt II library build` be split into smaller, more focused modules?**
  _Cohesion score 0.052214452214452214 - nodes in this community are weakly interconnected._