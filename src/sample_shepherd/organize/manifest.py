"""What a Fourier build changed, from the master's manifest.json before and after.

A manifest lists each placed sample under its category: `{"categories": {CAT: {"entries":
[{"src": <path relative to a src root>, "out": <path in the category folder>}]}}}`.
A sample is matched across the two manifests by `src`.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


@dataclass
class Change:
    change: str               # moved, added or removed
    src: str
    before: str | None        # CATEGORY/out in the old master
    after: str | None


def load(path: Path) -> tuple[dict[str, str], list[str]]:
    """src -> CATEGORY/out for a master folder or its manifest.json, and its src_roots."""
    if path.is_dir():
        path = path / "manifest.json"
    try:
        man = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"{path}: can't read it as JSON ({e})") from None
    if not isinstance(man, dict) or not isinstance(man.get("categories"), dict):
        raise ValueError(f"{path}: not a Fourier master manifest (no 'categories')")
    bad = ValueError(f"{path}: not a Fourier master manifest (a category or entry isn't an object)")
    out: dict[str, str] = {}
    for cat, c in man["categories"].items():
        if not isinstance(c or {}, dict) or not isinstance((c or {}).get("entries") or [], list):
            raise bad
        for e in (c or {}).get("entries") or []:
            if not isinstance(e, dict):
                raise bad
            if e.get("src"):
                out.setdefault(e["src"], f"{cat}/{e.get('out') or e['src'].rsplit('/', 1)[-1]}")
    roots = man.get("src_roots") or []
    if not isinstance(roots, list):
        raise ValueError(f"{path}: not a Fourier master manifest ('src_roots' isn't a list)")
    return out, [str(r) for r in roots]


def diff(old: dict[str, str], new: dict[str, str]) -> tuple[list[Change], dict[str, object]]:
    """Each sample that moved, was added or was removed, in src order, and a summary with the
    count in each category as [before, after]."""
    changes = []
    for src in sorted(old.keys() | new.keys()):
        a, b = old.get(src), new.get(src)
        if a != b:
            changes.append(Change("added" if a is None else "removed" if b is None else "moved", src, a, b))
    count = Counter(c.change for c in changes)
    before = Counter(p.split("/", 1)[0] for p in old.values())
    after = Counter(p.split("/", 1)[0] for p in new.values())
    summary: dict[str, object] = {
        "moved": count["moved"], "added": count["added"], "removed": count["removed"],
        "unchanged": sum(1 for s in old.keys() & new.keys() if old[s] == new[s]),
        "categories": {c: [before[c], after[c]] for c in sorted(before.keys() | after.keys())},
    }
    return changes, summary


def renames(old: dict[str, str], new: dict[str, str]) -> dict[str, str]:
    """Old file name -> new file name (lowercase, no extension) for each sample in both
    masters, renamed or not (a sample can keep its name and move folders), and -> "" for one
    the new master dropped. A name another sample also has in its master is left out: a
    device file with that name could be either sample."""
    stem = lambda p: PurePosixPath(p).stem.lower()
    old_n, new_n = Counter(map(stem, old.values())), Counter(map(stem, new.values()))
    pairs = {}
    for src, path in old.items():
        a, b = stem(path), stem(new[src]) if src in new else ""
        if old_n[a] == 1 and (not b or new_n[b] == 1):
            pairs[a] = b
    return pairs
