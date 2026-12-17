// The Organize screen's data: `organize diff --json` changes, warnings and counts.
import { parseEvents, type ChangeRow, type WarnEvent } from './events';

// The `result` summary of `organize diff`. Each category maps to its count [before, after].
export type DiffSummary = {
  moved: number;
  added: number;
  removed: number;
  unchanged: number;
  categories: Record<string, [number, number]>;
};

// The changes in the CLI's order (by source path), its warnings, and the result's summary,
// or null if the run didn't finish.
export function parseDiff(text: string): { changes: ChangeRow[]; warnings: string[]; summary: DiffSummary | null } {
  const events = parseEvents(text);
  const changes = events.filter((e): e is ChangeRow => e.type === 'row' && e.kind === 'change');
  const warnings = events.filter((e): e is WarnEvent => e.type === 'warn').map((e) => e.msg);
  const result = events.find((e) => e.type === 'result');
  return { changes, warnings, summary: (result?.summary as DiffSummary | undefined) ?? null };
}
