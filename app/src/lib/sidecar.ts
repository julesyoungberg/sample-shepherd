import { parseEvents, type CliEvent, type ErrorEvent } from './events';

// The Tauri shell's global API (`withGlobalTauri` in src-tauri/tauri.conf.json). Absent in a plain browser.
type Channel = { onmessage: (line: string) => void };
type OpenOptions = { directory: boolean; title: string; defaultPath?: string; filters?: { name: string; extensions: string[] }[] };
type Tauri = {
  core: { invoke<T>(cmd: string, args?: Record<string, unknown>): Promise<T>; Channel: new () => Channel };
  // Tauri's dialog plugin (`dialog:allow-open` in src-tauri/capabilities/default.json): null when cancelled.
  dialog?: { open(options: OpenOptions): Promise<string | null> };
};

export type CliRun = { text: string; error: string | null };

// Runs one read-only CLI command through the shell (see src-tauri/src/main.rs) and returns
// its event stream. A plain browser (pnpm dev, Playwright) gets the recorded run instead.
// `error` is the CLI's own error event, or why the command couldn't run or finish.
// `onEvent` gets each event as the CLI writes it; only commands the shell streams (library_index, device_listing, sync, organize_build) send any.
// `args` are the shell command's own arguments (the library folder; plan's export and used CSV; export_check's render and profile; organize_diff's old and new master; organize_build's dryRun and stems; sync's typed delete count).
export async function runCli(
  command: 'library_ls' | 'library_index' | 'device_listing' | 'plan' | 'plan_edit' | 'sync' | 'device_info' | 'export_check' | 'organize_diff' | 'organize_build' | 'config_show' | 'tools',
  recorded: string,
  onEvent?: (e: CliEvent) => void,
  args?: Record<string, unknown>,
): Promise<CliRun> {
  const tauri = (globalThis as { __TAURI__?: Tauri }).__TAURI__;
  if (!tauri) return { text: recorded, error: null };
  try {
    if (onEvent) {
      const channel = new tauri.core.Channel();
      channel.onmessage = (line) => {
        if (line.trim()) onEvent(JSON.parse(line) as CliEvent); // blank lines skipped, as parseEvents does
      };
      args = { ...args, onEvent: channel };
    }
    const text = await tauri.core.invoke<string>(command, args);
    const events = parseEvents(text);
    const failed = events.find((e): e is ErrorEvent => e.type === 'error');
    if (failed) return { text, error: failed.msg };
    // The CLI ends every run with a result or error event, even on a bug; neither means it was killed.
    if (!events.some((e) => e.type === 'result')) return { text, error: 'sample-shepherd stopped before it finished' };
    return { text, error: null };
  } catch (e) {
    return { text: '', error: String(e) };
  }
}

// A screen's Stop: asks the streamed command it started to stop. Its runCli then ends with
// the CLI's `stopped` error. Resolves true if the CLI didn't stop in time and was killed.
export async function stopCli(command: 'library_index' | 'device_listing' | 'sync' | 'organize_build'): Promise<boolean> {
  try {
    return (await (globalThis as { __TAURI__?: Tauri }).__TAURI__?.core.invoke<boolean>('cancel', { command })) ?? false;
  } catch {
    return false; // the command still ends on its own; its runCli reports how
  }
}

// How many deletes the Plan screen's last plan holds (`sync_deletes` in src-tauri/src/main.rs).
// Outside the desktop window there's no plan, so 0.
export async function planDeletes(): Promise<{ deletes: number; error: string | null }> {
  const tauri = (globalThis as { __TAURI__?: Tauri }).__TAURI__;
  if (!tauri) return { deletes: 0, error: null };
  try {
    return { deletes: await tauri.core.invoke<number>('sync_deletes'), error: null };
  } catch (e) {
    return { deletes: 0, error: String(e) };
  }
}

// Whether the page runs in the desktop window, where the shell's commands exist.
export const inDesktopApp = () => '__TAURI__' in globalThis;

// The Library inspector's waveform: one array of peaks (0 to 1) per channel, read by the shell
// (`peaks` in src-tauri/src/main.rs). A plain browser has no files to read, so gets null.
export async function readPeaks(path: string): Promise<{ peaks: number[][] | null; error: string | null }> {
  const tauri = (globalThis as { __TAURI__?: Tauri }).__TAURI__;
  if (!tauri) return { peaks: null, error: null };
  try {
    return { peaks: await tauri.core.invoke<number[][]>('peaks', { path }), error: null };
  } catch (e) {
    return { peaks: null, error: String(e) };
  }
}

// Audition: the sample's file as bytes, read by the shell (`audio` in src-tauri/src/main.rs)
// for the webview to decode and play. A plain browser has no files to read, so gets null.
export async function readAudio(path: string): Promise<{ bytes: ArrayBuffer | null; error: string | null }> {
  const tauri = (globalThis as { __TAURI__?: Tauri }).__TAURI__;
  if (!tauri) return { bytes: null, error: null };
  try {
    return { bytes: await tauri.core.invoke<ArrayBuffer>('audio', { path }), error: null };
  } catch (e) {
    return { bytes: null, error: String(e) };
  }
}

// Whether the native folder and file picker exists: only in the desktop window.
export const canPick = () => Boolean((globalThis as { __TAURI__?: Tauri }).__TAURI__?.dialog);

// Opens the native picker for one folder or file. `path` is null when it was cancelled.
export async function pickPath(options: OpenOptions): Promise<{ path: string | null; error: string | null }> {
  const dialog = (globalThis as { __TAURI__?: Tauri }).__TAURI__?.dialog;
  if (!dialog) return { path: null, error: null };
  try {
    return { path: await dialog.open(options), error: null };
  } catch (e) {
    return { path: null, error: String(e) };
  }
}
