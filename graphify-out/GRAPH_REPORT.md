# Graph Report - sample-shepherd  (2026-12-27)

## Corpus Check
- 191 files · ~134,469 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 44 file(s) not represented in the graph (top: .patch 19, .jsonl 10, (none) 6)

## Summary
- 2023 nodes · 4239 edges · 121 communities (92 shown, 29 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 225 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `34106cec`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- drive_match.py
- plan.py
- Working notes: Digitakt II library build
- build_parser
- pytest
- config.py
- test_kits.py
- BUDGETS
- site/package.json
- test_eval.py
- Config
- test_cli_fake_device.py
- util.py
- elektron.py
- test_stems_layout.py
- Device session 1 checklist
- Device
- Desktop app plan
- Roadmap
- test_json_events.py
- ElektronDevice
- CLAUDE.md repo rules
- test_library_index.py
- sample-shepherd README
- pipeline.py
- cli_reference.py
- Evaluating category sorting
- content.js
- Events
- digitakt_2_50.yaml
- digitakt_2_50_3.yaml
- digitakt_2_50_4.yaml
- generic_folder_3.yaml
- generic_folder_4.yaml
- DeviceError
- json
- Working notes: Digitakt II library build
- test_song_kits.py
- main.rs
- test_ingest_identify.py
- test_tags.py
- install-graphify.sh
- run_sync
- Claude graphify instructions (.claude/CLAUDE.md)
- +layout.js
- Landing Page Favicon (framed orange square)
- sample-shepherd
- test_ingest.py
- util.py
- export/+page.svelte
- stems_layout.py
- test_projects.py
- app/package.json
- library/+page.svelte
- library.py
- plan/+page.svelte
- subprocess
- baselines.py
- tauri.conf.json
- sidecar.ts
- write_csv
- sample-shepherd: handoff to the project coordinator
- @playwright/test
- setup/+page.svelte
- volca.py
- style/+page.svelte
- Storage
- sync/+page.svelte
- compilerOptions
- re
- device/+page.svelte
- kits.py
- digitakt_2_50_5.yaml
- generic_folder_5.yaml
- Ingesting purchased tracks
- scripts
- default.json
- report.py
- library.ts
- style.spec.ts
- song_kits.py
- site/src/routes/+layout.svelte
- pathlib
- ssr
- sample-shepherd-app
- run.py
- organize/+page.svelte
- test_legacy_scripts.py
- fourier.py
- make_plan
- settings/+page.svelte
- manifest.py
- metrics.py
- cli.py
- sample-shepherd
- events.py
- conftest.py
- Find a sample in the Library
- Plan a sync with the Plan screen
- UserError
- Check a render with Export check
- Sort the library with Organize
- site/src/routes/+page.svelte
- watch_for_stop
- allowBuilds
- organize/tags.py
- world
- Patch 0009 section folders (CATEGORY_SECTIONS)
- Cancel is cooperative
- renames

## God Nodes (most connected - your core abstractions)
1. `make_wav()` - 80 edges
2. `build_parser()` - 40 edges
3. `make_plan()` - 38 edges
4. `_out()` - 33 edges
5. `run_sync()` - 30 edges
6. `ElektronDevice` - 29 edges
7. `DeviceError` - 28 edges
8. `Working notes: Digitakt II library build` - 28 edges
9. `cmd_export_song_kits()` - 27 edges
10. `UserError` - 24 edges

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

## Communities (121 total, 29 thin omitted)

### Community 0 - "drive_match.py"
Cohesion: 0.15
Nodes (16): main(), DriveFile, load_drive(), load_sources(), Match, Matcher, _md5(), new_paths() (+8 more)

### Community 1 - "plan.py"
Cohesion: 0.12
Nodes (19): cmd_plan(), cmd_plan_edit(), _emit_plan_rows(), export_files(), join(), load_plan(), load_replace(), _old_name() (+11 more)

### Community 2 - "Working notes: Digitakt II library build"
Cohesion: 0.05
Nodes (47): Phase 0 report: setup and inspection, CLAP model (laion/clap-htsat-unfused), Device path locks set at publish v1 / render --release, Fourier Samples (pinned 131ee62), Phase 1 test subset (480 files, 4 packs), Source library: Samples/sample packs (44,396 audio files), Samples/Sounds folder (undecided source), Phase 1 report: test run on 4 packs (+39 more)

### Community 3 - "build_parser"
Cohesion: 0.22
Nodes (15): cmd_device_info(), cmd_device_listing(), progress(), cmd_device_ls(), cmd_device_rmdir_empty(), cmd_projects_backup(), cmd_projects_ls(), cmd_sync() (+7 more)

### Community 4 - "pytest"
Cohesion: 0.11
Nodes (15): load_used(), UsedSample, read_csv(), test_bad_setting_inside_a_section_is_an_error(), test_fmt_bytes_uses_binary_units_like_elektroid(), test_parse_human_size(), test_unknown_setting_is_an_error(), test_fingerprint_runs_fpcalc() (+7 more)

### Community 5 - "config.py"
Cohesion: 0.19
Nodes (10): _check_keys(), example_config(), find_config_file(), _hint(), Ingest, _ingest(), load(), _path() (+2 more)

### Community 6 - "test_kits.py"
Cohesion: 0.27
Nodes (4): _setup(), test_cli_dry_run_writes_nothing_and_a_run_copies_named_choices(), test_kits_take_one_shots_of_each_role_from_the_genres_packs_spread_over_packs(), test_out_inside_the_render_is_refused_and_untagged_index_is_explained()

### Community 7 - "BUDGETS"
Cohesion: 0.06
Nodes (34): advanced, BUDGETS, DIR_CAPS, FOLDER_ADAPTIVE, FOLDER_MIN_FILES, FOLDER_TARGET_FILES, GROUP_MIN_FOLDERS, LOOP_TEMPO_LEAD (+26 more)

### Community 8 - "site/package.json"
Cohesion: 0.10
Nodes (25): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, svelte@^5.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, @sveltejs/vite-plugin-svelte@^5.0.0, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+17 more)

### Community 9 - "test_eval.py"
Cohesion: 0.10
Nodes (17): manifest(), run(), _run(), test_baselines(), test_cli_eval_predictions_json_and_dry_run(), test_cli_import_ratings(), test_cli_sample_refuses_overwrite(), test_csv_predictions_and_abstain() (+9 more)

### Community 10 - "Config"
Cohesion: 0.25
Nodes (4): Config, _fake_run(), test_check_fourier_wants_search_json(), test_fourier_search_reads_a_json_line_per_hit_and_explains_an_old_fourier()

### Community 11 - "test_cli_fake_device.py"
Cohesion: 0.11
Nodes (10): calls(), test_a_path_another_sample_took_gets_that_sample_and_the_old_file_moves_on(), test_export_check_cli(), test_full_flow(), test_interrupted_backup_is_redone(), test_listing_backup_and_used_only_read_the_device(), test_plan_expands_home_in_export_and_used(), test_read_only_device_commands_dry_run_without_contacting_it() (+2 more)

### Community 12 - "util.py"
Cohesion: 0.36
Nodes (3): wav_info(), WavInfo, test_wav_info()

### Community 13 - "elektron.py"
Cohesion: 0.12
Nodes (15): DeviceInfo, parse_info(), parse_ld(), parse_project_ls(), parse_sample_ls(), _subprocess_runner(), parse_human_size(), test_a_folder_listing_line_that_does_not_parse_stops_the_empty_folder_removal() (+7 more)

### Community 14 - "test_stems_layout.py"
Cohesion: 0.14
Nodes (18): _crowd(), _loop(), _search(), test_brightness_is_higher_for_a_buzzier_wave(), test_clap_paths_that_never_match_the_library_are_an_error_not_a_silent_other(), test_clap_sorts_by_how_far_a_loop_stands_out_and_only_when_one_kind_clearly_wins(), test_drum_loops_default_to_breaks(), test_loops_skips_slice_copies_and_reports_missing() (+10 more)

### Community 15 - "Device session 1 checklist"
Cohesion: 0.20
Nodes (7): Elektron Digitakt II, How plan decides (upload, delete candidates, keep-used, keep-protected), Organize -> export -> backup -> plan -> sync workflow, Device session 1 checklist, +Drive listing capture, scripts/ legacy one-off scripts, Supported devices table

### Community 16 - "Device"
Cohesion: 0.07
Nodes (6): Device, Entry, get_backend(), ProjectSlot, remove_if_empty(), test_only_no_such_file_means_the_folder_is_not_there()

### Community 17 - "Desktop app plan"
Cohesion: 0.13
Nodes (17): Daily work log, Daily Project Work: Sample Shepherd task, Open questions for Jules (design, bundling Fourier, Developer ID, Windows, license, Node/Rust tooling), PR #16 Add library index, Desktop app, Run it, The desktop window (Tauri), --json event stream (start/row/progress/result/error) (+9 more)

### Community 18 - "Roadmap"
Cohesion: 0.14
Nodes (16): Before a release, Build and check, Publish, Releasing to PyPI, Roadmap, Desktop app (desktop-app-plan.md), Landing page (site/, not deployed), TUI or web page for reviewing plans (+8 more)

### Community 19 - "test_json_events.py"
Cohesion: 0.05
Nodes (15): _master(), run_json(), _run(), test_a_crash_still_ends_the_stream_with_an_error(), test_device_listing_stops_between_folders_when_asked(), test_export_check_streams_every_issue(), test_ingest_dry_run_sends_a_row_per_file(), test_library_index_reports_progress_for_each_file_it_reads() (+7 more)

### Community 21 - "CLAUDE.md repo rules"
Cohesion: 0.15
Nodes (4): CLAUDE.md repo rules, Adding a device family, Device interface (sample_shepherd.sync.device.Device), App testing plan

### Community 22 - "test_library_index.py"
Cohesion: 0.22
Nodes (11): rows(), snapshot(), test_a_stopped_index_keeps_what_it_read_and_the_next_run_finishes(), test_cli_library_index_dry_run_writes_nothing(), test_ctrl_c_keeps_what_was_read_and_a_stop_drops_files_that_are_gone(), test_index_fills_ratings_from_fourier_ratings_json(), test_index_reads_the_master_and_updates_incrementally(), test_index_refuses_a_db_inside_the_master_or_another_masters_db() (+3 more)

### Community 23 - "sample-shepherd README"
Cohesion: 0.25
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

### Community 34 - "DeviceError"
Cohesion: 0.11
Nodes (6): DeviceError, DropOnce, FlakyDevice, MemoryDevice, RenamingDevice, SilentMoveDevice

### Community 35 - "json"
Cohesion: 0.20
Nodes (7): main(), walk_render(), why_reasons(), category_of(), main(), named(), why_out_ids()

### Community 36 - "Working notes: Digitakt II library build"
Cohesion: 0.25
Nodes (5): Working notes: Digitakt II library build, digitakt_2_50_4 render (patch 0009, four levels), Phase 3: device sync, ~/sample-work layout, sample:ls cksum vs manifest Hash (hex vs decimal)

### Community 37 - "test_song_kits.py"
Cohesion: 0.13
Nodes (15): _cli_setup(), _render(), _sound(), test_a_kick_hit_keeps_its_tail_but_not_the_drums_after_it(), test_a_sound_like_many_hits_beats_one_like_a_single_hit_and_stems_keep_to_their_roles(), test_cli_checks_fourier_before_splitting_any_song(), test_cli_dry_run_touches_nothing_and_a_run_writes_one_artist_kit(), stems_for() (+7 more)

### Community 38 - "main.rs"
Cohesion: 0.06
Nodes (42): a_crash_with_no_events_is_an_error_with_stderr(), a_failed_command_keeps_its_event_stream(), a_second_run_does_not_clear_the_first_ones_stop(), audio(), cancel(), cli(), config_show(), device_info() (+34 more)

### Community 39 - "test_ingest_identify.py"
Cohesion: 0.09
Nodes (21): artist_names(), best_acoustid_match(), _discogs_search(), fingerprint(), identify(), norm(), primary_artist(), release_matches() (+13 more)

### Community 40 - "test_tags.py"
Cohesion: 0.20
Nodes (5): make_master(), test_bad_genres_files_are_errors(), test_genres_need_a_master(), test_index_tags_a_master_and_ls_filters_by_tag(), test_reindexing_without_genres_keeps_genre_tags_and_a_misspelled_pack_is_warned()

### Community 42 - "run_sync"
Cohesion: 0.12
Nodes (9): device_form(), Guard, norm(), _renames(), _set_aside(), _done(), run_sync(), SyncStopped (+1 more)

### Community 47 - "test_ingest.py"
Cohesion: 0.09
Nodes (19): cli(), _run(), FakeTools, noop_report(), source(), stem(), test_a_crash_after_filing_but_before_saving_is_not_filed_twice(), test_a_crash_keeps_finished_stages_and_a_rerun_resumes() (+11 more)

### Community 48 - "util.py"
Cohesion: 0.11
Nodes (13): check_render(), default_name_limit(), Issue, bundled_dir(), find(), list_profiles(), Profile, resolve() (+5 more)

### Community 49 - "export/+page.svelte"
Cohesion: 0.17
Nodes (10): IssueRow, CheckSummary, parseCheck(), $lib/fixtures/export-check.jsonl?raw, check(), checking, { issues, summary }, profile (+2 more)

### Community 50 - "stems_layout.py"
Cohesion: 0.08
Nodes (23): cmd_export_stems_layout(), best(), brightness(), check_paths(), ffmpeg_convert(), fourier_text_search(), _index(), kinds() (+15 more)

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
Cohesion: 0.08
Nodes (21): category_of(), Changes, _check_paths(), _check_root(), _connect_ro(), _eta(), index(), load_ratings() (+13 more)

### Community 55 - "plan/+page.svelte"
Cohesion: 0.09
Nodes (22): PlanRow, $lib/fixtures/plan.jsonl?raw, Action, Band, FLOWS, flows(), formatDuration(), latestPlan (+14 more)

### Community 56 - "subprocess"
Cohesion: 0.07
Nodes (22): separate(), demucs_command(), local_device(), _run(), split(), _split_local(), _split_modal(), to_wav() (+14 more)

### Community 57 - "baselines.py"
Cohesion: 0.35
Nodes (8): folder(), _folder_category(), majority(), name(), named(), _parts(), rules(), words()

### Community 58 - "tauri.conf.json"
Cohesion: 0.11
Nodes (18): app, security, windows, withGlobalTauri, build, beforeBuildCommand, beforeDevCommand, devUrl (+10 more)

### Community 59 - "sidecar.ts"
Cohesion: 0.10
Nodes (17): CliEvent, choose(), error, { value = $bindable(), what, extensions }, canPick(), Channel, CliRun, OpenOptions (+9 more)

### Community 60 - "write_csv"
Cohesion: 0.40
Nodes (3): collect(), load(), write()

### Community 61 - "sample-shepherd: handoff to the project coordinator"
Cohesion: 0.22
Nodes (8): Facts learned about the Digitakt II (OS 1.15), Layout on disk: don't break it, Live operation (as of 2026-11-06, about 21:30): don't interfere, Rules from Jules (standing), sample-shepherd: handoff to the project coordinator, Suggested first steps, The goal: make it general and shareable, What exists today

### Community 63 - "setup/+page.svelte"
Cohesion: 0.29
Nodes (6): ToolRow, { data }, events, finished, missing, tools

### Community 64 - "volca.py"
Cohesion: 0.12
Nodes (20): collect_files(), find_volca(), parse_slot_ls(), Plan, plan_uploads(), Slot, Upload, volca_bytes() (+12 more)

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

### Community 69 - "re"
Cohesion: 0.12
Nodes (9): _rx(), schema_types(), test_events_ts_matches_the_schema(), test_recorded_fixtures_match_the_schema(), ts_fields(), test_readme_repo_links_point_to_existing_files(), test_site_repo_links_point_to_existing_files(), test_skill_commands_parse() (+1 more)

### Community 70 - "device/+page.svelte"
Cohesion: 0.09
Nodes (21): Cell, driveMap(), FolderBar, folderCategory(), ListingSummary, Mark, marksFrom(), parseListing() (+13 more)

### Community 71 - "kits.py"
Cohesion: 0.10
Nodes (16): genres_of(), _middle_cut(), _order(), Pick, pick(), render_samples(), Sample, write() (+8 more)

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

### Community 79 - "report.py"
Cohesion: 0.10
Nodes (16): bundled_labels(), Label, labels_from_ratings(), load_labels(), merge(), path_key(), relative_to_root(), write_labels() (+8 more)

### Community 80 - "library.ts"
Cohesion: 0.15
Nodes (15): Where things are, parseDrive(), parseEvents(), SampleRow, Band, Filters, filterSamples(), Folder (+7 more)

### Community 82 - "style.spec.ts"
Cohesion: 0.67
Nodes (3): contrast(), luminance(), sections

### Community 83 - "song_kits.py"
Cohesion: 0.10
Nodes (20): _channels(), cut_hits(), _env_db(), essentia_onsets(), good_kick(), good_kicks(), ok(), kick_cut() (+12 more)

### Community 86 - "pathlib"
Cohesion: 0.16
Nodes (9): main(), ls(), main(), parse_size(), main(), tree(), ls_names(), main() (+1 more)

### Community 91 - "run.py"
Cohesion: 0.13
Nodes (13): cmd_export_kits(), cmd_export_song_kits(), cmd_ingest(), report(), cmd_volca_ls(), cmd_volca_upload(), _inside(), _volca() (+5 more)

### Community 92 - "organize/+page.svelte"
Cohesion: 0.11
Nodes (19): buildRun, startBuild(), stopBuild(), ChangeRow, LogEvent, WarnEvent, $lib/fixtures/organize-diff.jsonl?raw, DiffSummary (+11 more)

### Community 94 - "fourier.py"
Cohesion: 0.15
Nodes (18): cmd_organize_doctor(), cmd_organize_install(), cmd_organize_patches(), cmd_tools(), _tool_version(), check_fourier(), search(), search() (+10 more)

### Community 95 - "make_plan"
Cohesion: 0.13
Nodes (30): Listed, make_plan(), make_wav(), by_action(), render(), tagged(), test_a_file_an_earlier_sync_set_aside_is_moved_on_not_uploaded_again(), test_a_name_twice_in_the_export_is_never_a_rename_target() (+22 more)

### Community 96 - "settings/+page.svelte"
Cohesion: 0.19
Nodes (11): ResultEvent, applyTheme(), savedTheme(), Theme, { children }, config, { data }, paths (+3 more)

### Community 98 - "manifest.py"
Cohesion: 0.28
Nodes (4): cmd_organize_diff(), Change, diff(), load()

### Community 99 - "metrics.py"
Cohesion: 0.19
Nodes (4): bootstrap_ci(), ClassStats, evaluate(), Result

### Community 100 - "cli.py"
Cohesion: 0.15
Nodes (14): cmd_eval_categories(), cmd_eval_sample(), cmd_library_index(), cmd_library_ls(), _err(), _fail(), _labels_path(), _library_tags() (+6 more)

### Community 101 - "sample-shepherd"
Cohesion: 0.29
Nodes (6): Device notes, For programs, Rules, sample-shepherd, Setup, The flow

### Community 104 - "conftest.py"
Cohesion: 0.47
Nodes (3): fake_device(), no_retry_sleep(), private_lock_dir()

### Community 105 - "Find a sample in the Library"
Cohesion: 0.40
Nodes (5): Find a sample in the Library, Hear and inspect a sample, Index the library first, Narrow the list, Notes

### Community 106 - "Plan a sync with the Plan screen"
Cohesion: 0.40
Nodes (5): Make a plan, Notes, Plan a sync with the Plan screen, Read the plan, Turn rows off

### Community 109 - "UserError"
Cohesion: 0.17
Nodes (12): build_parser(), cmd_config_init(), cmd_config_show(), cmd_eval_import(), cmd_export_check(), cmd_export_profiles(), cmd_export_render(), cmd_organize_build() (+4 more)

### Community 110 - "Check a render with Export check"
Cohesion: 0.50
Nodes (4): Check a render, Check a render with Export check, Notes, Read the result

### Community 111 - "Sort the library with Organize"
Cohesion: 0.50
Nodes (4): Build the master, Notes, See what a build changed, Sort the library with Organize

### Community 117 - "organize/tags.py"
Cohesion: 0.14
Nodes (7): data_args(), main(), from_manifest(), Genres, load_genres(), packs(), _sound_words()

### Community 118 - "world"
Cohesion: 0.29
Nodes (4): add_slot(), run(), _run(), world()

### Community 119 - "Patch 0009 section folders (CATEGORY_SECTIONS)"
Cohesion: 0.50
Nodes (5): Profile extends: chain and value/status fields, Patch 0004 adaptive folders (FOLDER_ADAPTIVE, folder_depth 3), Patch 0009 section folders (CATEGORY_SECTIONS), Fourier patch series 0001-0009, Bundled device profiles (digitakt_2_50, _3, _4, generic_folder_3/_4)

## Knowledge Gaps
- **43 isolated node(s):** `PATH`, `sample-shepherd`, `$lib/fixtures/export-check.jsonl?raw`, `$lib/fixtures/plan.jsonl?raw`, `$lib/fixtures/device-info.jsonl?raw` (+38 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 801 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Documentation index` connect `sample-shepherd README` to `Working notes: Digitakt II library build`, `Working notes: Digitakt II library build`, `Device session 1 checklist`, `Desktop app plan`, `Roadmap`, `CLAUDE.md repo rules`?**
  _High betweenness centrality (0.205) - this node is a cross-community bridge._
- **What connects `PATH`, `sample-shepherd`, `$lib/fixtures/export-check.jsonl?raw` to the rest of the system?**
  _43 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `plan.py` be split into smaller, more focused modules?**
  _Cohesion score 0.125 - nodes in this community are weakly interconnected._
- **Why does `Desktop app` connect `Desktop app plan` to `library.ts`?**
  _High betweenness centrality (0.189) - this node is a cross-community bridge._
- **Should `Working notes: Digitakt II library build` be split into smaller, more focused modules?**
  _Cohesion score 0.052600818234950324 - nodes in this community are weakly interconnected._
- **Why does `Where things are` connect `library.ts` to `Desktop app plan`?**
  _High betweenness centrality (0.188) - this node is a cross-community bridge._
- **Should `pytest` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._