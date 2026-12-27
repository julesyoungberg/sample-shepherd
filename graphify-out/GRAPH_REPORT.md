# Graph Report - sample-shepherd  (2026-12-27)

## Corpus Check
- 191 files · ~129,579 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 41 file(s) not represented in the graph (top: .patch 16, .jsonl 10, (none) 6)

## Summary
- 1952 nodes · 4075 edges · 117 communities (92 shown, 25 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 217 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b32da11e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- drive_match.py
- PlanRow
- Working notes: Digitakt II library build
- build_parser
- baselines.py
- projects.py
- check.py
- BUDGETS
- site/package.json
- test_eval.py
- test_config_and_lock.py
- test_cli_fake_device.py
- config.py
- elektron.py
- test_stems_layout.py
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
- Phase 2b plan: keep more files, three folder levels
- digitakt_2_50.yaml
- digitakt_2_50_3.yaml
- digitakt_2_50_4.yaml
- generic_folder_3.yaml
- generic_folder_4.yaml
- test_sync_guards.py
- main
- test_legacy_scripts.py
- test_song_kits.py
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
- time
- export/+page.svelte
- stems_layout.py
- test_projects.py
- app/package.json
- library/+page.svelte
- library.py
- plan/+page.svelte
- split.py
- test_kits.py
- tauri.conf.json
- sidecar.ts
- util.py
- sample-shepherd: handoff to the project coordinator
- @playwright/test
- setup/+page.svelte
- volca.py
- style/+page.svelte
- Storage
- sync/+page.svelte
- compilerOptions
- pathlib
- device/+page.svelte
- cmd_plan
- digitakt_2_50_5.yaml
- generic_folder_5.yaml
- Ingesting purchased tracks
- scripts
- default.json
- DeviceInfo
- library.ts
- style.spec.ts
- song_kits.py
- report.py
- site/src/routes/+layout.svelte
- @tailwindcss/vite@^4.0.0
- ssr
- sample-shepherd-app
- cmd_export_song_kits
- organize/+page.svelte
- conftest.py
- fourier.py
- make_plan
- settings/+page.svelte
- json
- cmd_volca_upload
- report.py
- cli.py
- sample-shepherd
- add_slot
- Find a sample in the Library
- Plan a sync with the Plan screen
- cmd_export_stems_layout
- Check a render with Export check
- Sort the library with Organize
- site/src/routes/+page.svelte
- _fake_run
- allowBuilds
- renames

## God Nodes (most connected - your core abstractions)
1. `make_wav()` - 76 edges
2. `build_parser()` - 39 edges
3. `make_plan()` - 35 edges
4. `_out()` - 32 edges
5. `run_sync()` - 30 edges
6. `Working notes: Digitakt II library build` - 28 edges
7. `cmd_export_song_kits()` - 26 edges
8. `ElektronDevice` - 26 edges
9. `DeviceError` - 25 edges
10. `UserError` - 23 edges

## Surprising Connections (you probably didn't know these)
- `SAMPLE_SHEPHERD_LOCK_DIR per-device lock folder` --conceptually_related_to--> `device_lock()`  [INFERRED]
  docs/cli/configuration.md → src/sample_shepherd/util.py
- `Sync safety: per-device lock, --yes gate on rm/rmdir` --conceptually_related_to--> `device_lock()`  [INFERRED]
  docs/research-fourier-elektroid.md → src/sample_shepherd/util.py
- `Device interface (sample_shepherd.sync.device.Device)` --references--> `Device`  [EXTRACTED]
  docs/adding-a-device.md → src/sample_shepherd/sync/device.py
- `Safety invariants in the code` --references--> `device_lock()`  [EXTRACTED]
  CLAUDE.md → src/sample_shepherd/util.py
- `Back up every project first; never test by restoring` --semantically_similar_to--> `Safety first rules`  [INFERRED] [semantically similar]
  docs/device-session-1-checklist.md → README.md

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

## Communities (117 total, 25 thin omitted)

### Community 0 - "drive_match.py"
Cohesion: 0.15
Nodes (16): main(), DriveFile, load_drive(), load_sources(), Match, Matcher, _md5(), new_paths() (+8 more)

### Community 1 - "PlanRow"
Cohesion: 0.21
Nodes (8): export_files(), ordered(), PlanError, PlanRow, set_excluded(), write_plan(), test_edit_can_only_turn_off_or_back_on_what_plan_chose(), test_exclude_and_include_rows_by_id()

### Community 2 - "Working notes: Digitakt II library build"
Cohesion: 0.08
Nodes (29): Phase 0 report: setup and inspection, CLAP model (laion/clap-htsat-unfused), Device path locks set at publish v1 / render --release, Fourier Samples (pinned 131ee62), Phase 1 test subset (480 files, 4 packs), Source library: Samples/sample packs (44,396 audio files), Samples/Sounds folder (undecided source), Phase 1 report: test run on 4 packs (+21 more)

### Community 3 - "build_parser"
Cohesion: 0.17
Nodes (19): build_parser(), cmd_config_show(), cmd_device_info(), cmd_device_listing(), cmd_device_ls(), cmd_eval_import(), cmd_export_kits(), cmd_ingest() (+11 more)

### Community 4 - "baselines.py"
Cohesion: 0.24
Nodes (9): folder(), _folder_category(), majority(), name(), named(), _parts(), rules(), _rx() (+1 more)

### Community 5 - "projects.py"
Cohesion: 0.18
Nodes (9): completeness(), device_path(), _get(), hash_hex(), read_manifest(), sha256(), slot_folder(), used_rows() (+1 more)

### Community 6 - "check.py"
Cohesion: 0.10
Nodes (16): check_render(), default_name_limit(), Issue, bundled_dir(), find(), list_profiles(), Profile, resolve() (+8 more)

### Community 7 - "BUDGETS"
Cohesion: 0.07
Nodes (29): advanced, BUDGETS, DIR_CAPS, FOLDER_ADAPTIVE, FOLDER_MIN_FILES, FOLDER_TARGET_FILES, GROUP_MIN_FOLDERS, MAX_PER_FAMILY (+21 more)

### Community 8 - "site/package.json"
Cohesion: 0.10
Nodes (25): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, svelte@^5.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, @sveltejs/vite-plugin-svelte@^5.0.0, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+17 more)

### Community 9 - "test_eval.py"
Cohesion: 0.12
Nodes (15): manifest(), test_baselines(), test_cli_eval_predictions_json_and_dry_run(), test_cli_import_ratings(), test_cli_sample_refuses_overwrite(), test_csv_predictions_and_abstain(), test_evaluate_rejects_mismatched_lengths(), test_load_labels_checks() (+7 more)

### Community 10 - "test_config_and_lock.py"
Cohesion: 0.20
Nodes (3): test_bad_setting_inside_a_section_is_an_error(), test_fmt_bytes_uses_binary_units_like_elektroid(), test_unknown_setting_is_an_error()

### Community 11 - "test_cli_fake_device.py"
Cohesion: 0.12
Nodes (10): calls(), test_a_path_another_sample_took_gets_that_sample_and_the_old_file_moves_on(), test_export_check_cli(), test_full_flow(), test_interrupted_backup_is_redone(), test_listing_backup_and_used_only_read_the_device(), test_plan_expands_home_in_export_and_used(), test_read_only_device_commands_dry_run_without_contacting_it() (+2 more)

### Community 12 - "config.py"
Cohesion: 0.07
Nodes (18): data_args(), main(), _check_keys(), Config, example_config(), find_config_file(), _hint(), Ingest (+10 more)

### Community 13 - "elektron.py"
Cohesion: 0.14
Nodes (15): DeviceError, parse_info(), parse_ld(), parse_project_ls(), parse_sample_ls(), _subprocess_runner(), parse_human_size(), test_parse_human_size() (+7 more)

### Community 14 - "test_stems_layout.py"
Cohesion: 0.18
Nodes (14): _loop(), _search(), test_character_drops_role_and_bpm(), test_clap_paths_that_never_match_the_library_are_an_error_not_a_silent_other(), test_clap_sorts_other_and_drums_only_when_one_kind_clearly_wins(), test_drum_loops_default_to_breaks(), test_loops_skips_slice_copies_and_reports_missing(), test_no_bpm_folders_and_big_folders_split_by_character() (+6 more)

### Community 15 - "MemoryDevice"
Cohesion: 0.10
Nodes (3): Entry, FlakyDevice, MemoryDevice

### Community 16 - "Device"
Cohesion: 0.09
Nodes (5): Adding a device family, Device interface (sample_shepherd.sync.device.Device), Device, get_backend(), ProjectSlot

### Community 17 - "Desktop app plan"
Cohesion: 0.13
Nodes (17): Daily work log, Daily Project Work: Sample Shepherd task, Open questions for Jules (design, bundling Fourier, Developer ID, Windows, license, Node/Rust tooling), PR #16 Add library index, Desktop app, Run it, The desktop window (Tauri), --json event stream (start/row/progress/result/error) (+9 more)

### Community 18 - "Roadmap"
Cohesion: 0.14
Nodes (16): Before a release, Build and check, Publish, Releasing to PyPI, Roadmap, Desktop app (desktop-app-plan.md), Landing page (site/, not deployed), TUI or web page for reviewing plans (+8 more)

### Community 19 - "test_json_events.py"
Cohesion: 0.06
Nodes (12): _master(), test_device_listing_stops_between_folders_when_asked(), test_export_check_streams_every_issue(), test_ingest_dry_run_sends_a_row_per_file(), test_library_index_reports_progress_for_each_file_it_reads(), test_library_ls_streams_each_indexed_sample(), test_organize_build_stops_fourier_like_ctrl_c_when_asked(), test_organize_diff_refuses_a_file_that_is_not_a_manifest() (+4 more)

### Community 21 - "CLAUDE.md repo rules"
Cohesion: 0.10
Nodes (9): CLAUDE.md repo rules, Elektron Digitakt II, How plan decides (upload, delete candidates, keep-used, keep-protected), Organize -> export -> backup -> plan -> sync workflow, App testing plan, Device session 1 checklist, +Drive listing capture, scripts/ legacy one-off scripts (+1 more)

### Community 22 - "make_wav"
Cohesion: 0.14
Nodes (20): make_wav(), run_ok(), run(), test_local_split_runs_demucs_on_the_local_device_and_moves_stems_in(), test_split_fails_without_moving_anything_when_a_stem_is_missing(), rows(), snapshot(), test_a_stopped_index_keeps_what_it_read_and_the_next_run_finishes() (+12 more)

### Community 23 - "sample-shepherd README"
Cohesion: 0.16
Nodes (21): Adding a device profile, Profile extends: chain and value/status fields, Commands guide, Stopping a sync via {"type":"stop"} on stdin, Exit codes (0,1,2,3,130), Resumable sync via plan log CSV, Configuration guide, SAMPLE_SHEPHERD_LOCK_DIR per-device lock folder (+13 more)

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

### Community 28 - "Phase 2b plan: keep more files, three folder levels"
Cohesion: 0.12
Nodes (23): digitakt_2_50 device profile (files_per_folder 50), fourier review ratings (Keep/Drop/Misfiled), Phase 2 report: full build of sample packs, acapella as VOX word, Fourier verify gate (master.next held back on failure), libsndfile MP3 decoder SIGBUS on concurrent threads, config/overlay.yaml (MAX_PER_FAMILY, FOLDER_MAX, FOLDER_MIN_FILES), Upload order for device session 2 (drums first) (+15 more)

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

### Community 34 - "test_sync_guards.py"
Cohesion: 0.17
Nodes (10): DropOnce, RecordingDevice, RenamingDevice, SilentMoveDevice, test_a_failed_set_aside_stops_the_sync_so_a_rerun_finishes_the_swap(), test_a_move_to_another_folder_runs_and_the_first_move_is_checked_on_the_device(), test_a_stop_request_ends_the_sync_between_files_and_a_rerun_resumes(), test_hand_edited_deletes_are_rechecked() (+2 more)

### Community 35 - "main"
Cohesion: 0.13
Nodes (9): main(), Events, json_mode(), test_missing_elektroid_is_a_clear_error(), run(), _run(), run_json(), _run() (+1 more)

### Community 37 - "test_song_kits.py"
Cohesion: 0.18
Nodes (11): _cli_setup(), _render(), test_a_sound_like_many_hits_beats_one_like_a_single_hit_and_stems_keep_to_their_roles(), test_cli_checks_fourier_before_splitting_any_song(), test_cli_dry_run_touches_nothing_and_a_run_writes_one_artist_kit(), stems_for(), test_cli_refuses_a_song_cache_inside_a_library_or_stems_folder(), test_cli_says_why_when_no_match_is_in_the_render() (+3 more)

### Community 38 - "main.rs"
Cohesion: 0.06
Nodes (42): a_crash_with_no_events_is_an_error_with_stderr(), a_failed_command_keeps_its_event_stream(), a_second_run_does_not_clear_the_first_ones_stop(), audio(), cancel(), cli(), config_show(), device_info() (+34 more)

### Community 39 - "test_ingest_identify.py"
Cohesion: 0.09
Nodes (22): artist_names(), best_acoustid_match(), _discogs_search(), fingerprint(), identify(), norm(), primary_artist(), release_matches() (+14 more)

### Community 40 - "site/src/routes/+page.svelte"
Cohesion: 0.20
Nodes (5): make_master(), test_bad_genres_files_are_errors(), test_genres_need_a_master(), test_index_tags_a_master_and_ls_filters_by_tag(), test_reindexing_without_genres_keeps_genre_tags_and_a_misspelled_pack_is_warned()

### Community 42 - "util.py"
Cohesion: 0.12
Nodes (11): Guard, join(), norm(), _old_name(), _renames(), _set_aside(), UsedSample, _done() (+3 more)

### Community 47 - "test_ingest.py"
Cohesion: 0.06
Nodes (29): cli(), _run(), FakeTools, noop_report(), source(), detected(), test_detection_fills_in_missing_tags(), test_disagreeing_tempo_keeps_tag_and_starts_grid_on_a_tick_that_fits_it() (+21 more)

### Community 48 - "time"
Cohesion: 0.33
Nodes (6): ls(), main(), parse_size(), ls_names(), main(), run()

### Community 49 - "export/+page.svelte"
Cohesion: 0.17
Nodes (10): IssueRow, CheckSummary, parseCheck(), $lib/fixtures/export-check.jsonl?raw, check(), checking, { issues, summary }, profile (+2 more)

### Community 50 - "stems_layout.py"
Cohesion: 0.06
Nodes (22): _middle_cut(), best(), character(), ffmpeg_convert(), fourier_text_search(), _index(), kinds(), Loop (+14 more)

### Community 51 - "test_projects.py"
Cohesion: 0.17
Nodes (7): make_project(), test_entry_without_file_name(), test_missing_samples_list_with_samples_in_the_zip_is_an_error(), test_not_a_zip(), test_project_without_samples_uses_none(), test_read_manifest(), test_used_samples_across_projects()

### Community 52 - "app/package.json"
Cohesion: 0.10
Nodes (28): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, @playwright/test@1.63.0, svelte@^5.0.0, svelte-check@^4.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, @sveltejs/vite-plugin-svelte@^5.0.0 (+20 more)

### Community 53 - "library/+page.svelte"
Cohesion: 0.08
Nodes (28): inDesktopApp(), readAudio(), categoryOptions, { data }, filters, folders, indexError, indexing (+20 more)

### Community 54 - "library.py"
Cohesion: 0.16
Nodes (11): Changes, _check_paths(), _check_root(), _connect_ro(), _eta(), index(), load_ratings(), root() (+3 more)

### Community 55 - "plan/+page.svelte"
Cohesion: 0.09
Nodes (22): PlanRow, $lib/fixtures/plan.jsonl?raw, Action, Band, FLOWS, flows(), formatDuration(), latestPlan (+14 more)

### Community 56 - "split.py"
Cohesion: 0.15
Nodes (8): separate(), demucs_command(), local_device(), _run(), split(), _split_local(), _split_modal(), to_wav()

### Community 57 - "test_kits.py"
Cohesion: 0.21
Nodes (4): _setup(), test_cli_dry_run_writes_nothing_and_a_run_copies_named_choices(), test_kits_take_one_shots_of_each_role_from_the_genres_packs_spread_over_packs(), test_out_inside_the_render_is_refused_and_untagged_index_is_explained()

### Community 58 - "tauri.conf.json"
Cohesion: 0.11
Nodes (18): app, security, windows, withGlobalTauri, build, beforeBuildCommand, beforeDevCommand, devUrl (+10 more)

### Community 59 - "sidecar.ts"
Cohesion: 0.10
Nodes (17): CliEvent, choose(), error, { value = $bindable(), what, extensions }, canPick(), Channel, CliRun, OpenOptions (+9 more)

### Community 60 - "util.py"
Cohesion: 0.16
Nodes (10): cmd_projects_used(), collect(), load(), write(), device_lock(), DeviceBusy, read_csv(), write_csv() (+2 more)

### Community 61 - "sample-shepherd: handoff to the project coordinator"
Cohesion: 0.22
Nodes (8): Facts learned about the Digitakt II (OS 1.15), Layout on disk: don't break it, Live operation (as of 2026-11-06, about 21:30): don't interfere, Rules from Jules (standing), sample-shepherd: handoff to the project coordinator, Suggested first steps, The goal: make it general and shareable, What exists today

### Community 63 - "setup/+page.svelte"
Cohesion: 0.29
Nodes (6): ToolRow, { data }, events, finished, missing, tools

### Community 64 - "volca.py"
Cohesion: 0.12
Nodes (20): DeviceInfo, find_volca(), parse_slot_ls(), Plan, plan_uploads(), Slot, Upload, volca_bytes() (+12 more)

### Community 65 - "style/+page.svelte"
Cohesion: 0.21
Nodes (8): categories, Category, { peaks, category, height = 64 }, fakePeaks(), rows, surfaces, theme, typeScale

### Community 66 - "Storage"
Cohesion: 0.23
Nodes (4): Storage, parse_df(), VolcaSample2, test_df_storage_sizes()

### Community 67 - "sync/+page.svelte"
Cohesion: 0.13
Nodes (19): ErrorEvent, Event, IngestRow, ProgressEvent, StartEvent, parseSync(), SyncSummary, startSync() (+11 more)

### Community 68 - "compilerOptions"
Cohesion: 0.22
Nodes (8): compilerOptions, allowJs, checkJs, forceConsistentCasingInFileNames, skipLibCheck, strict, extends, include

### Community 69 - "pathlib"
Cohesion: 0.17
Nodes (6): main(), walk_render(), why_reasons(), main(), main(), tree()

### Community 70 - "device/+page.svelte"
Cohesion: 0.09
Nodes (21): Cell, driveMap(), FolderBar, folderCategory(), ListingSummary, Mark, marksFrom(), parseListing() (+13 more)

### Community 71 - "cmd_plan"
Cohesion: 0.17
Nodes (12): cmd_plan(), cmd_plan_edit(), cmd_sync(), _emit_plan_rows(), load_plan(), load_replace(), save_plan(), summarize() (+4 more)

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
Cohesion: 0.25
Nodes (8): scripts, build, check, dev, docs:screenshots, preview, tauri, test

### Community 76 - "default.json"
Cohesion: 0.33
Nodes (5): description, identifier, permissions, $schema, windows

### Community 79 - "DeviceInfo"
Cohesion: 0.18
Nodes (10): genres_of(), _order(), Pick, pick(), render_samples(), Sample, write(), pick() (+2 more)

### Community 80 - "library.ts"
Cohesion: 0.15
Nodes (15): Where things are, parseDrive(), parseEvents(), SampleRow, Band, Filters, filterSamples(), Folder (+7 more)

### Community 82 - "style.spec.ts"
Cohesion: 0.67
Nodes (3): contrast(), luminance(), sections

### Community 83 - "song_kits.py"
Cohesion: 0.14
Nodes (10): cut_hits(), essentia_onsets(), fill_scores(), _matches(), role_of(), scores(), sources(), stem_of() (+2 more)

### Community 84 - "report.py"
Cohesion: 0.14
Nodes (10): bundled_labels(), Label, labels_from_ratings(), load_labels(), merge(), path_key(), relative_to_root(), write_labels() (+2 more)

### Community 91 - "cmd_export_song_kits"
Cohesion: 0.15
Nodes (9): progress(), cmd_export_song_kits(), cmd_library_index(), cmd_organize_diff(), _err(), _inside(), _library_tags(), fourier_search() (+1 more)

### Community 92 - "organize/+page.svelte"
Cohesion: 0.11
Nodes (19): buildRun, startBuild(), stopBuild(), ChangeRow, LogEvent, WarnEvent, $lib/fixtures/organize-diff.jsonl?raw, DiffSummary (+11 more)

### Community 93 - "conftest.py"
Cohesion: 0.32
Nodes (3): fake_device(), no_retry_sleep(), private_lock_dir()

### Community 94 - "fourier.py"
Cohesion: 0.15
Nodes (18): cmd_organize_doctor(), cmd_organize_install(), cmd_organize_patches(), cmd_tools(), _tool_version(), check_fourier(), search(), search() (+10 more)

### Community 95 - "make_plan"
Cohesion: 0.24
Nodes (21): Listed, make_plan(), by_action(), test_a_file_an_earlier_sync_set_aside_is_moved_on_not_uploaded_again(), test_a_name_twice_in_the_export_is_never_a_rename_target(), test_a_path_that_now_holds_another_sample_is_set_aside_first(), test_a_sample_that_moved_folders_is_moved_and_one_outside_the_synced_folders_is_not(), test_a_sample_whose_name_gained_a_tag_is_renamed_not_uploaded_again() (+13 more)

### Community 96 - "settings/+page.svelte"
Cohesion: 0.19
Nodes (11): ResultEvent, applyTheme(), savedTheme(), Theme, { children }, config, { data }, paths (+3 more)

### Community 97 - "json"
Cohesion: 0.10
Nodes (12): category_of(), main(), named(), why_out_ids(), schema_types(), test_events_ts_matches_the_schema(), test_recorded_fixtures_match_the_schema(), ts_fields() (+4 more)

### Community 98 - "cmd_volca_upload"
Cohesion: 0.17
Nodes (4): cmd_volca_upload(), schema_path(), watch_for_stop(), collect_files()

### Community 99 - "report.py"
Cohesion: 0.11
Nodes (10): bootstrap_ci(), ClassStats, evaluate(), Result, by_provenance(), _f(), format_report(), results_json() (+2 more)

### Community 100 - "cli.py"
Cohesion: 0.14
Nodes (16): cmd_config_init(), cmd_eval_categories(), cmd_eval_sample(), cmd_export_check(), cmd_export_profiles(), cmd_export_render(), cmd_organize_build(), _fail() (+8 more)

### Community 101 - "sample-shepherd"
Cohesion: 0.29
Nodes (6): Device notes, For programs, Rules, sample-shepherd, Setup, The flow

### Community 102 - "add_slot"
Cohesion: 0.29
Nodes (4): add_slot(), run(), _run(), world()

### Community 105 - "Find a sample in the Library"
Cohesion: 0.40
Nodes (5): Find a sample in the Library, Hear and inspect a sample, Index the library first, Narrow the list, Notes

### Community 106 - "Plan a sync with the Plan screen"
Cohesion: 0.40
Nodes (5): Make a plan, Notes, Plan a sync with the Plan screen, Read the plan, Turn rows off

### Community 109 - "cmd_export_stems_layout"
Cohesion: 0.50
Nodes (3): cmd_export_stems_layout(), check_paths(), write()

### Community 110 - "Check a render with Export check"
Cohesion: 0.50
Nodes (4): Check a render, Check a render with Export check, Notes, Read the result

### Community 111 - "Sort the library with Organize"
Cohesion: 0.50
Nodes (4): Build the master, Notes, See what a build changed, Sort the library with Organize

### Community 113 - "_fake_run"
Cohesion: 0.50
Nodes (3): _fake_run(), test_check_fourier_wants_search_json(), test_fourier_search_reads_a_json_line_per_hit_and_explains_an_old_fourier()

## Knowledge Gaps
- **43 isolated node(s):** `PATH`, `sample-shepherd-app`, `$lib/fixtures/device-listing.jsonl?raw`, `$lib/fixtures/device-info.jsonl?raw`, `$lib/fixtures/export-check.jsonl?raw` (+38 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 767 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Documentation index` connect `sample-shepherd README` to `Working notes: Digitakt II library build`, `Device`, `Desktop app plan`, `Roadmap`, `CLAUDE.md repo rules`?**
  _High betweenness centrality (0.206) - this node is a cross-community bridge._
- **What connects `PATH`, `sample-shepherd-app`, `$lib/fixtures/device-listing.jsonl?raw` to the rest of the system?**
  _43 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Working notes: Digitakt II library build` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._
- **Why does `Working notes: Digitakt II library build` connect `Working notes: Digitakt II library build` to `drive_match.py`, `pathlib`, `CLAUDE.md repo rules`, `sample-shepherd README`, `Phase 2b plan: keep more files, three folder levels`?**
  _High betweenness centrality (0.187) - this node is a cross-community bridge._
- **Should `check.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10344827586206896 - nodes in this community are weakly interconnected._
- **Why does `Desktop app` connect `Desktop app plan` to `library.ts`?**
  _High betweenness centrality (0.183) - this node is a cross-community bridge._
- **Should `BUDGETS` be split into smaller, more focused modules?**
  _Cohesion score 0.06666666666666667 - nodes in this community are weakly interconnected._