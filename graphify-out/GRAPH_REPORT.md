# Graph Report - sample-shepherd  (2026-12-27)

## Corpus Check
- 182 files · ~126,166 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 41 file(s) not represented in the graph (top: .patch 16, .jsonl 10, (none) 6)

## Summary
- 1909 nodes · 3996 edges · 109 communities (84 shown, 25 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 216 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `aad6f1ab`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- drive_match.py
- make_plan
- Working notes: Digitakt II library build
- cli.py
- baselines.py
- projects.py
- check.py
- BUDGETS
- site/package.json
- test_eval.py
- test_config_and_lock.py
- conftest.py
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
- Device session 1 checklist
- digitakt_2_50.yaml
- digitakt_2_50_3.yaml
- digitakt_2_50_4.yaml
- generic_folder_3.yaml
- generic_folder_4.yaml
- Patch 0009 section folders (CATEGORY_SECTIONS)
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
- os
- device/+page.svelte
- re
- slicing.py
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
- setup/+page.svelte
- test_volca.py
- style/+page.svelte
- Storage
- sync/+page.svelte
- compilerOptions
- collections
- device/+page.svelte
- export.ts
- digitakt_2_50_5.yaml
- generic_folder_5.yaml
- Ingesting purchased tracks
- scripts
- default.json
- DeviceInfo
- README.md
- style.spec.ts
- song_kits.py
- report.py
- site/src/routes/+layout.svelte
- @tailwindcss/vite@^4.0.0
- ssr
- sample-shepherd-app
- cli.py
- organize/+page.svelte
- profiles.py
- fourier.py
- make_plan
- settings/+page.svelte
- folder_ratings.py
- os
- Result
- watch_for_stop
- sample-shepherd
- peaks.rs
- ClassStats
- @sveltejs/vite-plugin-svelte@^5.0.0
- Cancel is cooperative

## God Nodes (most connected - your core abstractions)
1. `make_wav()` - 75 edges
2. `build_parser()` - 39 edges
3. `make_plan()` - 33 edges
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

## Communities (109 total, 25 thin omitted)

### Community 0 - "drive_match.py"
Cohesion: 0.13
Nodes (16): main(), DriveFile, load_drive(), load_sources(), Match, Matcher, _md5(), new_paths() (+8 more)

### Community 1 - "make_plan"
Cohesion: 0.12
Nodes (18): cmd_plan(), cmd_plan_edit(), _emit_plan_rows(), renames(), export_files(), load_plan(), load_replace(), ordered() (+10 more)

### Community 2 - "Working notes: Digitakt II library build"
Cohesion: 0.05
Nodes (52): Phase 0 report: setup and inspection, CLAP model (laion/clap-htsat-unfused), Device path locks set at publish v1 / render --release, Fourier Samples (pinned 131ee62), Phase 1 test subset (480 files, 4 packs), Source library: Samples/sample packs (44,396 audio files), Samples/Sounds folder (undecided source), Phase 1 report: test run on 4 packs (+44 more)

### Community 3 - "cli.py"
Cohesion: 0.14
Nodes (22): build_parser(), cmd_config_init(), cmd_config_show(), cmd_eval_categories(), cmd_eval_import(), cmd_eval_sample(), cmd_export_check(), cmd_export_kits() (+14 more)

### Community 4 - "baselines.py"
Cohesion: 0.35
Nodes (8): folder(), _folder_category(), majority(), name(), named(), _parts(), rules(), words()

### Community 5 - "projects.py"
Cohesion: 0.19
Nodes (12): completeness(), device_path(), _get(), hash_hex(), load_used(), read_manifest(), slot_folder(), used_rows() (+4 more)

### Community 6 - "check.py"
Cohesion: 0.12
Nodes (10): check_render(), default_name_limit(), Issue, wav_info(), WavInfo, test_a_home_relative_render_folder_is_checked(), test_a_missing_render_folder_is_an_error(), test_check_render() (+2 more)

### Community 7 - "BUDGETS"
Cohesion: 0.07
Nodes (29): advanced, BUDGETS, DIR_CAPS, FOLDER_ADAPTIVE, FOLDER_MIN_FILES, FOLDER_TARGET_FILES, GROUP_MIN_FOLDERS, MAX_PER_FAMILY (+21 more)

### Community 8 - "site/package.json"
Cohesion: 0.10
Nodes (25): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, svelte@^5.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, @sveltejs/vite-plugin-svelte@^5.0.0, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+17 more)

### Community 9 - "test_eval.py"
Cohesion: 0.10
Nodes (17): manifest(), run(), _run(), test_baselines(), test_cli_eval_predictions_json_and_dry_run(), test_cli_import_ratings(), test_cli_sample_refuses_overwrite(), test_csv_predictions_and_abstain() (+9 more)

### Community 10 - "test_config_and_lock.py"
Cohesion: 0.12
Nodes (3): test_bad_setting_inside_a_section_is_an_error(), test_fmt_bytes_uses_binary_units_like_elektroid(), test_unknown_setting_is_an_error()

### Community 11 - "conftest.py"
Cohesion: 0.05
Nodes (25): Events, add_slot(), calls(), fake_device(), make_project(), no_retry_sleep(), private_lock_dir(), run() (+17 more)

### Community 12 - "config.py"
Cohesion: 0.07
Nodes (21): data_args(), main(), _check_keys(), Config, example_config(), find_config_file(), _hint(), Ingest (+13 more)

### Community 13 - "elektron.py"
Cohesion: 0.15
Nodes (14): parse_df(), parse_info(), parse_project_ls(), parse_sample_ls(), _subprocess_runner(), parse_human_size(), test_parse_human_size(), test_df_storage_sizes() (+6 more)

### Community 14 - "test_stems_layout.py"
Cohesion: 0.21
Nodes (11): _loop(), _search(), test_character_drops_role_and_bpm(), test_clap_sorts_other_and_drums_only_when_one_kind_clearly_wins(), test_drum_loops_default_to_breaks(), test_loops_skips_slice_copies_and_reports_missing(), test_no_bpm_folders_and_big_folders_split_by_character(), test_the_stem_decides_bass_vocals_guitar_and_piano_and_song_titles_never_do() (+3 more)

### Community 15 - "MemoryDevice"
Cohesion: 0.09
Nodes (12): DeviceError, DropOnce, FlakyDevice, MemoryDevice, RecordingDevice, RenamingDevice, SilentMoveDevice, test_a_failed_set_aside_stops_the_sync_so_a_rerun_finishes_the_swap() (+4 more)

### Community 16 - "Device"
Cohesion: 0.08
Nodes (3): Device interface (sample_shepherd.sync.device.Device), Device, Entry

### Community 17 - "Desktop app plan"
Cohesion: 0.17
Nodes (14): Daily work log, Daily Project Work: Sample Shepherd task, Open questions for Jules (design, bundling Fourier, Developer ID, Windows, license, Node/Rust tooling), PR #16 Add library index, --json event stream (start/row/progress/result/error), library index command, plan-edit command, Desktop app plan (+6 more)

### Community 18 - "Roadmap"
Cohesion: 0.14
Nodes (16): Before a release, Build and check, Publish, Releasing to PyPI, Roadmap, Desktop app (desktop-app-plan.md), Landing page (site/, not deployed), TUI or web page for reviewing plans (+8 more)

### Community 19 - "test_json_events.py"
Cohesion: 0.05
Nodes (15): _master(), run_json(), _run(), test_a_crash_still_ends_the_stream_with_an_error(), test_device_listing_stops_between_folders_when_asked(), test_export_check_streams_every_issue(), test_ingest_dry_run_sends_a_row_per_file(), test_library_index_reports_progress_for_each_file_it_reads() (+7 more)

### Community 21 - "CLAUDE.md repo rules"
Cohesion: 0.17
Nodes (3): CLAUDE.md repo rules, Adding a device family, App testing plan

### Community 22 - "make_wav"
Cohesion: 0.21
Nodes (14): make_wav(), rows(), snapshot(), test_a_stopped_index_keeps_what_it_read_and_the_next_run_finishes(), test_cli_library_index_dry_run_writes_nothing(), test_ctrl_c_keeps_what_was_read_and_a_stop_drops_files_that_are_gone(), test_index_fills_ratings_from_fourier_ratings_json(), test_index_reads_the_master_and_updates_incrementally() (+6 more)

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

### Community 35 - "Patch 0009 section folders (CATEGORY_SECTIONS)"
Cohesion: 0.50
Nodes (5): Profile extends: chain and value/status fields, Patch 0004 adaptive folders (FOLDER_ADAPTIVE, folder_depth 3), Patch 0009 section folders (CATEGORY_SECTIONS), Fourier patch series 0001-0009, Bundled device profiles (digitakt_2_50, _3, _4, generic_folder_3/_4)

### Community 37 - "test_song_kits.py"
Cohesion: 0.18
Nodes (11): _cli_setup(), _render(), test_a_sound_like_many_hits_beats_one_like_a_single_hit_and_stems_keep_to_their_roles(), test_cli_checks_fourier_before_splitting_any_song(), test_cli_dry_run_touches_nothing_and_a_run_writes_one_artist_kit(), stems_for(), test_cli_refuses_a_song_cache_inside_a_library_or_stems_folder(), test_cli_says_why_when_no_match_is_in_the_render() (+3 more)

### Community 38 - "main.rs"
Cohesion: 0.06
Nodes (35): a_crash_with_no_events_is_an_error_with_stderr(), a_failed_command_keeps_its_event_stream(), a_second_run_does_not_clear_the_first_ones_stop(), audio(), cancel(), cli(), config_show(), device_info() (+27 more)

### Community 39 - "test_ingest_identify.py"
Cohesion: 0.09
Nodes (22): artist_names(), best_acoustid_match(), _discogs_search(), fingerprint(), identify(), norm(), primary_artist(), release_matches() (+14 more)

### Community 40 - "site/src/routes/+page.svelte"
Cohesion: 0.13
Nodes (9): _setup(), test_cli_dry_run_writes_nothing_and_a_run_copies_named_choices(), test_kits_take_one_shots_of_each_role_from_the_genres_packs_spread_over_packs(), test_out_inside_the_render_is_refused_and_untagged_index_is_explained(), make_master(), test_bad_genres_files_are_errors(), test_genres_need_a_master(), test_index_tags_a_master_and_ls_filters_by_tag() (+1 more)

### Community 42 - "util.py"
Cohesion: 0.10
Nodes (12): Guard, join(), norm(), _renames(), _set_aside(), _done(), run_sync(), SyncStopped (+4 more)

### Community 47 - "test_ingest.py"
Cohesion: 0.09
Nodes (19): cli(), _run(), FakeTools, noop_report(), source(), stem(), test_a_crash_after_filing_but_before_saving_is_not_filed_twice(), test_a_crash_keeps_finished_stages_and_a_rerun_resumes() (+11 more)

### Community 48 - "os"
Cohesion: 0.16
Nodes (11): main(), ls(), main(), parse_size(), main(), tree(), ls_names(), main() (+3 more)

### Community 49 - "device/+page.svelte"
Cohesion: 0.14
Nodes (18): ChangeRow, CliEvent, ErrorEvent, Event, IngestRow, IssueRow, LogEvent, parseEvents() (+10 more)

### Community 50 - "re"
Cohesion: 0.06
Nodes (27): cmd_export_stems_layout(), _rx(), _middle_cut(), best(), character(), ffmpeg_convert(), fourier_text_search(), _index() (+19 more)

### Community 51 - "slicing.py"
Cohesion: 0.26
Nodes (5): cut_loops(), file_peak_db(), _full_scale(), peak_db(), _samples()

### Community 52 - "app/package.json"
Cohesion: 0.10
Nodes (26): devDependencies, @fontsource-variable/instrument-sans@^5.2.0, @playwright/test@1.63.0, svelte@^5.0.0, svelte-check@^4.0.0, @sveltejs/adapter-static@^3.0.0, @sveltejs/kit@^2.0.0, tailwindcss@^4.0.0 (+18 more)

### Community 53 - "library/+page.svelte"
Cohesion: 0.06
Nodes (37): SampleRow, Band, Filters, filterSamples(), Folder, folderTree(), formatSize(), hasTag() (+29 more)

### Community 54 - "library.py"
Cohesion: 0.16
Nodes (10): Changes, _check_paths(), _check_root(), _connect_ro(), index(), load_ratings(), root(), samples() (+2 more)

### Community 55 - "plan/+page.svelte"
Cohesion: 0.09
Nodes (22): PlanRow, $lib/fixtures/plan.jsonl?raw, Action, Band, FLOWS, flows(), formatDuration(), latestPlan (+14 more)

### Community 56 - "split.py"
Cohesion: 0.15
Nodes (7): separate(), demucs_command(), local_device(), split(), _split_local(), _split_modal(), to_wav()

### Community 57 - "test_ingest_split.py"
Cohesion: 0.12
Nodes (16): detected(), run_ok(), run(), test_detection_fills_in_missing_tags(), test_disagreeing_tempo_keeps_tag_and_starts_grid_on_a_tick_that_fits_it(), test_estimate_uses_the_local_device_speed(), test_local_device_prefers_a_gpu(), test_local_split_runs_demucs_on_the_local_device_and_moves_stems_in() (+8 more)

### Community 58 - "tauri.conf.json"
Cohesion: 0.11
Nodes (18): app, security, windows, withGlobalTauri, build, beforeBuildCommand, beforeDevCommand, devUrl (+10 more)

### Community 59 - "sidecar.ts"
Cohesion: 0.09
Nodes (21): $lib/fixtures/export-check.jsonl?raw, choose(), error, { value = $bindable(), what, extensions }, canPick(), Channel, CliRun, OpenOptions (+13 more)

### Community 60 - "read_csv"
Cohesion: 0.25
Nodes (3): collect(), load(), write()

### Community 61 - "volca.py"
Cohesion: 0.16
Nodes (9): DeviceInfo, parse_ld(), collect_files(), find_volca(), Plan, Upload, volca_bytes(), volca_name() (+1 more)

### Community 63 - "setup/+page.svelte"
Cohesion: 0.18
Nodes (6): { data }, events, finished, missing, tools, sections

### Community 64 - "test_volca.py"
Cohesion: 0.27
Nodes (11): plan_uploads(), run(), slots(), test_plan_fills_empty_slots_in_order_and_skips_names_already_there(), test_plan_flags_a_same_named_slot_of_another_size(), test_plan_needs_wavs(), test_plan_refuses_what_wont_fit(), test_plan_rejects_names_the_volca_would_show_twice() (+3 more)

### Community 65 - "style/+page.svelte"
Cohesion: 0.21
Nodes (8): categories, Category, { peaks, category, height = 64 }, fakePeaks(), rows, surfaces, theme, typeScale

### Community 66 - "Storage"
Cohesion: 0.26
Nodes (5): Storage, parse_slot_ls(), Slot, VolcaSample2, test_slot_ls_matches_elektroid_format()

### Community 67 - "sync/+page.svelte"
Cohesion: 0.13
Nodes (16): inDesktopApp(), planDeletes(), parseSync(), SyncSummary, startSync(), syncRun, counts, desktop (+8 more)

### Community 68 - "compilerOptions"
Cohesion: 0.20
Nodes (9): compilerOptions, allowJs, checkJs, forceConsistentCasingInFileNames, skipLibCheck, strict, extends, include (+1 more)

### Community 69 - "collections"
Cohesion: 0.46
Nodes (3): main(), walk_render(), why_reasons()

### Community 70 - "device/+page.svelte"
Cohesion: 0.09
Nodes (22): Cell, driveMap(), FolderBar, folderCategory(), ListingSummary, Mark, marksFrom(), parseDrive() (+14 more)

### Community 71 - "export.ts"
Cohesion: 0.19
Nodes (11): cmd_device_info(), cmd_device_ls(), cmd_projects_ls(), cmd_sync(), _device(), _dry_device(), get_backend(), device_lock() (+3 more)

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
Cohesion: 0.18
Nodes (9): genres_of(), _order(), Pick, pick(), render_samples(), Sample, write(), pick() (+1 more)

### Community 80 - "README.md"
Cohesion: 0.40
Nodes (4): Desktop app, Run it, The desktop window (Tauri), Where things are

### Community 82 - "style.spec.ts"
Cohesion: 0.67
Nodes (3): contrast(), luminance(), sections

### Community 83 - "song_kits.py"
Cohesion: 0.10
Nodes (14): cmd_export_song_kits(), cut_hits(), essentia_onsets(), fill_scores(), fourier_search(), _matches(), role_of(), scores() (+6 more)

### Community 84 - "report.py"
Cohesion: 0.08
Nodes (18): bundled_labels(), Label, labels_from_ratings(), load_labels(), merge(), path_key(), relative_to_root(), write_labels() (+10 more)

### Community 86 - "@tailwindcss/vite@^4.0.0"
Cohesion: 0.28
Nodes (4): cmd_organize_diff(), Change, diff(), load()

### Community 91 - "cli.py"
Cohesion: 0.14
Nodes (12): progress(), cmd_library_index(), cmd_library_ls(), _err(), _fail(), _inside(), _library_tags(), load_config() (+4 more)

### Community 92 - "organize/+page.svelte"
Cohesion: 0.14
Nodes (14): buildRun, startBuild(), stopBuild(), $lib/fixtures/organize-diff.jsonl?raw, parseBuild(), stopCli(), stopSync(), categories (+6 more)

### Community 93 - "profiles.py"
Cohesion: 0.29
Nodes (7): bundled_dir(), find(), list_profiles(), Profile, resolve(), search_dirs(), _value()

### Community 94 - "fourier.py"
Cohesion: 0.15
Nodes (18): cmd_organize_doctor(), cmd_organize_install(), cmd_organize_patches(), cmd_tools(), _tool_version(), check_fourier(), search(), search() (+10 more)

### Community 95 - "make_plan"
Cohesion: 0.20
Nodes (21): Listed, make_plan(), _old_name(), by_action(), test_a_file_an_earlier_sync_set_aside_is_moved_on_not_uploaded_again(), test_a_name_twice_in_the_export_is_never_a_rename_target(), test_a_path_that_now_holds_another_sample_is_set_aside_first(), test_a_sample_that_moved_folders_is_moved_and_one_outside_the_synced_folders_is_not() (+13 more)

### Community 96 - "settings/+page.svelte"
Cohesion: 0.19
Nodes (11): ResultEvent, applyTheme(), savedTheme(), Theme, { children }, config, { data }, paths (+3 more)

### Community 97 - "folder_ratings.py"
Cohesion: 0.29
Nodes (4): category_of(), main(), named(), why_out_ids()

### Community 100 - "watch_for_stop"
Cohesion: 0.22
Nodes (5): cmd_device_listing(), cmd_export_render(), cmd_organize_build(), _use_stems_build(), watch_for_stop()

### Community 101 - "sample-shepherd"
Cohesion: 0.29
Nodes (6): Device notes, For programs, Rules, sample-shepherd, Setup, The flow

### Community 102 - "peaks.rs"
Cohesion: 0.62
Nodes (6): anything_else_is_an_error_not_a_flat_line(), each_channel_gets_its_loudest_sample_per_bucket(), peaks(), reads_24_bit_and_float_samples(), wav(), wav_peaks()

## Knowledge Gaps
- **44 isolated node(s):** `sample-shepherd-app`, `$lib/fixtures/device-listing.jsonl?raw`, `$lib/fixtures/device-info.jsonl?raw`, `$lib/fixtures/export-check.jsonl?raw`, `$lib/fixtures/organize-diff.jsonl?raw` (+39 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 741 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Documentation index` connect `sample-shepherd README` to `Working notes: Digitakt II library build`, `README.md`, `Desktop app plan`, `Roadmap`, `CLAUDE.md repo rules`, `Device session 1 checklist`?**
  _High betweenness centrality (0.226) - this node is a cross-community bridge._
- **What connects `sample-shepherd-app`, `$lib/fixtures/device-listing.jsonl?raw`, `$lib/fixtures/device-info.jsonl?raw` to the rest of the system?**
  _44 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `drive_match.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12834224598930483 - nodes in this community are weakly interconnected._
- **Why does `Where things are` connect `README.md` to `library/+page.svelte`?**
  _High betweenness centrality (0.216) - this node is a cross-community bridge._
- **Should `make_plan` be split into smaller, more focused modules?**
  _Cohesion score 0.12169312169312169 - nodes in this community are weakly interconnected._
- **Should `Working notes: Digitakt II library build` be split into smaller, more focused modules?**
  _Cohesion score 0.05110809588421529 - nodes in this community are weakly interconnected._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._