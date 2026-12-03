// Keeps a console window from opening next to the app in Windows release builds.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::ffi::OsStr;
use std::path::{Path, PathBuf};
use std::io::{BufRead, BufReader, Read};
use std::process::{Command, Stdio};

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
/// (not found, or a crash before the first event) is an `Err`.
fn run(program: &Path, args: &[impl AsRef<OsStr>], mut on_line: impl FnMut(&str)) -> Result<String, String> {
    let shown = program.display();
    let mut child = Command::new(program)
        .args(args)
        .stdin(Stdio::null())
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
    let mut stdout = String::new();
    for line in BufReader::new(child.stdout.take().expect("stdout is piped")).lines() {
        let line = match line {
            Ok(line) => line,
            Err(e) => {
                // Don't leave the CLI running: it would keep holding the device lock.
                let _ = child.kill();
                let _ = child.wait();
                return Err(format!("couldn't read {shown}'s output: {e}"));
            }
        };
        on_line(&line);
        stdout.push_str(&line);
        stdout.push('\n');
    }
    let status = child.wait().map_err(|e| format!("couldn't wait for {shown}: {e}"))?;
    let stderr = err_thread.join().unwrap_or_default();
    if stdout.trim().is_empty() && !status.success() {
        return Err(format!("{shown} failed ({status}): {}", stderr.trim()));
    }
    Ok(stdout)
}

/// Runs `sample-shepherd --json <args>` off the main thread, so the window stays responsive.
/// With `events`, each event line is also sent to the webview as it arrives.
async fn run_cli(app: &tauri::AppHandle, args: Vec<String>, events: Option<Channel<String>>) -> Result<String, String> {
    let program = cli(app.path().resource_dir().ok().as_deref());
    let args: Vec<String> = ["--json".to_string()].into_iter().chain(args).collect();
    tauri::async_runtime::spawn_blocking(move || {
        run(&program, &args, |line| {
            if let Some(ch) = &events {
                // A closed channel (the screen was left) doesn't stop the command.
                let _ = ch.send(line.to_string());
            }
        })
    })
    .await
    .map_err(|e| e.to_string())?
}

// Commands are named one by one, so the webview can only run read-only ones.
#[tauri::command]
async fn library_ls(app: tauri::AppHandle) -> Result<String, String> {
    run_cli(&app, vec!["library".into(), "ls".into()], None).await
}

// The CLI reads the device under its lock. The listing CSV it must write goes in the app's
// data folder, where a later `plan --listing` can read it.
#[tauri::command]
async fn device_listing(app: tauri::AppHandle, on_event: Channel<String>) -> Result<String, String> {
    let data = app.path().app_data_dir().map_err(|e| e.to_string())?;
    std::fs::create_dir_all(&data).map_err(|e| format!("couldn't create {}: {e}", data.display()))?;
    let out = data.join("device-listing.csv").to_string_lossy().into_owned();
    run_cli(&app, vec!["device".into(), "listing".into(), "--out".into(), out], Some(on_event)).await
}

#[tauri::command]
async fn device_info(app: tauri::AppHandle) -> Result<String, String> {
    run_cli(&app, vec!["device".into(), "info".into()], None).await
}

#[tauri::command]
async fn tools(app: tauri::AppHandle) -> Result<String, String> {
    run_cli(&app, vec!["tools".into()], None).await
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![library_ls, device_listing, device_info, tools])
        .run(tauri::generate_context!())
        .expect("error while running the sample-shepherd app");
}

#[cfg(all(test, unix))]
mod tests {
    use super::{cli, run};
    use std::path::{Path, PathBuf};

    #[test]
    fn a_failed_command_keeps_its_event_stream() {
        let out = run(Path::new("sh"), &["-c", "echo '{\"type\":\"error\"}'; exit 2"], |_| {}).unwrap();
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
        })
        .unwrap();
        std::fs::remove_file(&flag).unwrap();
        assert_eq!(seen, ["one", "two"]);
        assert_eq!(out, "one\ntwo\n");
    }

    #[test]
    fn a_crash_with_no_events_is_an_error_with_stderr() {
        let err = run(Path::new("sh"), &["-c", "echo boom >&2; exit 1"], |_| {}).unwrap_err();
        assert!(err.contains("boom"), "{err}");
    }

    #[test]
    fn a_missing_program_is_an_error() {
        assert!(run(Path::new("no-such-sample-shepherd"), &["--json"], |_| {}).is_err());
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
