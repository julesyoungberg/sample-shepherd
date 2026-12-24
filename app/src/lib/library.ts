// The Library screen's data: samples from `library ls --json`, and the filters over them.
import { parseEvents, type ResultEvent, type SampleRow } from './events';
import type { Category } from './categories';

// Fourier's categories (the index's `category`) grouped onto the palette in categories.ts.
const paletteOf: Record<string, Category> = {
  KICKS: 'kick', SNARES: 'snare', CLAPS: 'snare', HATS: 'hat', CYMBALS: 'hat',
  TOMS: 'perc', PERC: 'perc', DRUMLOOPS: 'loop', PHRASES: 'loop', SUB: 'bass',
  SYNTH: 'tonal', STABS: 'tonal', PADS: 'tonal', PIANO: 'tonal', ACOUSTIC: 'tonal', WAVES: 'tonal',
  FX: 'fx', BLIPS: 'fx', VOX: 'vocal'
};

// The palette name for a sample's category, or null (no color) when it has none.
export const paletteFor = (category: string | null): Category | null => (category && paletteOf[category]) || null;

// Samples from the CLI's output: one JSON event per line, keeping the `sample` rows.
export function parseSamples(text: string): SampleRow[] {
  return parseEvents(text).filter((e): e is SampleRow => e.type === 'row' && e.kind === 'sample');
}

// The folder the index was built from (the `result` summary's `root`): each sample's path is under it.
export function libraryRoot(text: string): string | null {
  const result = parseEvents(text).find((e): e is ResultEvent => e.type === 'result');
  return result && typeof result.summary.root === 'string' ? result.summary.root : null;
}

export type Folder = { path: string; name: string; depth: number; count: number };
// A folder's band in the terrain; see icicle().
export type Band = Folder & { x: number; w: number; category: string | null };

// Every folder that holds samples or folders that do, with its sample count (including
// subfolders), sorted so each folder follows its parent.
export function folderTree(samples: SampleRow[]): Folder[] {
  const counts = new Map<string, number>();
  for (const s of samples) {
    const parts = s.folder ? s.folder.split('/') : [];
    for (let i = 1; i <= parts.length; i++) {
      const path = parts.slice(0, i).join('/');
      counts.set(path, (counts.get(path) ?? 0) + 1);
    }
  }
  // Compare with '/' as the lowest character, so "Drums Extra" can't land between "Drums" and "Drums/Kicks".
  const key = (path: string) => path.replaceAll('/', '\0');
  return [...counts]
    .sort(([a], [b]) => (key(a) < key(b) ? -1 : 1))
    .map(([path, count]) => ({ path, name: path.split('/').at(-1) ?? path, depth: path.split('/').length - 1, count }));
}

// The terrain: the folder tree as an icicle, one band per depth. Each folder spans `x` to
// `x + w` (fractions of the whole library, by sample count) inside its parent's span, and
// has a `category` when all its samples share one.
export function icicle(samples: SampleRow[]): Band[] {
  const cats = new Map<string, Set<string | null>>();
  for (const s of samples) {
    const parts = s.folder ? s.folder.split('/') : [];
    for (let i = 1; i <= parts.length; i++) {
      const path = parts.slice(0, i).join('/');
      cats.set(path, (cats.get(path) ?? new Set()).add(s.category));
    }
  }
  const next = new Map<string, number>([['', 0]]); // where each parent's next child starts
  return folderTree(samples).map((f) => {
    const parent = f.path.split('/').slice(0, -1).join('/');
    const x = next.get(parent) ?? 0; // folderTree puts each parent first, so it's always set
    const w = f.count / samples.length;
    next.set(parent, x + w);
    next.set(f.path, x);
    const [only = null, ...rest] = cats.get(f.path) ?? [];
    return { ...f, x, w, category: rest.length ? null : only };
  });
}

// Does a sample have this tag? `wanted` is a whole tag (genre:UKG) or its value (UKG), in any
// case, as `library ls --tag` matches.
export function hasTag(s: SampleRow, wanted: string): boolean {
  const w = wanted.trim().toLowerCase();
  return s.tags.some((t) => t.toLowerCase() === w || t.slice(t.indexOf(':') + 1).toLowerCase() === w);
}

// Samples that match every filter that's set. `folder` includes its subfolders; `text`
// matches the path, case-insensitively; `channels` is 'mono' or 'stereo'; `rating` is a
// verdict or 'unrated'; `tags` is a comma-separated list the sample must have all of.
export type Filters = { text?: string; folder?: string; category?: string; channels?: '' | 'mono' | 'stereo'; rating?: string; tags?: string };

export function filterSamples(
  samples: SampleRow[],
  { text = '', folder = '', category = '', channels = '', rating = '', tags = '' }: Filters = {}
): SampleRow[] {
  const needle = text.trim().toLowerCase();
  const wanted = tags.split(',').map((t) => t.trim()).filter(Boolean);
  return samples.filter(
    (s) =>
      (!folder || s.folder === folder || s.folder.startsWith(folder + '/')) &&
      (!needle || s.path.toLowerCase().includes(needle)) &&
      wanted.every((t) => hasTag(s, t)) &&
      (!category || s.category === category) &&
      (!channels || (channels === 'mono' ? s.channels === 1 : (s.channels ?? 0) >= 2)) &&
      (!rating || (s.rating ?? 'unrated') === rating)
  );
}

export function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${Math.round(bytes / 1024)} KiB`;
  if (bytes < 1024 ** 3) return `${(bytes / 1024 ** 2).toFixed(1)} MiB`;
  return `${(bytes / 1024 ** 3).toFixed(1)} GiB`;
}
