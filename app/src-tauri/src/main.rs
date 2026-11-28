// Keeps a console window from opening next to the app in Windows release builds.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::path::{Path, PathBuf};
use std::process::Command;

use tauri::Manager;

/// The CLI to run: the bundled PyInstaller sidecar (app/sidecar/build.py) when the app
/// ships with one, else `sample-shepherd` from PATH, as in `pnpm tauri dev`.
fn cli(resource_dir: Option<&Path>) -> PathBuf {
    let exe = if cfg!(windows) { "sample-shepherd.exe" } else { "sample-shepherd" };
    resource_dir
        .map(|dir| dir.join("sample-shepherd").join(exe))
        .filter(|bundled| bundled.is_file())
        .unwrap_or_else(|| PathBuf::from("sample-shepherd"))
}

/// Runs one CLI command and returns its stdout, the `--json` event stream. A failed command
/// still returns its stream, since its `error` event says what went wrong. Only a run with
/// no stream at all (not found, or a crash before the first event) is an `Err`.
fn run(program: &Path, args: &[&str]) -> Result<String, String> {
    let shown = program.display();
    let out = Command::new(program)
        .args(args)
        .output()
        .map_err(|e| format!("couldn't run {shown}: {e}"))?;
    let stdout = String::from_utf8_lossy(&out.stdout).into_owned();
    if stdout.trim().is_empty() && !out.status.success() {
        let stderr = String::from_utf8_lossy(&out.stderr);
        return Err(format!("{shown} failed ({}): {}", out.status, stderr.trim()));
    }
    Ok(stdout)
}

// Commands are named one by one, so the webview can only run read-only ones.
#[tauri::command]
async fn library_ls(app: tauri::AppHandle) -> Result<String, String> {
    let program = cli(app.path().resource_dir().ok().as_deref());
    tauri::async_runtime::spawn_blocking(move || run(&program, &["--json", "library", "ls"]))
        .await
        .map_err(|e| e.to_string())?
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![library_ls])
        .run(tauri::generate_context!())
        .expect("error while running the sample-shepherd app");
}

#[cfg(all(test, unix))]
mod tests {
    use super::{cli, run};
    use std::path::{Path, PathBuf};

    #[test]
    fn a_failed_command_keeps_its_event_stream() {
        let out = run(Path::new("sh"), &["-c", "echo '{\"type\":\"error\"}'; exit 2"]).unwrap();
        assert_eq!(out, "{\"type\":\"error\"}\n");
    }

    #[test]
    fn a_crash_with_no_events_is_an_error_with_stderr() {
        let err = run(Path::new("sh"), &["-c", "echo boom >&2; exit 1"]).unwrap_err();
        assert!(err.contains("boom"), "{err}");
    }

    #[test]
    fn a_missing_program_is_an_error() {
        assert!(run(Path::new("no-such-sample-shepherd"), &[]).is_err());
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
