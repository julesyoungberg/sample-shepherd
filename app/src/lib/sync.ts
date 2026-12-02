// The Sync screen's data: how far a `sync --json` run got, and how it ended.
import { parseEvents, type ErrorEvent, type ProgressEvent } from './events';

// The `result` summary of `sync` (the stats from run_sync in the CLI, plus its log path).
export type SyncSummary = {
  uploaded: number;
  deleted: number;
  skipped: number;
  refused: number;
  failed: number;
  already_done: number;
  log: string;
};

// `progress` is the latest one, null before the first file. A run with neither a summary nor
// an error is still going (or was killed).
export function parseSync(text: string): { progress: ProgressEvent | null; summary: SyncSummary | null; error: ErrorEvent | null } {
  const events = parseEvents(text);
  const progress = events.findLast((e): e is ProgressEvent => e.type === 'progress') ?? null;
  const result = events.find((e) => e.type === 'result');
  const error = events.find((e): e is ErrorEvent => e.type === 'error') ?? null;
  return { progress, summary: (result?.summary as SyncSummary | undefined) ?? null, error };
}
