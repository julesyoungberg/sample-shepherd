# Graph Report - ss-song-kits  (2026-12-23)

## Corpus Check
- 178 files · ~116,342 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 41 file(s) not represented in the graph (top: .patch 15, .jsonl 10, (none) 7)

## Summary
- 1780 nodes · 3593 edges · 108 communities (87 shown, 21 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 200 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `08df686b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- json
- plan.py
- Working notes: Digitakt II library build
- build_parser
- Label
- projects.py
- pathlib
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
- Documentation index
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
- elektroid-cli
- Patch 0009 section folders (CATEGORY_SECTIONS)
- test_legacy_scripts.py
- test_song_kits.py
- main.rs
- test_ingest_identify.py
- test_song_kits.py
- install-graphify.sh
- run_sync
- Claude graphify instructions (.claude/CLAUDE.md)
- +layout.js
- Landing Page Favicon (framed orange square)
- sample-shepherd
- test_ingest.py
- subprocess
- events.ts
- pathlib
- cmd_export_song_kits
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
- ref_lib
- test_volca.py
- style/+page.svelte
- Storage
- sync/+page.svelte
- compilerOptions
- os
- library.ts
- _out
- digitakt_2_50_5.yaml
- generic_folder_5.yaml
- Ingesting purchased tracks
- scripts
- default.json
- kits.py
- README.md
- style.spec.ts
- song_kits.py
- Result
- site/src/routes/+layout.svelte
- cmd_library_index
- ssr
- sample-shepherd-app
- cli.py
- runCli
- profiles.py
- fourier.py
- make_plan
- settings/+page.svelte
- plan.ts
- test_app_event_types.py
- DeviceError
- StopRequested
- sample-shepherd
- peaks.rs
- DeviceInfo
- @sveltejs/vite-plugin-svelte@^5.0.0

## God Nodes (most connected - your core abstractions)
1. `make_wav()` - 60 edges
2. `build_parser()` - 38 edges
3. `_out()` - 31 edges
4. `Working notes: Digitakt II library build` - 28 edges
5. `ElektronDevice` - 25 edges
6. `run_sync()` - 25 edges
7. `UserError` - 22 edges
8. `read_csv()` - 22 edges
9. `fmt_bytes()` - 21 edges
10. `Device` - 21 edges

## Surprising Connections (you probably didn't know these)
- `SAMPLE_SHEPHERD_LOCK_DIR per-device lock folder` --conceptually_related_to--> `device_lock()`  [INFERRED]
  docs/cli/configuration.md → src/sample_shepherd/util.py
- `Sync safety: per-device lock, --yes gate on rm/rmdir` --conceptually_related_to--> `device_lock()`  [INFERRED]
  docs/research-fourier-elektroid.md → src/sample_shepherd/util.py
- `Device interface (sample_shepherd.sync.device.Device)` --references--> `Device`  [EXTRACTED]
  docs/adding-a-device.md → src/sample_shepherd/sync/device.py
- `Safety invariants in the code` --references--> `device_lock()`  [EXTRACTED]
  CLAUDE.md → src/sample_shepherd/util.py
- `Adding a device family` --references--> `get_backend()`  [EXTRACTED]
  docs/adding-a-device.md → src/sample_shepherd/sync/device.py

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

## Communities (108 total, 21 thin omitted)

### Community 0 - "json"
Cohesion: 0.15
Nodes (16): main(), DriveFile, load_drive(), load_sources(), Match, Matcher, _md5(), new_paths() (+8 more)

### Community 1 - "plan.py"
Cohesion: 0.16
Nodes (16): cmd_plan(), cmd_plan_edit(), _emit_plan_rows(), export_files(), load_plan(), load_replace(), ordered(), PlanError (+8 more)

### Community 2 - "Working notes: Digitakt II library build"
Cohesion: 0.05
Nodes (52): Phase 0 report: setup and inspection, CLAP model (laion/clap-htsat-unfused), Device path locks set at publish v1 / render --release, Fourier Samples (pinned 131ee62), Phase 1 test subset (480 files, 4 packs), Source library: Samples/sample packs (44,396 audio files), Samples/Sounds folder (undecided source), Phase 1 report: test run on 4 packs (+44 more)

### Community 3 - "build_parser"
Cohesion: 0.13
Nodes (17): build_parser(), cmd_config_init(), cmd_config_show(), cmd_eval_categories(), cmd_eval_import(), cmd_eval_sample(), cmd_export_check(), cmd_export_profiles() (+9 more)

### Community 4 - "Label"
Cohesion: 0.13
Nodes (15): folder(), _folder_category(), majority(), name(), named(), _parts(), rules(), words() (+7 more)

### Community 5 - "projects.py"
Cohesion: 0.21
Nodes (8): completeness(), device_path(), _get(), hash_hex(), load_used(), read_manifest(), slot_folder(), used_samples()

### Community 6 - "pathlib"
Cohesion: 0.09
Nodes (13): path_key(), load_predictions(), json_mode(), schema_path(), check_render(), default_name_limit(), Issue, wav_info() (+5 more)

### Community 7 - "BUDGETS"
Cohesion: 0.07
Nodes (29): advanced, BUDGETS, DIR_CAPS, FOLDER_ADAPTIVE, FOLDER_MIN_FILES, FOLDER_TARGET_FILES, GROUP_MIN_FOLDERS, MAX_PER_FAMILY (+21 more)

### Community 8 - "site/package.json"
Cohesion: 0.10
Nodes (25): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, svelte@^5.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, @sveltejs/vite-plugin-svelte@^5.0.0, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+17 more)

### Community 9 - "test_eval.py"
Cohesion: 0.12
Nodes (15): manifest(), test_baselines(), test_cli_eval_predictions_json_and_dry_run(), test_cli_import_ratings(), test_cli_sample_refuses_overwrite(), test_csv_predictions_and_abstain(), test_evaluate_rejects_mismatched_lengths(), test_load_labels_checks() (+7 more)

### Community 10 - "main"
Cohesion: 0.12
Nodes (8): main(), Events, test_missing_elektroid_is_a_clear_error(), run(), _run(), run_json(), _run(), test_a_crash_still_ends_the_stream_with_an_error()

### Community 11 - "conftest.py"
Cohesion: 0.09
Nodes (15): add_slot(), fake_device(), make_project(), no_retry_sleep(), private_lock_dir(), test_bad_setting_inside_a_section_is_an_error(), test_fmt_bytes_uses_binary_units_like_elektroid(), test_parse_human_size() (+7 more)

### Community 12 - "config.py"
Cohesion: 0.09
Nodes (16): _check_keys(), Config, example_config(), find_config_file(), _hint(), Ingest, _ingest(), load() (+8 more)

### Community 13 - "elektron.py"
Cohesion: 0.19
Nodes (11): ProjectSlot, parse_info(), parse_project_ls(), parse_sample_ls(), parse_human_size(), test_info_filesystems(), test_project_ls_fixed_columns(), test_project_ls_older_elektroid_format() (+3 more)

### Community 14 - "test_cli_fake_device.py"
Cohesion: 0.10
Nodes (12): read_csv(), calls(), run(), _run(), test_export_check_cli(), test_full_flow(), test_interrupted_backup_is_redone(), test_listing_backup_and_used_only_read_the_device() (+4 more)

### Community 15 - "MemoryDevice"
Cohesion: 0.13
Nodes (6): FlakyDevice, MemoryDevice, RecordingDevice, test_a_stop_request_ends_the_sync_between_files_and_a_rerun_resumes(), test_hand_edited_deletes_are_rechecked(), test_ls_error_is_a_failure_not_a_missing_folder()

### Community 16 - "Device"
Cohesion: 0.10
Nodes (3): Device, Entry, get_backend()

### Community 17 - "Desktop app plan"
Cohesion: 0.17
Nodes (14): Daily work log, Daily Project Work: Sample Shepherd task, Open questions for Jules (design, bundling Fourier, Developer ID, Windows, license, Node/Rust tooling), PR #16 Add library index, --json event stream (start/row/progress/result/error), library index command, plan-edit command, Desktop app plan (+6 more)

### Community 18 - "Roadmap"
Cohesion: 0.14
Nodes (16): Before a release, Build and check, Publish, Releasing to PyPI, Roadmap, Desktop app (desktop-app-plan.md), Landing page (site/, not deployed), TUI or web page for reviewing plans (+8 more)

### Community 19 - "test_json_events.py"
Cohesion: 0.06
Nodes (12): _master(), test_device_listing_stops_between_folders_when_asked(), test_export_check_streams_every_issue(), test_ingest_dry_run_sends_a_row_per_file(), test_library_index_reports_progress_for_each_file_it_reads(), test_library_ls_streams_each_indexed_sample(), test_organize_build_stops_fourier_like_ctrl_c_when_asked(), test_organize_diff_refuses_a_file_that_is_not_a_manifest() (+4 more)

### Community 21 - "CLAUDE.md repo rules"
Cohesion: 0.15
Nodes (4): CLAUDE.md repo rules, Adding a device family, Device interface (sample_shepherd.sync.device.Device), App testing plan

### Community 22 - "make_wav"
Cohesion: 0.21
Nodes (15): make_wav(), test_a_home_relative_render_folder_is_checked(), rows(), snapshot(), test_a_stopped_index_keeps_what_it_read_and_the_next_run_finishes(), test_cli_library_index_dry_run_writes_nothing(), test_ctrl_c_keeps_what_was_read_and_a_stop_drops_files_that_are_gone(), test_index_fills_ratings_from_fourier_ratings_json() (+7 more)

### Community 23 - "Documentation index"
Cohesion: 0.23
Nodes (16): Adding a device profile, Commands guide, Stopping a sync via {"type":"stop"} on stdin, Exit codes (0,1,2,3,130), Resumable sync via plan log CSV, Configuration guide, SAMPLE_SHEPHERD_LOCK_DIR per-device lock folder, Config file lookup order (+8 more)

### Community 24 - "pipeline.py"
Cohesion: 0.12
Nodes (17): duration_guess(), estimate(), file_track(), fmt_bpm(), folder_name(), _free_folder(), genre(), ingest_one() (+9 more)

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

### Community 34 - "elektroid-cli"
Cohesion: 0.14
Nodes (5): cut_loops(), file_peak_db(), _full_scale(), peak_db(), _samples()

### Community 35 - "Patch 0009 section folders (CATEGORY_SECTIONS)"
Cohesion: 0.50
Nodes (5): Profile extends: chain and value/status fields, Patch 0004 adaptive folders (FOLDER_ADAPTIVE, folder_depth 3), Patch 0009 section folders (CATEGORY_SECTIONS), Fourier patch series 0001-0009, Bundled device profiles (digitakt_2_50, _3, _4, generic_folder_3/_4)

### Community 37 - "test_song_kits.py"
Cohesion: 0.16
Nodes (6): _fake_run(), _render(), test_cli_dry_run_touches_nothing_and_a_run_writes_one_artist_kit(), stems_for(), test_each_slot_takes_the_closest_sounds_of_its_role(), test_fourier_search_reads_a_json_line_per_hit_and_explains_an_old_fourier()

### Community 38 - "main.rs"
Cohesion: 0.07
Nodes (35): a_crash_with_no_events_is_an_error_with_stderr(), a_failed_command_keeps_its_event_stream(), a_second_run_does_not_clear_the_first_ones_stop(), audio(), cancel(), cli(), config_show(), device_info() (+27 more)

### Community 39 - "test_ingest_identify.py"
Cohesion: 0.05
Nodes (33): analyze(), combine(), _essentia_detect(), _first_fitting_tick(), format_key(), same_tempo(), artist_names(), best_acoustid_match() (+25 more)

### Community 40 - "test_song_kits.py"
Cohesion: 0.10
Nodes (9): _setup(), test_cli_dry_run_writes_nothing_and_a_run_copies_named_choices(), test_kits_take_one_shots_of_each_role_from_the_genres_packs_spread_over_packs(), test_out_inside_the_render_is_refused_and_untagged_index_is_explained(), make_master(), test_bad_genres_files_are_errors(), test_genres_need_a_master(), test_index_tags_a_master_and_ls_filters_by_tag() (+1 more)

### Community 42 - "run_sync"
Cohesion: 0.13
Nodes (8): Guard, norm(), used_rows(), UsedSample, _done(), run_sync(), SyncStopped, AppendLog

### Community 47 - "test_ingest.py"
Cohesion: 0.10
Nodes (19): cli(), _run(), FakeTools, noop_report(), source(), stem(), test_a_crash_after_filing_but_before_saving_is_not_filed_twice(), test_a_crash_keeps_finished_stages_and_a_rerun_resumes() (+11 more)

### Community 48 - "subprocess"
Cohesion: 0.29
Nodes (7): ls(), main(), parse_size(), ls_names(), main(), run(), _run()

### Community 49 - "events.ts"
Cohesion: 0.09
Nodes (28): Cell, FolderBar, ListingSummary, Mark, parseDrive(), parseListing(), ChangeRow, ErrorEvent (+20 more)

### Community 50 - "pathlib"
Cohesion: 0.13
Nodes (9): category_of(), main(), named(), why_out_ids(), _rx(), test_readme_repo_links_point_to_existing_files(), test_site_repo_links_point_to_existing_files(), test_skill_commands_parse() (+1 more)

### Community 51 - "cmd_export_song_kits"
Cohesion: 0.18
Nodes (7): cmd_export_kits(), cmd_export_song_kits(), cmd_library_ls(), fourier_search(), find_sources(), samples(), matches()

### Community 52 - "app/package.json"
Cohesion: 0.10
Nodes (26): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, @playwright/test@1.63.0, svelte@^5.0.0, svelte-check@^4.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, tailwindcss@^4.0.0 (+18 more)

### Community 53 - "library/+page.svelte"
Cohesion: 0.07
Nodes (28): inDesktopApp(), readAudio(), categoryOptions, { data }, filters, folders, indexError, indexing (+20 more)

### Community 54 - "library.py"
Cohesion: 0.14
Nodes (11): category_of(), Changes, _check_paths(), _check_root(), _connect_ro(), _eta(), index(), load_ratings() (+3 more)

### Community 55 - "plan/+page.svelte"
Cohesion: 0.15
Nodes (10): action, drawn, editError, editing, exportDir, making, { rows, summary }, run (+2 more)

### Community 56 - "split.py"
Cohesion: 0.16
Nodes (7): separate(), demucs_command(), local_device(), split(), _split_local(), _split_modal(), to_wav()

### Community 57 - "test_ingest_split.py"
Cohesion: 0.14
Nodes (14): detected(), run_ok(), run(), test_detection_fills_in_missing_tags(), test_disagreeing_tempo_keeps_tag_and_starts_grid_on_a_tick_that_fits_it(), test_estimate_uses_the_local_device_speed(), test_local_device_prefers_a_gpu(), test_local_split_runs_demucs_on_the_local_device_and_moves_stems_in() (+6 more)

### Community 58 - "tauri.conf.json"
Cohesion: 0.11
Nodes (18): app, security, windows, withGlobalTauri, build, beforeBuildCommand, beforeDevCommand, devUrl (+10 more)

### Community 59 - "sidecar.ts"
Cohesion: 0.18
Nodes (11): CliEvent, choose(), error, { value = $bindable(), what, extensions }, canPick(), Channel, CliRun, OpenOptions (+3 more)

### Community 60 - "read_csv"
Cohesion: 0.48
Nodes (4): collect(), Listed, load(), write()

### Community 61 - "volca.py"
Cohesion: 0.20
Nodes (7): collect_files(), find_volca(), parse_slot_ls(), Slot, volca_bytes(), volca_name(), test_slot_ls_matches_elektroid_format()

### Community 63 - "ref_lib"
Cohesion: 0.07
Nodes (20): check(), checking, { issues, summary }, profile, render, run, { children }, categories (+12 more)

### Community 64 - "test_volca.py"
Cohesion: 0.22
Nodes (13): Plan, plan_uploads(), Upload, run(), slots(), test_plan_fills_empty_slots_in_order_and_skips_names_already_there(), test_plan_flags_a_same_named_slot_of_another_size(), test_plan_needs_wavs() (+5 more)

### Community 65 - "style/+page.svelte"
Cohesion: 0.29
Nodes (5): fakePeaks(), rows, surfaces, theme, typeScale

### Community 66 - "Storage"
Cohesion: 0.23
Nodes (4): Storage, parse_df(), VolcaSample2, test_df_storage_sizes()

### Community 67 - "sync/+page.svelte"
Cohesion: 0.10
Nodes (18): planDeletes(), bars, data, drive, killed, progress, { rows, summary }, stopping (+10 more)

### Community 68 - "compilerOptions"
Cohesion: 0.20
Nodes (9): compilerOptions, allowJs, checkJs, forceConsistentCasingInFileNames, skipLibCheck, strict, extends, include (+1 more)

### Community 69 - "os"
Cohesion: 0.16
Nodes (6): main(), walk_render(), why_reasons(), main(), main(), tree()

### Community 70 - "library.ts"
Cohesion: 0.11
Nodes (17): categories, Category, folderCategory(), ResultEvent, SampleRow, Band, Filters, filterSamples() (+9 more)

### Community 71 - "_out"
Cohesion: 0.21
Nodes (15): cmd_device_info(), cmd_device_listing(), cmd_device_ls(), cmd_projects_backup(), cmd_projects_ls(), cmd_sync(), cmd_volca_ls(), _device() (+7 more)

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

### Community 79 - "kits.py"
Cohesion: 0.18
Nodes (9): genres_of(), _order(), Pick, pick(), render_samples(), Sample, write(), pick() (+1 more)

### Community 80 - "README.md"
Cohesion: 0.40
Nodes (4): Desktop app, Run it, The desktop window (Tauri), Where things are

### Community 82 - "style.spec.ts"
Cohesion: 0.67
Nodes (3): contrast(), luminance(), sections

### Community 83 - "song_kits.py"
Cohesion: 0.11
Nodes (7): data_args(), main(), cut_hits(), essentia_onsets(), sources(), stems_for(), sha256()

### Community 84 - "Result"
Cohesion: 0.11
Nodes (11): bootstrap_ci(), ClassStats, evaluate(), Result, align(), by_provenance(), _f(), format_report() (+3 more)

### Community 86 - "cmd_library_index"
Cohesion: 0.18
Nodes (8): progress(), cmd_library_index(), cmd_organize_diff(), _err(), _library_tags(), Change, diff(), load()

### Community 91 - "cli.py"
Cohesion: 0.20
Nodes (9): cmd_tools(), cmd_volca_upload(), _fail(), load_config(), _run(), _tool_version(), _volca(), estimate_seconds() (+1 more)

### Community 92 - "runCli"
Cohesion: 0.21
Nodes (11): buildRun, startBuild(), stopBuild(), parseBuild(), parsePlan(), runCli(), stopCli(), stopSync() (+3 more)

### Community 93 - "profiles.py"
Cohesion: 0.29
Nodes (6): bundled_dir(), find(), list_profiles(), Profile, resolve(), _value()

### Community 94 - "fourier.py"
Cohesion: 0.18
Nodes (14): cmd_organize_doctor(), cmd_organize_install(), cmd_organize_patches(), search(), command(), _ctrl_c_on_stop(), env_for(), install_steps() (+6 more)

### Community 95 - "make_plan"
Cohesion: 0.26
Nodes (12): join(), make_plan(), by_action(), render(), test_case_only_twins_on_the_device_are_both_deletable(), test_deletes_need_a_usage_list(), test_dest_prefix(), test_prune_never_deletes_used_or_outside() (+4 more)

### Community 96 - "settings/+page.svelte"
Cohesion: 0.18
Nodes (8): applyTheme(), Theme, config, { data }, paths, pick(), shortcuts, theme

### Community 97 - "plan.ts"
Cohesion: 0.20
Nodes (7): PlanRow, Action, Band, FLOWS, flows(), latestPlan, PlanSummary

### Community 98 - "test_app_event_types.py"
Cohesion: 0.27
Nodes (4): schema_types(), test_events_ts_matches_the_schema(), test_recorded_fixtures_match_the_schema(), ts_fields()

### Community 100 - "StopRequested"
Cohesion: 0.22
Nodes (5): cmd_ingest(), report(), _inside(), watch_for_stop(), fmt_duration()

### Community 101 - "sample-shepherd"
Cohesion: 0.29
Nodes (6): Device notes, For programs, Rules, sample-shepherd, Setup, The flow

### Community 102 - "peaks.rs"
Cohesion: 0.50
Nodes (7): peaks(), anything_else_is_an_error_not_a_flat_line(), each_channel_gets_its_loudest_sample_per_bucket(), peaks(), reads_24_bit_and_float_samples(), wav(), wav_peaks()

### Community 104 - "DeviceInfo"
Cohesion: 0.50
Nodes (3): DeviceInfo, parse_ld(), test_ld()

## Knowledge Gaps
- **39 isolated node(s):** `PATH`, `sample-shepherd`, `./.svelte-kit/tsconfig.json`, `sample-shepherd-app`, `Daily Project Work: Sample Shepherd task` (+34 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 711 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Documentation index` connect `Documentation index` to `Working notes: Digitakt II library build`, `README.md`, `Desktop app plan`, `Roadmap`, `CLAUDE.md repo rules`, `Device session 1 checklist`?**
  _High betweenness centrality (0.217) - this node is a cross-community bridge._
- **What connects `PATH`, `sample-shepherd`, `./.svelte-kit/tsconfig.json` to the rest of the system?**
  _39 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Working notes: Digitakt II library build` be split into smaller, more focused modules?**
  _Cohesion score 0.05110809588421529 - nodes in this community are weakly interconnected._
- **Why does `Where things are` connect `README.md` to `library.ts`?**
  _High betweenness centrality (0.184) - this node is a cross-community bridge._
- **Should `build_parser` be split into smaller, more focused modules?**
  _Cohesion score 0.13438735177865613 - nodes in this community are weakly interconnected._
- **Should `Label` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
- **Should `pathlib` be split into smaller, more focused modules?**
  _Cohesion score 0.09206349206349207 - nodes in this community are weakly interconnected._