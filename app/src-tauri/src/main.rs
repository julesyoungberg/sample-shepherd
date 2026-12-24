// Keeps a console window from opening next to the app in Windows release builds.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::ffi::OsStr;
use std::path::{Path, PathBuf};
use std::io::{BufRead, BufReader, Read, Write};
use std::process::{Child, Command, Stdio};
use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

mod peaks;

use tauri::Manager;
use tauri::ipc::Channel;

/// The CLI to run: the bundled PyInstaller sidecar (app/sidecar/build.py) when the app
/// ships with one, else `sample-shepherd` from PATH, as in `pnpm tauri dev`.
fn cli(resource_dir: Option<&Path>) -> PathBuf {
    let exe = if cfg!(windows) { "sample-shepherd.exe" } else { "sample-shepherd" };
    resource_dir
        .map(|dir| dir.join("sample-shepherd").join(exe))
        .filter(|bundled| bundled.is_file())
        .unwrap_or_else(|| PathBuf::from("sample-shepherd"))
}

/// Runs one CLI command and returns its stdout, the `--json` event stream, handing each line
/// to `on_line` as it arrives so a screen can show progress. A failed command still returns
/// its stream, since its `error` event says what went wrong. Only a run with no stream at all
/// (not found, or a crash before the first event) is an `Err`. `on_spawn` gets the running
/// child, so `stop` can end it.
fn run(
    program: &Path,
    args: &[impl AsRef<OsStr>],
    mut on_line: impl FnMut(&str),
    on_spawn: impl FnOnce(Arc<Mutex<Child>>),
) -> Result<String, String> {
    let shown = program.display();
    let mut child = Command::new(program)
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("couldn't run {shown}: {e}"))?;
    // Drained on its own thread: a full stderr pipe would block the CLI while we wait on stdout.
    let mut stderr = child.stderr.take().expect("stderr is piped");
    let err_thread = std::thread::spawn(move || {
        let mut s = String::new();
        let _ = stderr.read_to_string(&mut s);
        s
    });
    let out = child.stdout.take().expect("stdout is piped");
    // Locked only to stop, kill or wait, never while reading, so `stop` can get in meanwhile.
    let child = Arc::new(Mutex::new(child));
    on_spawn(child.clone());
    let mut stdout = String::new();
    for line in BufReader::new(out).lines() {
        let line = match line {
            Ok(line) => line,
            Err(e) => {
                // Don't leave the CLI running: it would keep holding the device lock.
                let mut child = child.lock().unwrap();
                let _ = child.kill();
                let _ = child.wait();
                return Err(format!("couldn't read {shown}'s output: {e}"));
            }
        };
        on_line(&line);
        stdout.push_str(&line);
        stdout.push('\n');
    }
    let status = child.lock().unwrap().wait().map_err(|e| format!("couldn't wait for {shown}: {e}"))?;
    let stderr = err_thread.join().unwrap_or_default();
    if stdout.trim().is_empty() && !status.success() {
        return Err(format!("{shown} failed ({status}): {}", stderr.trim()));
    }
    Ok(stdout)
}

/// Asks the CLI to stop with a `{"type":"stop"}` line on its stdin; it stops when that's safe
/// (between folders or files) and exits. Kills it only if it's still running after `grace`.
/// Returns whether it had to be killed.
fn stop(child: &Mutex<Child>, grace: Duration) -> bool {
    if let Some(mut stdin) = child.lock().unwrap().stdin.take() {
        // A CLI that already exited can't read it; the wait below sees that.
        let _ = stdin.write_all(b"{\"type\":\"stop\"}\n");
    }
    let start = Instant::now();
    while start.elapsed() < grace {
        if !matches!(child.lock().unwrap().try_wait(), Ok(None)) {
            return false;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    // Only the CLI dies: an elektroid-cli it started finishes its file, holding the device
    // lock it inherited until then, so no other command gets the device meanwhile.
    let _ = child.lock().unwrap().kill();
    true
}

/// The commands the user can stop while they run, by the shell command that started each
/// (a build and an index can run at once, and each screen's Stop must stop its own), with how
/// long `cancel` waits for it to stop before killing it.
#[derive(Default)]
struct Running(Mutex<HashMap<&'static str, (Arc<Mutex<Child>>, Duration)>>);

impl Running {
    /// Takes the command's slot unless a run of it already holds it. A second run started
    /// meanwhile (the device lock refuses a second device command) must not take Stop away
    /// from the first.
    fn claim(&self, name: &'static str, child: &Arc<Mutex<Child>>, grace: Duration) -> bool {
        let mut slots = self.0.lock().unwrap();
        if slots.contains_key(name) {
            return false;
        }
        slots.insert(name, (child.clone(), grace));
        true
    }

    /// Empties the command's slot only if it still holds `child`.
    fn release(&self, name: &'static str, child: &Arc<Mutex<Child>>) {
        let mut slots = self.0.lock().unwrap();
        if slots.get(name).is_some_and(|(held, _)| Arc::ptr_eq(held, child)) {
            slots.remove(name);
        }
    }
}

/// Runs `sample-shepherd --json <args>` off the main thread, so the window stays responsive.
/// With `events`, each event line is also sent to the webview as it arrives. With a grace
/// period too, `cancel` with that shell command's name stops it, waiting up to that long.
async fn run_cli(app: &tauri::AppHandle, args: Vec<String>, events: Option<(Channel<String>, Option<(&'static str, Duration)>)>) -> Result<String, String> {
    let program = cli(app.path().resource_dir().ok().as_deref());
    let args: Vec<String> = ["--json".to_string()].into_iter().chain(args).collect();
    let app = app.clone();
    tauri::async_runtime::spawn_blocking(move || {
        let mut claimed = None;
        let out = run(
            &program,
            &args,
            |line| {
                if let Some((ch, _)) = &events {
                    // A closed channel (the screen was left) doesn't stop the command.
                    let _ = ch.send(line.to_string());
                }
            },
            |child| {
                if let Some((_, Some((name, grace)))) = &events {
                    if app.state::<Running>().claim(name, &child, *grace) {
                        claimed = Some((*name, child));
                    }
                }
            },
        );
        if let Some((name, child)) = claimed {
            app.state::<Running>().release(name, &child);
        }
        out
    })
    .await
    .map_err(|e| e.to_string())?
}

// Commands are named one by one, so the webview can only run read-only ones.
#[tauri::command]
async fn library_ls(app: tauri::AppHandle) -> Result<String, String> {
    run_cli(&app, vec!["library".into(), "ls".into()], None).await
}

// Reads the library folder (the CLI checks it) and writes only the index in the CLI's work
// folder, the one `library ls` reads. Streamed, so the screen shows progress and Stop works.
#[tauri::command]
async fn library_index(app: tauri::AppHandle, library: String, on_event: Channel<String>) -> Result<String, String> {
    if library.trim().is_empty() {
        return Err("pick the library folder to index".into());
    }
    // An index reads one file at a time, so 10 s is plenty to stop.
    run_cli(&app, vec!["library".into(), "index".into(), library], Some((on_event, Some(("library_index", Duration::from_secs(10)))))).await
}

// The CLI reads the device under its lock. The listing CSV it must write goes in the app's
// data folder, where a later `plan --listing` can read it.
#[tauri::command]
async fn device_listing(app: tauri::AppHandle, on_event: Channel<String>) -> Result<String, String> {
    let data = app.path().app_data_dir().map_err(|e| e.to_string())?;
    std::fs::create_dir_all(&data).map_err(|e| format!("couldn't create {}: {e}", data.display()))?;
    let out = data.join("device-listing.csv").to_string_lossy().into_owned();
    // A listing reads one folder at a time, so 10 s is plenty; past that the device has likely stopped answering.
    run_cli(&app, vec!["device".into(), "listing".into(), "--out".into(), out], Some((on_event, Some(("device_listing", Duration::from_secs(10)))))).await
}

/// `plan`'s arguments: the listing `device_listing` wrote, the export the user picked, and the
/// `projects used` CSV if they gave one (without it the CLI plans no deletes). The plan CSV
/// goes next to the listing, in the app's data folder.
fn plan_args(data: &Path, export: &str, used: Option<&str>) -> Result<Vec<String>, String> {
    if export.trim().is_empty() {
        return Err("pick the export folder to sync".into());
    }
    if !data.join("device-listing.csv").is_file() {
        return Err("open the Device screen first, to read the device's listing".into());
    }
    let path = |name: &str| data.join(name).to_string_lossy().into_owned();
    let mut args = vec!["plan".into(), "--listing".into(), path("device-listing.csv"), "--export".into(), export.into()];
    if let Some(used) = used.filter(|u| !u.trim().is_empty()) {
        args.extend(["--used".into(), used.into()]);
    }
    args.extend(["--out".into(), path("plan.csv")]);
    Ok(args)
}

// Reads the listing, the export and the used CSV; writes only the plan CSV. Nothing touches the device.
#[tauri::command]
async fn plan(app: tauri::AppHandle, export: String, used: Option<String>) -> Result<String, String> {
    let data = app.path().app_data_dir().map_err(|e| e.to_string())?;
    let args = plan_args(&data, &export, used.as_deref())?;
    let written = || std::fs::metadata(data.join("plan.csv")).and_then(|m| m.modified()).ok();
    let before = written();
    let out = run_cli(&app, args, None).await;
    // `sync` skips what its log lists as done, by device path, and only deletes once every
    // upload is logged as done. An old plan's log could skip a new plan's upload, or let its
    // deletes run early, so a new plan starts a new log. A failed plan keeps the old one's.
    if written() != before {
        let _ = std::fs::remove_file(data.join("plan-log.csv"));
    }
    out
}

/// `plan-edit`'s arguments: turn one row of the plan the Plan screen last wrote off (exclude)
/// or back on. The CLI checks the id and that the row is an upload or a delete.
fn plan_edit_args(data: &Path, id: u32, exclude: bool) -> Result<Vec<String>, String> {
    let plan = data.join("plan.csv");
    if !plan.is_file() {
        return Err("make a plan on the Plan screen first".into());
    }
    let flag = if exclude { "--exclude" } else { "--include" };
    Ok(vec!["plan-edit".into(), plan.to_string_lossy().into_owned(), flag.into(), id.to_string()])
}

// Rewrites only the plan CSV. The sync log stays: it records what is already on the device,
// and the CLI only deletes once every upload left in the plan is logged as done.
#[tauri::command]
async fn plan_edit(app: tauri::AppHandle, id: u32, exclude: bool) -> Result<String, String> {
    let data = app.path().app_data_dir().map_err(|e| e.to_string())?;
    run_cli(&app, plan_edit_args(&data, id, exclude)?, None).await
}

/// How many deletes the plan CSV holds. `action` is its first column and never quoted.
/// shortcut: counts lines, so a quoted path with a newline in it could miscount; parse the CSV if paths like that ever appear.
fn plan_deletes(plan: &str) -> usize {
    plan.lines().filter(|l| l.starts_with("delete,")).count()
}

/// `sync`'s arguments, for the plan the Plan screen last wrote. Deletes only go ahead (`--yes`)
/// when the user typed back the plan's number of deletes, and with the used CSV, which the CLI
/// checks again before each one. With nothing typed, only uploads.
fn sync_args(data: &Path, used: Option<&str>, typed_deletes: Option<usize>) -> Result<Vec<String>, String> {
    let plan = data.join("plan.csv");
    let text = std::fs::read_to_string(&plan).map_err(|_| "make a plan on the Plan screen first".to_string())?;
    let deletes = plan_deletes(&text);
    let mut args = vec!["sync".into(), "--plan".into(), plan.to_string_lossy().into_owned()];
    match typed_deletes {
        None if deletes > 0 => args.push("--no-delete".into()),
        None => {}
        Some(n) if n != deletes || deletes == 0 => return Err(format!("you typed {n}, but this plan deletes {deletes} files")),
        Some(_) => {
            let used = used.filter(|u| !u.trim().is_empty()).ok_or("deleting needs the used samples CSV the plan was made with")?;
            args.extend(["--used".into(), used.into(), "--yes".into()]);
        }
    }
    Ok(args)
}

// The Sync screen asks for this number typed back before it lets the plan delete.
#[tauri::command]
fn sync_deletes(app: tauri::AppHandle) -> Result<usize, String> {
    let plan = app.path().app_data_dir().map_err(|e| e.to_string())?.join("plan.csv");
    let text = std::fs::read_to_string(&plan).map_err(|_| "make a plan on the Plan screen first".to_string())?;
    Ok(plan_deletes(&text))
}

// The only command that writes to the device. The CLI takes the device lock, never overwrites,
// and checks each delete against the used CSV again.
#[tauri::command]
async fn sync(app: tauri::AppHandle, used: Option<String>, deletes: Option<usize>, on_event: Channel<String>) -> Result<String, String> {
    let data = app.path().app_data_dir().map_err(|e| e.to_string())?;
    // Stop waits for the file being sent to finish, so the grace period is longer than one
    // file's transfer: a minute of 24-bit stereo takes about 4 minutes at the measured 77 KB/s.
    run_cli(&app, sync_args(&data, used.as_deref(), deletes)?, Some((on_event, Some(("sync", Duration::from_secs(300)))))).await
}

#[tauri::command]
async fn device_info(app: tauri::AppHandle) -> Result<String, String> {
    run_cli(&app, vec!["device".into(), "info".into()], None).await
}

// Reads the render folder only. The CLI checks both arguments and says what's wrong.
#[tauri::command]
async fn export_check(app: tauri::AppHandle, render: String, profile: String) -> Result<String, String> {
    run_cli(&app, vec!["export".into(), "check".into(), render, "--profile".into(), profile], None).await
}

// Reads the two masters' manifests only.
#[tauri::command]
async fn organize_diff(app: tauri::AppHandle, old: String, new: String) -> Result<String, String> {
    run_cli(&app, vec!["organize".into(), "diff".into(), old, new], None).await
}

// Writes the master the config names (with `stems`, the ingest master); the screen runs it
// only after a dry run. Streamed so Fourier's output shows as it comes. Stop gives Fourier a
// Ctrl-C, which it handles safely; a minute is plenty for that, and a kill past it leaves
// Fourier (in its own process group) to finish stopping on its own.
#[tauri::command]
async fn organize_build(app: tauri::AppHandle, dry_run: bool, stems: bool, on_event: Channel<String>) -> Result<String, String> {
    let mut args = vec!["organize".to_string(), "build".to_string()];
    if dry_run {
        args.push("--dry-run".into());
    }
    if stems {
        args.push("--stems".into());
    }
    run_cli(&app, args, Some((on_event, Some(("organize_build", Duration::from_secs(60)))))).await
}

// Reads the config only.
#[tauri::command]
async fn config_show(app: tauri::AppHandle) -> Result<String, String> {
    run_cli(&app, vec!["config".into(), "show".into()], None).await
}

#[tauri::command]
async fn tools(app: tauri::AppHandle) -> Result<String, String> {
    run_cli(&app, vec!["tools".into()], None).await
}

// The Library inspector's waveform. Only reads, and only WAVs: the webview passes the path.
#[tauri::command]
async fn peaks(path: String) -> Result<Vec<Vec<f32>>, String> {
    if !path.to_lowercase().ends_with(".wav") {
        return Err("only WAV files have a waveform here".into());
    }
    tauri::async_runtime::spawn_blocking(move || {
        // shortcut: reads the whole file and caches nothing; fine for one-shot samples, stream and cache when long files make the inspector lag.
        let wav = std::fs::read(&path).map_err(|e| format!("couldn't read {path}: {e}"))?;
        peaks::wav_peaks(&wav, 400)
    })
    .await
    .map_err(|e| e.to_string())?
}

// Audition in the Library inspector: the sample's bytes, for the webview to decode and play.
// Only reads, and only the audio files the library indexes (`AUDIO` in util.py).
#[tauri::command]
async fn audio(path: String) -> Result<tauri::ipc::Response, String> {
    let lower = path.to_lowercase();
    if ![".wav", ".aif", ".aiff", ".flac"].iter().any(|ext| lower.ends_with(ext)) {
        return Err("only WAV, AIFF and FLAC files play here".into());
    }
    tauri::async_runtime::spawn_blocking(move || {
        std::fs::read(&path).map(tauri::ipc::Response::new).map_err(|e| format!("couldn't read {path}: {e}"))
    })
    .await
    .map_err(|e| e.to_string())?
}

// A screen's Stop, for the shell command it started. The stopped command then ends with the
// CLI's `stopped` error event. Returns whether the CLI had to be killed, so the screen can say so.
#[tauri::command]
async fn cancel(app: tauri::AppHandle, command: String) -> bool {
    let running = app.state::<Running>().0.lock().unwrap().get(command.as_str()).cloned();
    let Some((child, grace)) = running else { return false };
    // Off the main thread: it waits up to the grace period.
    tauri::async_runtime::spawn_blocking(move || stop(&child, grace)).await.unwrap_or(false)
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .manage(Running::default())
        .invoke_handler(tauri::generate_handler![library_ls, library_index, device_listing, plan, plan_edit, sync_deletes, sync, device_info, export_check, organize_diff, organize_build, config_show, tools, peaks, audio, cancel])
        .run(tauri::generate_context!())
        .expect("error while running the sample-shepherd app");
}

#[cfg(all(test, unix))]
mod tests {
    use super::{cli, plan_args, plan_edit_args, run, stop, sync_args, Running};
    use std::sync::{Arc, Mutex};
    use std::time::Duration;
    use std::path::{Path, PathBuf};

    #[test]
    fn a_failed_command_keeps_its_event_stream() {
        let out = run(Path::new("sh"), &["-c", "echo '{\"type\":\"error\"}'; exit 2"], |_| {}, |_| {}).unwrap();
        assert_eq!(out, "{\"type\":\"error\"}\n");
    }

    #[test]
    fn each_line_is_handed_over_before_the_command_ends() {
        // The second line is only written once the first has been seen, via a file the
        // callback creates: a run that buffered all of stdout would hang here.
        let flag = std::env::temp_dir().join(format!("run-test-flag-{}", std::process::id()));
        let script = format!("echo one; while [ ! -e {0} ]; do sleep 0.01; done; echo two", flag.display());
        let mut seen = Vec::new();
        let out = run(Path::new("sh"), &["-c", &script], |l| {
            seen.push(l.to_string());
            std::fs::write(&flag, "").unwrap();
        }, |_| {})
        .unwrap();
        std::fs::remove_file(&flag).unwrap();
        assert_eq!(seen, ["one", "two"]);
        assert_eq!(out, "one\ntwo\n");
    }

    #[test]
    fn stop_sends_the_stop_line_and_lets_the_cli_finish() {
        // Like the CLI: read the stop line, report it, exit 130.
        let script = r#"read line; echo "stopped on $line"; exit 130"#;
        let child = Arc::new(Mutex::new(None));
        let out = std::thread::scope(|s| {
            let runner = s.spawn(|| run(Path::new("sh"), &["-c", script], |_| {}, |c| *child.lock().unwrap() = Some(c)));
            while child.lock().unwrap().is_none() {
                std::thread::sleep(Duration::from_millis(10));
            }
            let c = child.lock().unwrap().clone().unwrap();
            assert!(!stop(&c, Duration::from_secs(5)), "killed instead of stopped");
            runner.join().unwrap()
        });
        assert_eq!(out.unwrap(), "stopped on {\"type\":\"stop\"}\n");
    }

    #[test]
    fn stop_kills_a_cli_that_ignores_it_after_the_grace_period() {
        let child = Arc::new(Mutex::new(None));
        let err = std::thread::scope(|s| {
            let runner = s.spawn(|| run(Path::new("sh"), &["-c", "exec sleep 30"], |_| {}, |c| *child.lock().unwrap() = Some(c)));
            while child.lock().unwrap().is_none() {
                std::thread::sleep(Duration::from_millis(10));
            }
            let c = child.lock().unwrap().clone().unwrap();
            assert!(stop(&c, Duration::from_millis(200)));
            runner.join().unwrap()
        });
        assert!(err.is_err(), "a killed run with no events is an error");
    }

    #[test]
    fn a_crash_with_no_events_is_an_error_with_stderr() {
        let err = run(Path::new("sh"), &["-c", "echo boom >&2; exit 1"], |_| {}, |_| {}).unwrap_err();
        assert!(err.contains("boom"), "{err}");
    }

    #[test]
    fn plan_reads_the_listing_and_writes_the_plan_in_the_data_folder() {
        let dir = std::env::temp_dir().join(format!("plan-args-test-{}", std::process::id()));
        let data = dir.as_path();
        std::fs::create_dir_all(data).unwrap();
        assert!(plan_args(data, "/exp", None).unwrap_err().contains("Device screen"));
        std::fs::write(data.join("device-listing.csv"), "").unwrap();
        let args = plan_args(data, "/exp", Some("/used.csv")).unwrap();
        let listing = data.join("device-listing.csv").to_string_lossy().into_owned();
        let out = data.join("plan.csv").to_string_lossy().into_owned();
        assert_eq!(args, ["plan", "--listing", &listing, "--export", "/exp", "--used", "/used.csv", "--out", &out]);
        // No used CSV, so the CLI plans no deletes.
        assert!(!plan_args(data, "/exp", Some(" ")).unwrap().contains(&"--used".to_string()));
        assert!(plan_args(data, " ", None).is_err());
        std::fs::remove_dir_all(data).unwrap();
    }

    #[test]
    fn plan_edit_turns_one_row_of_the_last_plan_off_or_on() {
        let dir = std::env::temp_dir().join(format!("plan-edit-args-test-{}", std::process::id()));
        let data = dir.as_path();
        std::fs::create_dir_all(data).unwrap();
        assert!(plan_edit_args(data, 8, true).unwrap_err().contains("make a plan"));
        std::fs::write(data.join("plan.csv"), "").unwrap();
        let plan = data.join("plan.csv").to_string_lossy().into_owned();
        assert_eq!(plan_edit_args(data, 8, true).unwrap(), ["plan-edit", &plan, "--exclude", "8"]);
        assert_eq!(plan_edit_args(data, 8, false).unwrap(), ["plan-edit", &plan, "--include", "8"]);
        std::fs::remove_dir_all(data).unwrap();
    }

    #[test]
    fn sync_deletes_only_with_the_count_typed_back_and_the_used_csv() {
        let dir = std::env::temp_dir().join(format!("sync-args-test-{}", std::process::id()));
        let data = dir.as_path();
        std::fs::create_dir_all(data).unwrap();
        assert!(sync_args(data, None, None).unwrap_err().contains("Plan screen"));
        let plan = data.join("plan.csv");
        std::fs::write(&plan, "action,device_path,local_path,size,reason,hash\nupload,/K,/k.wav,1,,\ndelete,/A,,1,old,\ndelete,/B,,1,old,\nskip-exists,/C,/c.wav,1,,\n").unwrap();
        let plan = plan.to_string_lossy().into_owned();
        assert_eq!(sync_args(data, Some("/used.csv"), None).unwrap(), ["sync", "--plan", &plan, "--no-delete"]);
        assert_eq!(sync_args(data, Some("/used.csv"), Some(2)).unwrap(), ["sync", "--plan", &plan, "--used", "/used.csv", "--yes"]);
        assert!(sync_args(data, Some("/used.csv"), Some(3)).unwrap_err().contains("deletes 2"));
        assert!(sync_args(data, Some(" "), Some(2)).unwrap_err().contains("used"));
        // A plan with no deletes needs nothing typed.
        std::fs::write(data.join("plan.csv"), "action,device_path,local_path,size,reason,hash\nupload,/K,/k.wav,1,,\n").unwrap();
        assert_eq!(sync_args(data, None, None).unwrap(), ["sync", "--plan", &plan]);
        assert!(sync_args(data, Some("/used.csv"), Some(0)).is_err());
        std::fs::remove_dir_all(data).unwrap();
    }

    #[test]
    fn a_second_run_does_not_clear_the_first_ones_stop() {
        let spawn = || Arc::new(Mutex::new(std::process::Command::new("true").spawn().unwrap()));
        let (sync, again, build) = (spawn(), spawn(), spawn());
        let running = Running::default();
        assert!(running.claim("sync", &sync, Duration::from_secs(300)));
        assert!(!running.claim("sync", &again, Duration::from_secs(300)));
        running.release("sync", &again);
        // Another command gets its own Stop, and leaving it doesn't touch the sync's.
        assert!(running.claim("organize_build", &build, Duration::from_secs(60)));
        running.release("organize_build", &build);
        let held = running.0.lock().unwrap().get("sync").cloned().expect("the sync still holds Stop");
        assert!(Arc::ptr_eq(&held.0, &sync));
        running.release("sync", &sync);
        assert!(running.0.lock().unwrap().is_empty());
        for c in [sync, again, build] {
            let _ = c.lock().unwrap().wait();
        }
    }

    #[test]
    fn a_missing_program_is_an_error() {
        assert!(run(Path::new("no-such-sample-shepherd"), &["--json"], |_| {}, |_| {}).is_err());
    }

    #[test]
    fn the_bundled_sidecar_wins_over_path() {
        let dir = std::env::temp_dir().join(format!("sidecar-test-{}", std::process::id()));
        let bundled = dir.join("sample-shepherd").join("sample-shepherd");
        std::fs::create_dir_all(bundled.parent().unwrap()).unwrap();
        std::fs::write(&bundled, "").unwrap();
        assert_eq!(cli(Some(&dir)), bundled);
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn without_a_bundled_sidecar_path_is_used() {
        assert_eq!(cli(Some(Path::new("/no/such/dir"))), PathBuf::from("sample-shepherd"));
        assert_eq!(cli(None), PathBuf::from("sample-shepherd"));
    }
}
