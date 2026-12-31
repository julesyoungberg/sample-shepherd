"""The sample-shepherd command line.

  sample-shepherd ingest     purchased tracks -> stems and loops for a Fourier build of their own
  sample-shepherd organize   doctor | build | diff | patches | install-fourier
  sample-shepherd export     profiles | render | check
  sample-shepherd library    index
  sample-shepherd device     ls | info | listing
  sample-shepherd projects   ls | backup | used
  sample-shepherd recordings copy | sort   (new device recordings -> computer, then into folders)
  sample-shepherd plan       listing + used + export -> plan CSV
  sample-shepherd plan-edit  turn plan rows off or back on by id
  sample-shepherd sync       carry out a plan (resumable)
  sample-shepherd volca      ls | upload   (Korg Volca Sample 2: numbered slots, no folders)
  sample-shepherd config     show | init
  sample-shepherd eval       categories | import-ratings | sample
  sample-shepherd tools      which helper tools are installed

Every command that writes files or touches a device takes --dry-run. Commands that delete
print the plan and need --yes. With --json (before the command), stdout is one JSON event
per line (see src/sample_shepherd/events.schema.json) and human text goes to stderr.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from pathlib import Path

from sample_shepherd import __version__, config as config_mod, events
from sample_shepherd.util import DeviceBusy, StopRequested, device_lock, fmt_bytes, fmt_duration, estimate_seconds, write_csv


class UserError(Exception):
    """A problem the user can fix; printed without a traceback."""


def _out(msg: str = "") -> None:
    print(msg, flush=True)


def _err(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


# ----------------------------------------------------------------------------- config

def load_config(a) -> config_mod.Config:
    cfg = config_mod.load(a.config)
    if a.work_dir:
        cfg.work_dir = Path(a.work_dir).expanduser()
    if a.device:
        cfg.device_id = a.device
    if a.elektroid_cli:
        cfg.elektroid_cli = a.elektroid_cli
    return cfg


def cmd_config_show(cfg, a) -> int:
    _out(f"config file:     {cfg.path or '(none; defaults)'}")
    _out(f"work_dir:        {cfg.work_dir}")
    _out(f"device:          backend {cfg.device_backend}, id {cfg.device_id}")
    _out(f"elektroid-cli:   {cfg.elektroid_cli}")
    _out(f"fourier:         {cfg.fourier_command}")
    for k, v in cfg.fourier_env.items():
        _out(f"  env {k}={v}")
    _out(f"profile dirs:    {[str(p) for p in cfg.profile_dirs] or '(bundled only)'}")
    _out(f"protected paths: {cfg.protected}")
    _out(f"transfer:        {cfg.transfer.bytes_per_second:.0f} B/s + {cfg.transfer.seconds_per_call} s per call")
    ing = cfg.ingest
    _out(f"ingest:          inbox {ing.inbox or '(none)'}, stems_dir {ing.stems_dir or '(none)'}")
    _out(f"                 master {cfg.stems_master}, fourier_home {cfg.stems_fourier_home}")
    _out(f"                 {ing.model} on {ing.runner}, drop under {ing.drop_below_db} dB, "
         f"flag under {ing.min_confidence}, fpcalc {ing.fpcalc}")
    rec = cfg.recordings
    _out(f"recordings:      device {rec.device_dir or '(none)'} -> {rec.local_dir or '(none)'}, "
         f"sorted into {rec.sorted_dir}")
    # the app's Settings screen shows these; fourier env stays out, as it can hold tokens
    a.events.summary.update(config_file=str(cfg.path) if cfg.path else None, work_dir=str(cfg.work_dir),
                            elektroid_cli=cfg.elektroid_cli, fourier=cfg.fourier_command,
                            profile_dirs=[str(p) for p in cfg.profile_dirs], protected=cfg.protected)
    return 0


def cmd_config_init(cfg, a) -> int:
    target = Path(a.path).expanduser() if a.path else config_mod.user_config_path()
    if target.exists():
        raise UserError(f"{target} already exists; edit it, or choose another --path")
    text = config_mod.example_config().read_text(encoding="utf-8")
    if a.dry_run:
        _out(f"(dry run: would write the starter config to {target})")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _out(f"wrote {target}. Edit its paths, then check them with `sample-shepherd config show`.")
    if target.resolve() != config_mod.user_config_path().resolve():
        _out(f"note: this file isn't looked up by default; pass --config {target} "
             f"or set ${config_mod.ENV_VAR} to use it")
    elif cfg.path and Path(cfg.path).resolve() != target.resolve():
        _out(f"note: {cfg.path} is the config in effect here and takes precedence over {target} "
             f"(lookup order: --config, ${config_mod.ENV_VAR}, ./sample-shepherd.toml, then this file)")
    return 0


# ----------------------------------------------------------------------------- tools

#: what each external tool is needed for, shown by `tools` and the app's setup screen
TOOL_USES = {
    "elektroid-cli": ["device", "projects", "sync"],
    "fourier": ["organize", "export render"],
}


def _tool_version(exe: str, cfg) -> str | None:
    import subprocess
    from sample_shepherd.organize import fourier
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30,
                           env=fourier.env_for(cfg))
    except (OSError, subprocess.TimeoutExpired):
        return None
    first = (r.stdout or r.stderr).strip().splitlines()
    return first[0] if r.returncode == 0 and first else None


def cmd_tools(cfg, a) -> int:
    import os
    import shutil
    from sample_shepherd.organize import fourier
    # elektroid-cli is only located, never run: running it could talk to a connected device.
    elektroid = cfg.elektroid_cli
    found = {
        "elektroid-cli": (elektroid if os.access(elektroid, os.X_OK) and Path(elektroid).is_file() else None)
        if "/" in elektroid
        else shutil.which(elektroid),
        "fourier": fourier.resolve_command(cfg),
    }
    missing = []
    for name, uses in TOOL_USES.items():
        path = found[name]
        version = _tool_version(path, cfg) if path and name == "fourier" else None
        if path is None:
            missing.append(name)
        _out(f"{name:14} {path or 'NOT FOUND'}{f'  ({version})' if version else ''}  needed for: {', '.join(uses)}")
        a.events.emit("row", kind="tool", name=name, found=path is not None, path=path,
                      version=version, enables=uses)
    if missing:
        _out("See the Prerequisites section of the README for how to install them.")
    a.events.summary["missing"] = missing
    return 0


# ----------------------------------------------------------------------------- ingest

def _inside(a: Path, b: Path) -> bool:
    """Whether a is b or inside it. By file identity, not spelling: a symlink, and on a Mac disk
    a different case or accent form, still name the same folder. A path that doesn't exist yet
    is checked through its existing parents; a b that doesn't exist, by spelling."""
    if not b.exists():      # nothing to compare identity with: by spelling
        a, b = a.resolve(), b.resolve()
        return a == b or b in a.parents
    a = Path(os.path.abspath(a))
    return any(p.exists() and os.path.samefile(p, b) for p in (a, *a.parents))


def cmd_ingest(cfg, a) -> int:
    from sample_shepherd.ingest import pipeline
    ing = cfg.ingest
    if ing.stems_dir is None:
        raise UserError("set [ingest] stems_dir in the config: where stems and loops are written")
    stems_dir = ing.stems_dir
    paths = [Path(p).expanduser() for p in a.paths] or ([ing.inbox] if ing.inbox else [])
    if not paths:
        raise UserError("give files or folders to ingest, or set [ingest] inbox in the config")
    for p in paths:
        if _inside(stems_dir, p) or _inside(p, stems_dir):
            # sources are read-only: never write into one, and never read our own output as one
            raise UserError(f"stems_dir {stems_dir} and the source {p} must not contain each other")
    sources = pipeline.find_sources(paths)
    _out(f"{len(sources)} files to ingest into {stems_dir} ({ing.model}, {ing.runner})")
    a.events.summary.update(files=len(sources), stems_dir=str(stems_dir))

    if a.dry_run:
        secs = size = 0
        for src in sources:
            pending = pipeline.state_for(stems_dir, src).pending()
            s, b = pipeline.estimate(src, ing.model, ing.runner) if pending else (0, 0)
            secs, size = secs + s, size + b
            _out(f"  {src}: {'to do: ' + ', '.join(pending) if pending else 'done'}")
            a.events.emit("row", kind="ingest", path=str(src), stage=pending[0] if pending else "file",
                          status="pending" if pending else "skipped", detail=", ".join(pending))
        _out(f"about {fmt_duration(secs)} and {fmt_bytes(size)} written (rough: depends on the "
             f"computer and track lengths)")
        _out("(dry run: nothing written)")
        return 0

    try:
        tools = pipeline.real_tools(cfg)
    except ImportError as e:
        raise UserError(str(e)) from None
    stop = events.watch_for_stop(sys.stdin).is_set if a.events.enabled else (lambda: False)

    def report(src, stage, status, detail):
        _out(f"  {stage:8} {status:8} {detail}")
        a.events.emit("row", kind="ingest", path=str(src), stage=stage, status=status, detail=detail)

    failed = done = read = 0
    for i, src in enumerate(sources, 1):
        if stop():        # between files; finished stages are kept either way
            raise StopRequested
        _out(f"[{i}/{len(sources)}] {src}")
        try:
            pipeline.ingest_one(src, stems_dir, tools, ing.model, ing.drop_below_db, report)
            done += 1
        except Exception as e:  # one bad file mustn't stop the batch; its finished stages are kept
            failed += 1
            report(src, getattr(e, "stage", "identify"), "failed", f"{type(e).__name__}: {e}")
        read += src.stat().st_size
        a.events.emit("progress", done=i, total=len(sources), bytes=read, eta_s=None)
    a.events.summary.update(done=done, failed=failed)
    _out(f"done: {done} ingested, {failed} failed. Rerun to retry; finished stages are kept.")
    return 1 if failed else 0


# ----------------------------------------------------------------------------- organize

def cmd_organize_doctor(cfg, a) -> int:
    from sample_shepherd.organize import fourier
    exe = fourier.resolve_command(cfg)
    _out(f"fourier command: {exe or 'NOT FOUND (' + cfg.fourier_command + ')'}")
    for k, v in cfg.fourier_env.items():
        _out(f"  {k}={v}")
    patches = fourier.list_patches()
    _out(f"patches: {len(patches)} in {fourier.patches_dir()} (base {fourier.FOURIER_BASE})")
    if exe is None:
        _out("\nInstall the patched Fourier our profiles need:  sample-shepherd organize install-fourier --dir <path>")
        _out("or stock Fourier from PyPI:                     pip install 'sample-shepherd[organize]'")
        return 1
    return fourier.run(cfg, "--version")


def _use_stems_build(cfg) -> None:
    """Point Fourier at the ingested loops alone: their own library, home and master, so the
    main build never sees them and their history stays apart from the main build's."""
    if cfg.ingest.stems_dir is None:
        raise UserError("--stems needs [ingest] stems_dir in the config")
    cfg.fourier_env.update(FOURIER_LIBRARY=str(cfg.ingest.stems_dir), FOURIER_HOME=str(cfg.stems_fourier_home))


def cmd_organize_build(cfg, a) -> int:
    from sample_shepherd.organize import fourier
    first, extra = [], []
    if a.stems:
        _use_stems_build(cfg)
        # Fourier's `vendors = auto` can read genre folders as sound types or an umbrella and
        # drop the caps; first-folder always makes the genre the vendor and genre/track the pack.
        first = ["--set", "curate_config.VENDORS=first-folder"]
        if not any(x == "--out" or x.startswith("--out=") for x in a.args):
            extra = ["--out", str(cfg.stems_master)]
    args = [*first, "build", *(["--dry-run"] if a.dry_run else []), *extra, *a.args]
    # Fourier's own --dry-run reports what a build would do and writes nothing, so run it.
    if not a.events.enabled:
        return fourier.run(cfg, *args)
    log = lambda line: a.events.emit("log", line=line)  # noqa: E731
    stop = events.watch_for_stop(sys.stdin).is_set
    # out too, so the app also sees the command line and why Fourier couldn't run
    code = fourier.run(cfg, *args, out=log, on_line=log, stop=stop)
    if stop() and code != 0:      # Fourier's own lines said what the stop kept
        raise StopRequested
    return code


def cmd_organize_diff(cfg, a) -> int:
    from sample_shepherd.organize import manifest
    try:
        (old, old_roots), (new, new_roots) = (manifest.load(Path(p).expanduser()) for p in (a.old, a.new))
    except ValueError as e:
        raise UserError(str(e)) from None
    if sorted(old_roots) != sorted(new_roots):
        # samples match by their path inside a source folder, so this can mislabel every one
        msg = (f"the two masters read different source folders ({', '.join(old_roots) or 'none'} "
               f"vs {', '.join(new_roots) or 'none'}), so samples may show as moved, added or removed "
               f"when they weren't")
        a.events.emit("warn", msg=msg)
        _err(f"warning: {msg}")
    changes, summary = manifest.diff(old, new)
    for c in changes:
        a.events.emit("row", kind="change", change=c.change, src=c.src, before=c.before, after=c.after)
    a.events.summary.update(summary)
    _out(f"{summary['moved']} moved, {summary['added']} added, {summary['removed']} removed, "
         f"{summary['unchanged']} unchanged")
    for cat, (b, n) in summary["categories"].items():
        if b != n:
            _out(f"  {cat}: {b} -> {n}")
    show = max(a.show, 0)
    for c in changes[:show]:
        _out(f"  {c.change:8} {c.before or '-'} -> {c.after or '-'}")
    if len(changes) > show:
        _out(f"  ... and {len(changes) - show} more")
    return 0


def cmd_organize_patches(cfg, a) -> int:
    from sample_shepherd.organize import fourier
    _out(f"Patches to Fourier Samples ({fourier.FOURIER_REPO} @ {fourier.FOURIER_BASE}), "
         f"in {fourier.patches_dir()}:")
    for p in fourier.list_patches():
        _out(f"  {p.name[:4]}  {fourier.patch_subject(p)}")
    _out("\nSee docs/fourier-patches.md for what each does and its upstream status.")
    return 0


def cmd_organize_install(cfg, a) -> int:
    import subprocess
    from sample_shepherd.organize import fourier
    target = Path(a.dir).expanduser()
    steps = fourier.install_steps(target, a.python)
    _out(f"Build the patched Fourier into {target} (clone, {len(fourier.list_patches())} patches, uv sync with CLAP):")
    for s in steps:
        _out("  $ " + " ".join(fourier._quote(x) for x in s))
    _out(f"Then set in your config:  [fourier] command = \"{target}/.venv/bin/fourier\"")
    if a.dry_run:
        _out("(dry run: nothing run)")
        return 0
    if target.exists():
        raise UserError(f"{target} already exists; choose an empty path")
    for s in steps:
        r = subprocess.run(s)
        if r.returncode:
            raise UserError(f"step failed ({r.returncode}): {' '.join(s)}")
    return 0


# ----------------------------------------------------------------------------- export

def cmd_export_profiles(cfg, a) -> int:
    from sample_shepherd.export import profiles
    dirs = profiles.search_dirs(cfg)
    for pid, name, path in profiles.list_profiles(dirs):
        _out(f"{pid:22} {name}  ({path})")
    return 0


def cmd_export_render(cfg, a) -> int:
    from sample_shepherd.export import profiles
    from sample_shepherd.organize import fourier
    dirs = profiles.search_dirs(cfg)
    if profiles.find(a.profile, dirs) is None and a.profile not in profiles.BASE_FACTS:
        raise UserError(f"unknown profile {a.profile!r}; see `sample-shepherd export profiles`")
    cfg.fourier_env.setdefault("FOURIER_DEVICES", str(dirs[0]))
    args = ["render", a.profile]
    if a.stems:
        _use_stems_build(cfg)
    master = a.master or (str(cfg.stems_master) if a.stems else None)
    if master:
        args += ["--from", master]
    if a.out:
        args += ["--out", a.out]
    return fourier.run(cfg, *args, *a.args, dry_run=a.dry_run)


def cmd_export_kits(cfg, a) -> int:
    from sample_shepherd.export import kits
    from sample_shepherd.organize import library
    render, out = Path(a.render).expanduser(), Path(a.out).expanduser()
    db = Path(a.db).expanduser() if a.db else cfg.work_dir / "library.sqlite"
    if not render.is_dir():
        raise UserError(f"{a.render} is not a folder")
    if out.resolve() == render.resolve() or render.resolve() in out.resolve().parents:
        raise UserError(f"--out {out} is inside {render}, which is only read; give a folder outside it")
    if out.exists() and any(out.iterdir()):     # checked here too, so a dry run says so
        raise UserError(f"{out} isn't empty; give a new folder (kits are never written over)")
    try:
        samples, unmatched = kits.render_samples(render, library.samples(db))
        picks = kits.pick(samples, a.choices)
    except ValueError as e:
        raise UserError(str(e)) from None
    genres = kits.genres_of(samples)
    if not genres:
        raise UserError(f"no sample in {db} has a genre tag; index the master with "
                        f"`library index MASTER --genres FILE` first")
    if unmatched:
        _out(f"{unmatched} render files left out: no single index row by category and name "
             f"(slices, Fourier's own kits, files that share a name)")
    for genre in genres:
        mine = [p for p in picks if p.genre == genre]
        found = [p for p in mine if p.sample]
        n_packs = len({s.pack for s in samples if genre in s.genres})
        _out(f"{genre}: {len(found)} of {len(mine)} sounds, from {n_packs} packs")
        for p in mine:
            if a.dry_run or a.verbose:
                _out(f"  {p.slot:2} {p.role:6} {p.choice + 1} "
                     + (f"{p.sample.rel}  [{p.sample.pack}]" if p.sample else "(none in these packs)"))
        missing = sorted({p.role for p in mine if not p.sample}, key=[r[0] for r in kits.ROLES].index)
        if missing and not (a.dry_run or a.verbose):
            _out(f"  short of: {', '.join(missing)}")
    size = sum(p.sample.size for p in picks if p.sample)
    count = sum(1 for p in picks if p.sample)
    a.events.summary.update(kits=len(genres), files=count, bytes=size)
    if a.dry_run:
        _out(f"(dry run) would copy {count} files, {fmt_bytes(size)}, to {out / kits.TOP}")
        return 0
    kits.write(picks, render, out)
    _out(f"copied {count} files, {fmt_bytes(size)}, to {out / kits.TOP}; picks listed in {out / 'kits.csv'}")
    _out(f"next: sample-shepherd plan --export {out} --folders {kits.TOP} ...")
    return 0


def _song_kit_lists(a) -> dict[str, list[Path]]:
    """Each kit's name and songs: from --kits FILE, or the songs and --name on the command line."""
    import tomllib
    if a.kits:
        if a.songs or a.name:
            raise UserError("give either --kits FILE or songs with --name, not both")
        try:
            data = tomllib.loads(Path(a.kits).expanduser().read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as e:
            raise UserError(f"--kits {a.kits}: {e}") from None
        bad = [k for k, v in data.items() if not (isinstance(v, list) and v and all(isinstance(x, str) for x in v))]
        if not data or bad:
            raise UserError(f"--kits {a.kits}: each line is NAME = [\"song or folder\", ...]"
                            + (f" (not: {', '.join(bad)})" if bad else ""))
        lists = {k.strip(): [Path(x).expanduser() for x in v] for k, v in data.items()}
        where = f"--kits {a.kits}: kit"
        # the Mac's and the device's folders ignore case, so Henzo and henzo would share one
        seen: dict[str, str] = {}
        for k in data:
            if (key := k.strip().casefold()) in seen:
                raise UserError(f"{where}s {seen[key]!r} and {k!r} would be one folder; give them different names")
            seen[key] = k
    elif a.songs and a.name:
        lists, where = {a.name.strip(): [Path(x).expanduser() for x in a.songs]}, "--name"
    else:
        raise UserError("give songs with --name, or --kits FILE")
    from sample_shepherd.ingest import pipeline
    for name in lists:
        if not name or name != pipeline.safe(name):
            raise UserError(f"{where} {name!r}: use letters, numbers and spaces (it's a folder on the device)")
    return lists


def cmd_export_song_kits(cfg, a) -> int:
    from sample_shepherd.export import kits, song_kits
    from sample_shepherd.ingest import pipeline
    from sample_shepherd.organize import library, manifest
    render, out = Path(a.render).expanduser(), Path(a.out).expanduser()
    db = Path(a.db).expanduser() if a.db else cfg.work_dir / "library.sqlite"
    cache = cfg.work_dir / "reference"
    lists = _song_kit_lists(a)
    if a.vary and not a.kits:
        raise UserError("--vary works across kits: give it with --kits FILE")
    if not 1 <= a.choices <= 26 or a.hits < 1:      # before any song is split
        raise UserError("--choices must be 1 to 26 and --hits at least 1")
    if not render.is_dir():
        raise UserError(f"{a.render} is not a folder")
    if out.resolve() == render.resolve() or render.resolve() in out.resolve().parents:
        raise UserError(f"--out {out} is inside {render}, which is only read; give a folder outside it")
    if out.exists() and any(out.iterdir()):
        raise UserError(f"{out} isn't empty; give a new folder (kits are never written over)")
    try:
        songs = {name: pipeline.find_sources(paths) for name, paths in lists.items()}
        samples, unmatched = kits.render_samples(render, library.samples(db))
        by_source = song_kits.sources(Path(library.root(db)))
        roots = [Path(r).expanduser() for r in manifest.load(Path(library.root(db)))[1]]
    except (ValueError, FileNotFoundError) as e:
        raise UserError(str(e)) from None
    if empty := [name for name, found in songs.items() if not found]:
        raise UserError(f"no songs found for {', '.join(empty)} (wav, aif, flac or mp3)")
    every = list(dict.fromkeys(s for found in songs.values() for s in found))
    for song in every:
        if cache.resolve() in song.resolve().parents:
            raise UserError(f"{song} is in the reference cache {cache}; give the song itself")
    # The cache holds the songs' stems and hits: inside a library or stems folder, the next
    # organize would take them in as samples.
    for r in roots + ([cfg.ingest.stems_dir] if cfg.ingest.stems_dir else []):
        if _inside(r, cache) or _inside(cache, r):
            raise UserError(f"the reference cache {cache} and the library or stems folder {r} must not "
                            f"contain each other (song stems would end up as samples); set work_dir elsewhere")
    try:
        song_kits.check_fourier(cfg)
    except RuntimeError as e:
        raise UserError(str(e)) from None
    if a.dry_run:
        for name, found in songs.items():
            _out(f"  {name}: " + ", ".join(s.name for s in found))
        _out(f"(dry run) would split {len(every)} songs into stems (kept in {cache}, never in a library), "
             f"cut up to {a.hits} hits from each stem, find the closest sounds in {render} and copy "
             f"up to {16 * a.choices} of them per kit to {out / song_kits.TOP}/<name> ({len(songs)} kits)")
        secs = sum(pipeline.estimate(s, cfg.ingest.model, cfg.ingest.runner)[0] for s in every)
        _out(f"about {fmt_duration(secs)} at most (splitting is most of it; songs already split are quicker)")
        return 0
    by_song: dict[Path, list[Path]] = {}
    for i, song in enumerate(every, 1):
        _out(f"[{i}/{len(every)}] {song.name}")
        by_song[song] = []
        try:
            stems = song_kits.stems_for(song, cache, model=cfg.ingest.model, runner=cfg.ingest.runner)
            for wav in stems.values():
                by_song[song] += song_kits.cut_hits(wav, wav.parent.parent / "hits",
                                                    song_kits.essentia_onsets(wav), a.hits)
        except Exception as e:      # one bad song shouldn't lose the others' hits
            _out(f"  skipped: {e}")
    hits = list(dict.fromkeys(h for found in by_song.values() for h in found))
    if not hits:
        raise UserError("no hits found in any song")
    _out(f"searching the library for {len(hits)} hits (Fourier, CLAP)")
    try:
        results = dict(zip(hits, song_kits.fourier_search(cfg)(hits, song_kits.SEARCH_TOP)))
        stem = {h: song_kits.stem_of(h) for h in hits}
        # only across kits: within one, it would just favour kicks like a few of its hits
        hub = (song_kits.hub_penalty(list(results.values()), list(stem.values()), by_source, samples,
                                     ("KICKS", *a.vary)) if len(songs) > 1 else None)
        ok = song_kits.usable(render)
        picks = []
        for name, found in songs.items():
            mine = list(dict.fromkeys(h for s in found for h in by_song[s]))
            res, st = [results[h] for h in mine], [stem[h] for h in mine]
            picks += song_kits.pick(name, samples, song_kits.scores(res, st, by_source, samples, ok, hub),
                                    a.choices, song_kits.fill_scores(res, st, by_source, samples, ok, hub))
    except (RuntimeError, ValueError) as e:
        raise UserError(str(e)) from None
    matched, in_master, in_render = song_kits.traced(list(results.values()), by_source, samples)
    _out(f"{matched} library sounds matched; {in_master} are in the master, {in_render} in this render")
    if unmatched:
        _out(f"{unmatched} render files left out: no single index row by category and name")
    if not matched:
        raise UserError("Fourier found no library sounds like these hits: is its CLAP index built "
                        "(`fourier build`)?")
    if not in_render:
        raise UserError("none of Fourier's matches are in this render: "
                        + ("the paths in Fourier's index differ from the master's manifest.json (a symlinked "
                           "library folder, or accented names stored differently?)" if not in_master else
                           f"is {render} rendered from the master {library.root(db)}?"))
    for name in songs:
        mine = [p for p in picks if p.genre == name]
        _out(f"{name}: {sum(1 for p in mine if p.sample)} of {len(mine)} sounds")
        for p in mine:
            if a.verbose:
                _out(f"  {p.slot:2} {p.role:6} {p.choice + 1} "
                     + (f"{p.sample.rel}  [{p.sample.pack}]" if p.sample else "(nothing close)"))
    found = [p for p in picks if p.sample]
    size = kits.write(picks, render, out)
    a.events.summary.update(kits=len(songs), files=len(found), bytes=size)
    _out(f"copied {len(found)} files, {fmt_bytes(size)}, to {out / song_kits.TOP}; "
         f"picks listed in {out / 'kits.csv'}")
    _out(f"next: sample-shepherd plan --export {out} --folders {song_kits.TOP} ...")
    return 0


def cmd_export_stems_layout(cfg, a) -> int:
    import json
    from sample_shepherd.export import song_kits, stems_layout
    render, out = Path(a.render).expanduser(), Path(a.out).expanduser()
    master = Path(a.master).expanduser() if a.master else cfg.stems_master
    if not render.is_dir():
        raise UserError(f"{a.render} is not a folder")
    if not (master / "manifest.json").is_file():
        raise UserError(f"no manifest.json in {master}; give the stems master with --master")
    _use_stems_build(cfg)
    stems_dir = cfg.ingest.stems_dir
    for src in (render, master, stems_dir):     # all only read
        if out.resolve() == src.resolve() or src.resolve() in out.resolve().parents:
            raise UserError(f"--out {out} is inside {src}, which is only read; give a folder outside it")
    if out.exists() and any(out.iterdir()):
        raise UserError(f"{out} isn't empty; give a new folder")
    loops, missing = stems_layout.loops(json.loads((master / "manifest.json").read_text()), render)
    if missing:
        _out(f"{missing} manifest entries left out: no single file of that name in the render")
    try:
        song_kits.check_fourier(cfg)
        kind_of, unscored = stems_layout.kinds(loops, stems_dir, stems_layout.fourier_text_search(cfg))
    except RuntimeError as e:
        raise UserError(str(e)) from None
    if unscored:
        _out(f"{unscored} drum or other loops got no CLAP score and went to BREAKS or OTHER")
    vocals = stems_layout.vocal_loops(stems_dir, a.vocals, skip={lp.src for lp in loops})
    vnames = stems_layout.vocal_names(vocals)
    _err(f"measuring brightness of {len(loops) + len(vocals)} loops")
    bright = {Path(lp.render).name: stems_layout.brightness(render / lp.render) for lp in loops}
    bright.update({n: stems_layout.brightness(f) for n, f in zip(vnames, vocals)})
    placed = stems_layout.place(loops, kind_of, {"vocals": vnames}, bright)
    vocal_others = [Path(p.rel).name for p in placed if p.kind == "vocals"]
    try:
        stems_layout.check_paths(placed, vocals, bright)
    except ValueError as e:
        raise UserError(str(e)) from None
    from collections import Counter
    counts = Counter(stems_layout.FOLDERS[p.kind] for p in placed)
    counts[stems_layout.FOLDERS["vocals"]] += len(vocals)
    for folder, n in sorted(counts.items()):
        _out(f"  {folder}: {n}")
    a.events.summary.update(files=len(placed) + len(vocals))
    if a.dry_run:
        _out(f"(dry run) would copy {len(placed)} loops and convert {len(vocals)} vocal loops into {out / stems_layout.TOP}")
        return 0
    try:
        size = stems_layout.write(placed, render, out)
        stems_layout.write_vocals(vocals, stems_dir, out, others=vocal_others, bright=bright)
    except (ValueError, RuntimeError) as e:
        raise UserError(str(e)) from None
    _out(f"copied {len(placed)} loops ({fmt_bytes(size)}) and {len(vocals)} vocal loops to {out / stems_layout.TOP}; "
         f"list in {out / 'stems.csv'}")
    _out(f"next: sample-shepherd plan --export {out} --folders {stems_layout.TOP} --moves-from OLD_EXPORT ...")
    return 0


def cmd_export_check(cfg, a) -> int:
    from sample_shepherd.export import check, profiles
    prof = profiles.resolve(a.profile, profiles.search_dirs(cfg))
    render = Path(a.render).expanduser()
    if not render.is_dir():
        raise UserError(f"{a.render} is not a folder")
    _out(f"profile {prof.id} ({' -> '.join(prof.chain)}): depth {prof.folder_depth}, "
         f"{prof.files_per_folder or 'any number of'} files a folder, {prof.sample_rate} Hz, {prof.bit_depth}-bit")
    limit = a.max_name_length if a.max_name_length is not None else check.default_name_limit(prof)
    stats, issues = check.check_render(render, prof, max_name_length=limit or None)
    _out(f"{stats['files']} files in {stats['folders']} folders, {stats['wav_checked']} WAV headers read")
    for i in issues:
        a.events.emit("row", kind="issue", path=i.path, problem=i.problem)
    a.events.summary.update(stats, issues=len(issues))
    for i in issues[: a.show]:
        _out(f"  {i.path}: {i.problem}")
    if len(issues) > a.show:
        _out(f"  ... and {len(issues) - a.show} more")
    _out("OK" if not issues else f"{len(issues)} issues")
    return 0 if not issues else 1


# ----------------------------------------------------------------------------- device

def _device(cfg):
    from sample_shepherd.sync.device import get_backend
    return get_backend(cfg)


def _dry_device(cfg, a, *ops: str) -> bool:
    """For a read-only device command's --dry-run: say what would run, touch nothing."""
    if not a.dry_run:
        return False
    for op in ops:
        _out(f"would run: {_device(cfg).describe(op)}")
    _out("(dry run: the device wasn't contacted)")
    return True


def cmd_device_ls(cfg, a) -> int:
    if _dry_device(cfg, a, "list_devices"):
        return 0
    with device_lock(cfg.lock_file):
        devs = _device(cfg).list_devices()
    for d in devs:
        _out(f"{d.number}: {d.name} ({d.id})")
    if not devs:
        _out("no devices found")
    return 0


def cmd_device_info(cfg, a) -> int:
    if _dry_device(cfg, a, "info", "storage"):
        return 0
    with device_lock(cfg.lock_file):
        info = _device(cfg).info()
        storage = _device(cfg).storage()
    for k, v in info.items():
        _out(f"{k}: {', '.join(v) if isinstance(v, list) else v}")
    for s in storage:
        a.events.emit("row", kind="storage", name=s.name, size=s.size, used=s.used, free=s.free)
        _out(f"{s.name}: {fmt_bytes(s.used)} used of {fmt_bytes(s.size)}, {fmt_bytes(s.free)} free")
    if "sample" not in info.get("filesystems", []):
        _out("note: this device has no sample filesystem, so sample sync isn't supported")
    return 0


def cmd_device_listing(cfg, a) -> int:
    from sample_shepherd.sync import listing
    dev = _device(cfg)
    with device_lock(cfg.lock_file):
        if a.dry_run:
            top = dev.ls(a.root)
            _out(f"{a.root}: {sum(e.kind == 'D' for e in top)} folders, {sum(e.kind == 'F' for e in top)} files "
                 f"at the top level")
            _out(f"(dry run: would list everything below it and write {a.out})")
            return 0
        stop = events.watch_for_stop(sys.stdin).is_set if a.events.enabled else (lambda: False)

        def progress(read, found, size):
            a.events.emit("progress", done=read, total=found, bytes=size, eta_s=None)
            if stop():      # between folders; listing only reads, so stopping here loses nothing
                raise StopRequested
            if read % 50 == 0:
                _err(f"{read} folders read")

        rows = listing.collect(dev, a.root, progress=progress)
    listing.write(rows, Path(a.out))
    for r in rows:
        a.events.emit("row", kind="listing", path=r.path, size=r.size, hash=r.hash or "")
    total = sum(r.size or 0 for r in rows)
    a.events.summary.update(files=len(rows), bytes=total, out=a.out)
    _out(f"{len(rows)} files, {total / 1024**3:.2f} GiB -> {a.out}")
    return 0


def cmd_device_rmdir_empty(cfg, a) -> int:
    from sample_shepherd.sync.device import DeviceError, remove_if_empty
    from sample_shepherd.sync.plan import norm
    for f in a.folders:
        if any(part in (".", "..") for part in f.split("/")):
            raise UserError(f"{f}: give the folder's path without . or ..")
        if norm(f) == "/" or any(norm(f) == norm(p) or norm(f).startswith(norm(p) + "/")
                                 or norm(p).startswith(norm(f) + "/") for p in cfg.protected):
            raise UserError(f"{f} is the root or holds a protected folder; refused")
    if not a.dry_run and not a.yes:
        raise UserError("removing folders needs --yes (try --dry-run first)")
    dev = _device(cfg)
    with device_lock(cfg.lock_file):
        for f in a.folders:
            try:
                _out(remove_if_empty(dev, "/" + f.strip("/"), a.dry_run))
            except DeviceError as e:
                raise UserError(f"{f}: {e}; nothing more removed") from None
    return 0


# ----------------------------------------------------------------------------- recordings

def _recordings_cfg(cfg):
    rec = cfg.recordings
    if not rec.device_dir or not rec.local_dir:
        raise UserError("set [recordings] device_dir and local_dir in the config (see docs/cli/recordings.md)")
    return rec


def cmd_recordings_copy(cfg, a) -> int:
    from sample_shepherd.sync import recordings
    rec = _recordings_cfg(cfg)
    dev = _device(cfg)
    try:
        with device_lock(cfg.lock_file):
            if a.if_connected and not any(d.number == cfg.device_id for d in dev.list_devices()):
                _out("no device connected; nothing to copy")
                return 0
            recordings.copy_new(dev, rec.device_dir, rec.sorted_dir, rec.local_dir, a.dry_run,
                                cfg.transfer, out=_out)
    except DeviceBusy:
        if not a.if_connected:
            raise
        _out("the device is busy (another sample-shepherd command is using it); trying again next time")
        return 0
    return 0


def _check_fresh_backup(backups: Path | None) -> None:
    """Moves should keep projects working, but that's from users' reports, not Elektron, so
    a real sort wants every project backed up today first."""
    from sample_shepherd.sync import projects
    if backups is None:
        raise UserError("moving recordings needs --backups DIR: a `projects backup` made in the last day")
    found, total, problems = projects.completeness(backups)
    if problems:
        raise UserError(f"{backups}: not a complete project backup ({problems[0]})")
    age = dt.datetime.now().timestamp() - (backups / projects.SLOTS_FILE).stat().st_mtime
    if age > 24 * 3600:
        raise UserError(f"{backups} is {fmt_duration(age)} old; run `projects backup` again first")


def cmd_recordings_sort(cfg, a) -> int:
    from sample_shepherd.sync import recordings
    rec = _recordings_cfg(cfg)
    if not a.dry_run and not a.yes:
        raise UserError("moving recordings needs --yes (try --dry-run first, and back up projects)")
    if not a.dry_run:
        _check_fresh_backup(Path(a.backups).expanduser() if a.backups else None)
    dev = _device(cfg)
    with device_lock(cfg.lock_file):
        moves = recordings.plan_moves(dev, rec.device_dir, rec.sorted_dir, rec.local_dir, Path(a.master).expanduser())
        go = [m for m in moves if m.to]
        est = estimate_seconds(0, len(go), cfg.transfer.bytes_per_second, cfg.transfer.seconds_per_call)
        _out(f"{len(go)} recordings to move into {rec.sorted_dir} (about {fmt_duration(est)}; "
             f"nothing is uploaded or deleted), {len(moves) - len(go)} stay")
        for m in moves:
            _out(f"  {m.device_path} -> {m.to}" if m.to else f"  {m.device_path} stays: {m.reason}")
        if a.dry_run or not go:
            return 0
        _out("moving:")
        n = recordings.apply_moves(dev, moves, out=_out)
    _out(f"moved {n} recordings")
    return 0


# ----------------------------------------------------------------------------- projects

def cmd_projects_ls(cfg, a) -> int:
    if _dry_device(cfg, a, "list_projects"):
        return 0
    with device_lock(cfg.lock_file):
        slots = _device(cfg).list_projects()
    for s in slots:
        size = fmt_bytes(s.size) if s.size is not None else "?"
        _out(f"{s.slot:>5}  {s.name:32} {size}{'' if s.valid else '  (no data)'}")
    return 0


def cmd_projects_backup(cfg, a) -> int:
    from sample_shepherd.sync import projects
    dev = _device(cfg)
    out = Path(a.out) if a.out else cfg.work_dir / "backups" / dt.date.today().isoformat()
    with device_lock(cfg.lock_file):
        slots = [s for s in dev.list_projects() if s.valid or s.size]
        if not a.dry_run and not a.slots:
            # every slot the device has, so `projects used` can tell a complete backup
            write_csv(out / projects.SLOTS_FILE, projects.SLOTS_HEADER,
                      ([s.slot, s.name, "" if s.size is None else s.size] for s in slots))
        if a.slots:
            slots = [s for s in slots if s.slot in set(a.slots)]
        todo = [s for s in slots if not (out / projects.slot_folder(s.slot)).is_dir()]
        size = sum(s.size or 0 for s in todo)
        est = estimate_seconds(size, len(todo), cfg.transfer.bytes_per_second, cfg.transfer.seconds_per_call)
        _out(f"{len(slots)} projects; {len(slots) - len(todo)} already backed up in {out}; "
             f"to back up: {len(todo)} ({fmt_bytes(size)}, about {fmt_duration(est)})")
        for s in todo:
            _out(f"  slot {s.slot}: {s.name} -> {out / projects.slot_folder(s.slot)}/")
        if a.dry_run or not todo:
            return 0
        index = []
        try:
            for s in todo:
                # download into <slot>.part and rename when complete, so a stopped backup never
                # leaves a half-written project that a rerun would count as done
                final = out / projects.slot_folder(s.slot)
                part = final.with_name(final.name + ".part")
                if part.exists():
                    import shutil
                    shutil.rmtree(part)
                tmp = dev.download_project(s.slot, part)
                part.rename(final)
                f = final / tmp.name
                index.append([s.slot, s.name, str(f.relative_to(out)), f.stat().st_size, projects.sha256(f)])
                _out(f"  slot {s.slot}: {f.name} ({fmt_bytes(f.stat().st_size)})")
        finally:
            if index:
                idx = out / "backup-index.csv"
                old = []
                if idx.exists():
                    from sample_shepherd.util import read_csv
                    old = [[r["slot"], r["name"], r["file"], r["size"], r["sha256"]] for r in read_csv(idx)]
                write_csv(idx, ["slot", "name", "file", "size", "sha256"], old + index)
    _out(f"backed up {len(index)} projects; index: {out / 'backup-index.csv'}")
    _out("Copy this folder somewhere off this disk too. Never test a backup by restoring it to the device.")
    return 0


def cmd_projects_used(cfg, a) -> int:
    from sample_shepherd.sync import projects
    try:
        used, files = projects.used_samples(Path(a.backups))
    except ValueError as e:
        raise UserError(str(e)) from None
    if not files:
        raise UserError(f"no project backups found under {a.backups}")
    found, expected, problems = projects.completeness(Path(a.backups))
    for p in problems:
        _out(f"  {p}")
    if problems and not a.allow_partial:
        raise UserError("this backup may not hold every project, and samples only a missing project "
                        "uses would look deletable. Finish the backup (`projects backup` again), or "
                        "pass --allow-partial if you're sure it's complete")
    slots = f"{found} of {expected} slots" if expected is not None else "slot count unknown"
    _out(f"{len(files)} project files ({slots}) use {len(used)} distinct samples")
    if a.dry_run:
        _out(f"(dry run: would write {a.out})")
        return 0
    write_csv(Path(a.out), projects.USED_HEADER, projects.used_rows(used))
    _out(f"-> {a.out}")
    return 0


# ----------------------------------------------------------------------------- plan / sync

def cmd_plan(cfg, a) -> int:
    from sample_shepherd.sync import listing, plan, projects
    used = projects.load_used(Path(a.used).expanduser()) if a.used else None
    replace = plan.load_replace(Path(a.replace)) if a.replace else None
    renamed = None
    if a.masters:
        from sample_shepherd.organize import manifest
        try:
            (old, _), (new, _) = (manifest.load(Path(p).expanduser()) for p in a.masters)
        except ValueError as e:
            raise UserError(str(e)) from None
        renamed = manifest.renames(old, new)
    try:
        rows = plan.make_plan(listing.load(Path(a.listing)), used, Path(a.export).expanduser() if a.export else None,
                              a.folders, a.dest, a.prune, replace, cfg.protected, renamed,
                              moves_from=Path(a.moves_from).expanduser() if a.moves_from else None)
    except plan.PlanError as e:
        raise UserError(str(e)) from None
    rows = plan.ordered(rows)
    _out(plan.summarize(rows, cfg.transfer))
    _emit_plan_rows(a, rows)
    a.events.summary.update(plan.totals(rows, cfg.transfer), out=None if a.dry_run else a.out)
    if a.dry_run:
        _out(f"(dry run: would write {a.out})")
        return 0
    plan.write_plan(rows, Path(a.out))
    _out(f"plan -> {a.out}  (read it, edit it if you like, then `sample-shepherd sync --plan {a.out}`)")
    return 0


def _emit_plan_rows(a, rows) -> None:
    for i, r in enumerate(rows, 1):
        a.events.emit("row", kind="plan", id=i, action=r.action, device_path=r.device_path,
                      local_path=r.local_path, size=r.size, reason=r.reason, hash=r.hash, to=r.to)


def cmd_plan_edit(cfg, a) -> int:
    from sample_shepherd.sync import plan
    if not a.exclude and not a.include:
        raise UserError("nothing to do: give --exclude and/or --include with row ids")
    both = set(a.exclude or []) & set(a.include or [])
    if both:
        raise UserError(f"rows both excluded and included: {', '.join(map(str, sorted(both)))}")
    path = Path(a.plan)
    rows = plan.load_plan(path)
    try:
        plan.set_excluded(rows, a.exclude or [], True)
        plan.set_excluded(rows, a.include or [], False)
    except plan.PlanError as e:
        raise UserError(f"{path}: {e}") from None
    _out(plan.summarize(rows, cfg.transfer))
    _emit_plan_rows(a, rows)
    a.events.summary.update(plan.totals(rows, cfg.transfer), out=None if a.dry_run else str(path))
    if a.dry_run:
        _out(f"(dry run: would rewrite {path})")
        return 0
    plan.save_plan(rows, path)
    _out(f"plan -> {path}")
    return 0


def cmd_sync(cfg, a) -> int:
    from sample_shepherd.sync import plan, projects, run
    rows = plan.load_plan(Path(a.plan))
    used = projects.load_used(Path(a.used)) if a.used else None
    do_delete = not a.no_delete
    deletes = [r for r in rows if r.action == "delete"]
    _out(plan.summarize(rows if do_delete else [r for r in rows if r.action != "delete"], cfg.transfer))
    if a.dry_run:
        _out("(dry run: nothing sent to the device)")
        return 0
    if deletes and do_delete:
        if not a.yes:
            for r in deletes[:20]:
                _out(f"  delete {r.device_path}  ({r.reason})")
            if len(deletes) > 20:
                _out(f"  ... and {len(deletes) - 20} more (see {a.plan})")
            raise UserError(f"this plan deletes {len(deletes)} files from the device: rerun with --yes "
                            f"to go ahead, or --no-delete to only upload")
        if not used:
            raise UserError("deleting needs --used (the CSV from `projects used`), checked again before each delete")
    if any(r.action == "rename" for r in rows) and not used:
        raise UserError("renaming needs --used (the CSV from `projects used`), checked again before each rename")
    log = Path(a.log) if a.log else Path(a.plan).with_name(Path(a.plan).stem + "-log.csv")
    stop = events.watch_for_stop(sys.stdin).is_set if a.events.enabled else (lambda: False)

    def progress(done, total, sent, eta_s):
        a.events.emit("progress", done=done, total=total, bytes=sent, eta_s=eta_s)

    with device_lock(cfg.lock_file):
        try:
            stats = run.run_sync(_device(cfg), rows, log, used, do_delete, out=_out, protected=cfg.protected,
                                 stop=stop, progress=progress)
        except run.SyncStopped as e:
            raise UserError(str(e)) from None
    a.events.summary.update(stats, log=str(log))
    _out("done: " + ", ".join(f"{k} {v}" for k, v in stats.items()) + f"  (log: {log})")
    return 1 if stats["failed"] else 0


# ----------------------------------------------------------------------------- volca

def _volca(cfg, a):
    from sample_shepherd.sync import volca
    from sample_shepherd.sync.elektron import ElektronDevice
    if a.device:
        return volca.VolcaSample2(cfg.elektroid_cli, a.device)
    found = volca.find_volca(ElektronDevice(cli=cfg.elektroid_cli).list_devices())
    if not found:
        raise UserError("no Volca Sample found by `elektroid-cli ld`: connect the Volca Sample 2 "
                        "over USB, or pass --device")
    return volca.VolcaSample2(cfg.elektroid_cli, found.number)


def cmd_volca_ls(cfg, a) -> int:
    with device_lock(cfg.lock_file):
        dev = _volca(cfg, a)
        slots, storage = dev.slots(), dev.storage()
    for s in slots:
        if not s.empty:
            _out(f"{s.number:>3}  {s.name:24}  {fmt_bytes(s.size) if s.size is not None else '?'}")
    _out(f"{sum(s.empty for s in slots)} empty slots, {fmt_bytes(sum(x.free for x in storage))} free")
    return 0


def cmd_volca_upload(cfg, a) -> int:
    from sample_shepherd.sync import volca
    files = volca.collect_files([Path(p).expanduser() for p in a.inputs])
    if not files:
        raise UserError("no WAV files in what you gave")
    stop = events.watch_for_stop(sys.stdin).is_set if a.events.enabled else (lambda: False)
    with device_lock(cfg.lock_file):
        dev = _volca(cfg, a)
        free = sum(s.free for s in dev.storage())
        plan = volca.plan_uploads(files, dev.slots(), free)
        for f, n in plan.conflicts:
            _out(f"left alone: slot {n} has another sample named {volca.volca_name(f)!r} ({f}); "
                 f"clear that slot on the Volca or rename the file to upload it")
        if plan.already:
            _out(f"{len(plan.already)} already on the Volca, skipped")
        for u in plan.uploads:
            _out(f"slot {u.slot} <- {u.name}  ({fmt_bytes(u.bytes)}, {u.path})")
        total = sum(u.bytes for u in plan.uploads)
        secs = estimate_seconds(total, len(plan.uploads), cfg.transfer.bytes_per_second, cfg.transfer.seconds_per_call)
        _out(f"{len(plan.uploads)} to upload, {fmt_bytes(total)} of {fmt_bytes(free)} free, "
             f"estimated {fmt_duration(secs)}")
        if a.dry_run:
            _out("(dry run: nothing sent to the Volca)")
            return 0
        sent = 0
        for i, u in enumerate(plan.uploads, 1):
            if stop():      # between uploads; a rerun skips what's already there
                raise StopRequested
            dev.upload(u.path, u.slot)
            sent += u.bytes
            a.events.emit("progress", done=i, total=len(plan.uploads), bytes=sent, eta_s=None)
    a.events.summary.update(uploaded=len(plan.uploads), already=len(plan.already), left_alone=len(plan.conflicts))
    _out(f"done: {len(plan.uploads)} uploaded")
    return 0


# ----------------------------------------------------------------------------- eval

def _labels_path(a) -> Path:
    from sample_shepherd.evaluate import labels
    return Path(a.labels).expanduser() if a.labels else labels.bundled_labels()


def _thresholds(specs: list[str] | None) -> dict[str, float]:
    out = {}
    for s in specs or []:
        name, sep, val = s.partition("=")
        try:
            out[name] = float(val)
        except ValueError:
            sep = ""
        if not sep or not name:
            raise UserError(f"--fail-under takes SYSTEM=ACCURACY, e.g. rules=0.8 (got {s!r})")
    return out


def cmd_eval_categories(cfg, a) -> int:
    from sample_shepherd.evaluate import labels as lab_mod, report
    path = _labels_path(a)
    labs = lab_mod.load_labels(path)
    if a.provenance:
        labs = [x for x in labs if x.provenance in a.provenance]
    if not labs:
        raise UserError(f"no labels to evaluate in {path}" + (f" with provenance {a.provenance}" if a.provenance else ""))
    floors = _thresholds(a.fail_under)
    results = report.run(labs, a.baselines if a.baselines is not None else list(report.BASELINES),
                         [Path(p).expanduser() for p in a.predictions or []])
    _out(f"label file: {path}")
    _out(report.format_report(labs, results, a.detail, a.show))
    if a.json:
        if a.dry_run:
            _out(f"(dry run: would write {a.json})")
        else:
            Path(a.json).expanduser().parent.mkdir(parents=True, exist_ok=True)
            Path(a.json).expanduser().write_text(report.results_json(labs, results), encoding="utf-8")
            _out(f"wrote {a.json}")
    failed = []
    for name, floor in floors.items():
        r = next((r for r in results if r.system == name), None)
        if r is None:
            raise UserError(f"--fail-under names {name!r}, which wasn't evaluated")
        if r.accuracy < floor:
            failed.append(f"{name} accuracy {r.accuracy:.2f} < {floor:.2f}")
    if failed:
        _err("below the floor: " + "; ".join(failed))
        return 1
    return 0


def cmd_eval_import(cfg, a) -> int:
    from sample_shepherd.evaluate import labels as lab_mod
    target = Path(a.labels).expanduser()
    new, skipped = lab_mod.labels_from_ratings(Path(a.ratings).expanduser(), a.root)
    existing = lab_mod.load_labels(target) if target.exists() else []
    merged, added, changed, confirmed = lab_mod.merge(existing, new)
    _out(f"{len(new)} labels from {a.ratings}: {added} new, {changed} relabeled and {confirmed} confirmed "
         f"by a human rating, {len(new) - added - changed - confirmed} already there; {len(skipped)} rows skipped")
    for s in skipped[:a.show]:
        _out(f"  skipped {s}")
    if len(skipped) > a.show:
        _out(f"  ... and {len(skipped) - a.show} more")
    if a.dry_run:
        _out(f"(dry run: would write {len(merged)} labels to {target})")
        return 0
    lab_mod.write_labels(target, merged)
    _out(f"wrote {target} ({len(merged)} labels)")
    return 0


def cmd_eval_sample(cfg, a) -> int:
    from sample_shepherd.evaluate import labels as lab_mod, report
    known = _labels_path(a)
    exclude = lab_mod.load_labels(known) if known.exists() else []
    rows = report.sample_sheet(Path(a.manifest).expanduser(), a.per_category, a.seed, exclude)
    out = Path(a.out).expanduser()
    if out.exists():
        raise UserError(f"{out} already exists; it may hold your labels. Choose another --out")
    _out(f"{len(rows)} samples to label ({a.per_category} per category at most, seed {a.seed})")
    if a.dry_run:
        _out(f"(dry run: would write {out})")
        return 0
    write_csv(out, ["path", "category", "provenance", "note"], [[r[k] for k in ("path", "category", "provenance", "note")] for r in rows])
    _out(f"wrote {out}. Listen to each, fill in category, then: sample-shepherd eval categories --labels {out}")
    return 0


# ----------------------------------------------------------------------------- library

def _library_tags(root: Path, genres_file: str | None) -> dict[str, set[str]] | None:
    """Tags from the library's manifest.json (a Fourier master's), or None when it has none."""
    import json
    from sample_shepherd.organize import manifest, tags
    man_path = root / "manifest.json"
    if not man_path.is_file():
        if genres_file:
            raise UserError(f"--genres needs a Fourier master: no manifest.json in {root}")
        return None
    try:
        manifest.load(man_path)    # checks its shape
        genres = tags.load_genres(Path(genres_file).expanduser()) if genres_file else None
        man = json.loads(man_path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise UserError(str(e)) from None
    if genres:
        for pack in sorted(set(genres.packs) - tags.packs(man)):
            _err(f"warning: [packs] {pack!r} isn't a pack in {man_path}; check the spelling")
    return tags.from_manifest(man, genres)


def cmd_library_index(cfg, a) -> int:
    from sample_shepherd.organize import library
    root = Path(a.library).expanduser()
    db = Path(a.db).expanduser() if a.db else cfg.work_dir / "library.sqlite"
    ratings = library.load_ratings(Path(a.ratings).expanduser()) if a.ratings else None
    tags = _library_tags(root, a.genres)
    ch = library.scan(root, db)
    c = ch.counts()
    rated = f", {len(ratings.keys() & ch.stats.keys())} rated" if ratings is not None else ""
    if tags is not None:
        rated += f", {len(tags.keys() & ch.stats.keys())} tagged"
    a.events.summary.update(c, db=str(db))
    if a.dry_run:
        for s in ch.skipped:
            _err(f"would skip {s}")
        _out(f"{len(ch.add)} to add, {len(ch.update)} to update, {ch.unchanged} unchanged, "
             f"{len(ch.remove)} to remove, {len(ch.skipped)} unreadable{rated}; "
             f"{fmt_bytes(ch.bytes_to_read)} to read")
        _out(f"(dry run: would write {db})")
        return 0

    def progress(done, total, read, eta_s):
        a.events.emit("progress", done=done, total=total, bytes=read, eta_s=eta_s)

    stop = events.watch_for_stop(sys.stdin).is_set if a.events.enabled else (lambda: False)
    c = library.index(root, db, ch, ratings, tags, not a.genres, progress, stop)
    a.events.summary.update(c)
    for s in ch.skipped:
        _err(f"skipped {s}")
    _out(f"{c['added']} added, {c['updated']} updated, {c['unchanged']} unchanged, "
         f"{c['removed']} removed, {c['skipped']} skipped (unreadable){rated} -> {db}")
    return 0


def cmd_library_ls(cfg, a) -> int:
    from sample_shepherd.organize import library
    db = Path(a.db).expanduser() if a.db else cfg.work_dir / "library.sqlite"
    n = 0
    from sample_shepherd.organize.tags import matches
    rows = (r for r in library.samples(db) if all(matches(r["tags"], t) for t in a.tag))
    for n, r in enumerate(rows, 1):
        a.events.emit("row", kind="sample", **r)
        if not a.events.enabled:
            dur = f"{r['duration']:.2f}s" if r["duration"] is not None else "-"
            _out(f"{r['path']}\t{r['category'] or '-'}\t{dur}\t{str(r['channels']) + 'ch' if r['channels'] else '-'}\t"
                 f"{r['rating'] or '-'}\t{fmt_bytes(r['size'])}\t{' '.join(r['tags']) or '-'}")
    a.events.summary.update(samples=n, root=library.root(db))
    _err(f"{n} samples in {db}")
    return 0


# ----------------------------------------------------------------------------- parser

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="sample-shepherd", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"sample-shepherd {__version__}")
    ap.add_argument("--config", help="config file (default: see `sample-shepherd config show`)")
    ap.add_argument("--work-dir", help="where backups and logs go by default")
    ap.add_argument("--device", help="device number (from `sample-shepherd device ls`)")
    ap.add_argument("--elektroid-cli", help="path to elektroid-cli")
    ap.add_argument("--json", dest="json_events", action="store_true",
                    help="write JSON events to stdout, one per line, and human text to stderr")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="command")

    def add(parent, name, fn, help, dry=False):
        p = parent.add_parser(name, help=help, description=help)
        p.set_defaults(fn=fn)
        if dry:
            p.add_argument("--dry-run", action="store_true", help="show what would happen; change nothing")
        return p

    c = sub.add_parser("config", help="show the settings in effect").add_subparsers(dest="sub", required=True)
    add(c, "show", cmd_config_show, "print the settings in effect")
    p = add(c, "init", cmd_config_init, "write a starter config file to edit", dry=True)
    p.add_argument("--path", help="where to write it (default: ~/.config/sample-shepherd/config.toml)")

    p = add(sub, "ingest", cmd_ingest,
            "purchased tracks -> tagged stems and loops in [ingest] stems_dir (resumable)", dry=True)
    p.add_argument("paths", nargs="*", help="files or folders to ingest, only read (default: [ingest] inbox)")

    o = sub.add_parser("organize", help="curate a library with Fourier Samples").add_subparsers(dest="sub", required=True)
    add(o, "doctor", cmd_organize_doctor, "check that Fourier is installed and configured")
    p = add(o, "build", cmd_organize_build, "run `fourier build` (with --dry-run: Fourier's own dry run)", dry=True)
    p.add_argument("--stems", action="store_true",
                   help="build the ingested loops ([ingest] stems_dir) into their own master ([ingest] master)")
    p.add_argument("args", nargs="*", help="more arguments for fourier build, after --")
    p = add(o, "diff", cmd_organize_diff, "what a build changed: compare two masters' manifest.json (reads only)")
    p.add_argument("old", help="the master before the build, or a copy of its manifest.json")
    p.add_argument("new", help="the master after the build, or its manifest.json")
    p.add_argument("--show", type=int, default=20, help="changes to print")
    add(o, "patches", cmd_organize_patches, "list our patches to Fourier")
    p = add(o, "install-fourier", cmd_organize_install, "build the patched Fourier our profiles need", dry=True)
    p.add_argument("--dir", required=True, help="where to clone and build it")
    p.add_argument("--python", help="Python for its venv (uv's --python)")

    e = sub.add_parser("export", help="render to targets by device profile").add_subparsers(dest="sub", required=True)
    add(e, "profiles", cmd_export_profiles, "list device profiles")
    p = add(e, "render", cmd_export_render, "render a master for a profile (runs `fourier render`)", dry=True)
    p.add_argument("profile", help="profile name (see `export profiles`)")
    p.add_argument("--from", dest="master", help="the master to render (default: Fourier's config)")
    p.add_argument("--stems", action="store_true",
                   help="render the ingested loops' master ([ingest] master) with their own Fourier home")
    p.add_argument("--out", help="output folder (default: Fourier's config)")
    p.add_argument("args", nargs="*", help="more arguments for fourier render, after --")
    p = add(e, "check", cmd_export_check, "check a render against its profile's limits (reads only)")
    p.add_argument("render", help="the rendered folder to check")
    p.add_argument("--profile", required=True, help="the profile it was rendered with")
    p.add_argument("--show", type=int, default=30, help="issues to print")
    p.add_argument("--max-name-length", type=int,
                   help="flag longer sample names (default: 32 for Elektron profiles; 0 turns it off)")

    p = add(e, "kits", cmd_export_kits,
            "copy 16 slots of one-shots per genre from a render into GENRES/<genre>/ (reads the render and index only)", dry=True)
    p.add_argument("render", help="the rendered folder to pick from, e.g. from `export render` (only read)")
    p.add_argument("--db", help="library index of the master it was rendered from, built with --genres "
                                "(default: <work_dir>/library.sqlite)")
    p.add_argument("--choices", type=int, default=3, help="sounds per slot to pick from by ear (default 3)")
    p.add_argument("--out", required=True, help="new or empty folder to write GENRES/ and kits.csv into")
    p.add_argument("--verbose", action="store_true", help="list every pick (a dry run always does)")

    p = add(e, "song-kits", cmd_export_song_kits,
            "a kit of the library sounds closest to the hits in some songs, into ARTISTS/<name>/ "
            "(the songs are only read, never added to a library)", dry=True)
    p.add_argument("songs", nargs="*", help="songs or folders of songs to match (only read)")
    p.add_argument("--name", help="the kit's folder name, e.g. the artist")
    p.add_argument("--kits", help="TOML file of several kits, NAME = [songs or folders]; built together "
                                  "so each gets kicks of its own (instead of songs and --name)")
    p.add_argument("--vary", action="append", default=[], choices=("TOMS", "SUB", "STABS", "FX"),
                   help="with --kits, also keep these from going to most kits, as kicks are "
                        "(repeat for several; off by default)")
    p.add_argument("--render", required=True, help="the rendered folder to pick from (only read)")
    p.add_argument("--db", help="library index of the master it was rendered from "
                                "(default: <work_dir>/library.sqlite)")
    p.add_argument("--choices", type=int, default=3, help="sounds per slot to pick from by ear (default 3)")
    p.add_argument("--hits", type=int, default=16, help="loudest hits taken from each stem of each song (default 16)")
    p.add_argument("--out", required=True, help="new or empty folder to write ARTISTS/ and kits.csv into")
    p.add_argument("--verbose", action="store_true", help="list every pick")

    p = add(e, "stems-layout", cmd_export_stems_layout,
            "lay out a stems render by kind of sound (DRUMS/BREAKS, BASS, KEYS, ...) into STEMS/, "
            "with no BPM folders (reads the render, master and stems only)", dry=True)
    p.add_argument("render", help="the stems render to lay out, from `export render --stems` (only read)")
    p.add_argument("--master", help="the stems master it was rendered from (default: [ingest] master)")
    p.add_argument("--vocals", type=int, default=2, help="loudest 4-bar vocal loops taken from each track (default 2)")
    p.add_argument("--out", required=True, help="new or empty folder to write STEMS/ and stems.csv into")

    lib = sub.add_parser("library", help="index a curated library for browsing").add_subparsers(dest="sub", required=True)
    p = add(lib, "index", cmd_library_index,
            "scan a library (read-only) into a SQLite index: path, category, duration, format, hash", dry=True)
    p.add_argument("library", help="the library folder, e.g. a Fourier master (only read)")
    p.add_argument("--db", help="the index file to create or update (default: <work_dir>/library.sqlite)")
    p.add_argument("--ratings", help="$FOURIER_HOME/ratings.json: fill each file's rating from it (only read)")
    p.add_argument("--genres", help="genres TOML (keywords per genre, genres per pack): add genre tags "
                                    "(needs the library's manifest.json)")
    p = add(lib, "ls", cmd_library_ls, "list the indexed samples: path, category, duration, channels, rating, size, tags")
    p.add_argument("--db", help="the index file (default: <work_dir>/library.sqlite)")
    p.add_argument("--tag", action="append", default=[], metavar="TAG",
                   help="only samples with this tag, whole (genre:UKG) or its value (UKG); repeat for all of several")

    d = sub.add_parser("device", help="connected devices and their sample storage").add_subparsers(dest="sub", required=True)
    add(d, "ls", cmd_device_ls, "list connected devices", dry=True)
    add(d, "info", cmd_device_info, "show the device's filesystems and free space", dry=True)
    p = add(d, "listing", cmd_device_listing, "list the sample storage to CSV (read-only)", dry=True)
    p.add_argument("--out", required=True, help="CSV to write: path,size,hash")
    p.add_argument("--root", default="/", help="device folder to list (default /)")

    p = add(d, "rmdir-empty", cmd_device_rmdir_empty,
            "remove sample-storage folders that hold no files at any depth (a folder with a file is kept)", dry=True)
    p.add_argument("folders", nargs="+", help="device folders to remove when empty, e.g. '/Pack A'")
    p.add_argument("--yes", action="store_true", help="go ahead and remove them")

    rc = sub.add_parser("recordings", help="new recordings on the device: copy to the computer, sort on the device"
                        ).add_subparsers(dest="sub", required=True)
    p = add(rc, "copy", cmd_recordings_copy,
            "copy new recordings from [recordings] device_dir into local_dir (reads the device only)", dry=True)
    p.add_argument("--if-connected", action="store_true",
                   help="exit quietly when the device isn't connected or is busy (for running on a timer)")
    p = add(rc, "sort", cmd_recordings_sort,
            "move copied recordings into [recordings] sorted_dir/<category> by a Fourier master; never deletes",
            dry=True)
    p.add_argument("--master", required=True,
                   help="a Fourier master built with [recordings] local_dir as a library folder")
    p.add_argument("--backups", help="a complete `projects backup` from the last day; needed to move")
    p.add_argument("--yes", action="store_true", help="go ahead and move them")

    pr = sub.add_parser("projects", help="project backups and the samples they use").add_subparsers(dest="sub", required=True)
    add(pr, "ls", cmd_projects_ls, "list projects on the device", dry=True)
    p = add(pr, "backup", cmd_projects_backup, "download every project, one folder per slot", dry=True)
    p.add_argument("--out", help="backup folder (default: <work_dir>/backups/<today>)")
    p.add_argument("--slots", nargs="+", help="only these slots")
    p = add(pr, "used", cmd_projects_used, "list the samples the backed-up projects use", dry=True)
    p.add_argument("--backups", required=True, help="folder of project backups")
    p.add_argument("--out", required=True, help="CSV to write: path,size,hash,projects")
    p.add_argument("--allow-partial", action="store_true",
                   help="go ahead even if the backup can't be shown to hold every project")

    p = add(sub, "plan", cmd_plan, "compare listing, project usage and an export; write upload/delete plan", dry=True)
    p.add_argument("--listing", required=True, help="CSV from `device listing`")
    p.add_argument("--used", help="CSV from `projects used` (required for any delete)")
    p.add_argument("--export", help="rendered folder to sync")
    p.add_argument("--folders", nargs="+", help="only these top-level folders of the export")
    p.add_argument("--dest", default="/", help="device folder to sync into (default /)")
    p.add_argument("--prune", action="store_true", help="delete device files in the synced folders that the export doesn't have")
    p.add_argument("--replace", help="CSV of device paths to delete once replaced (path or '+Drive path' column)")
    p.add_argument("--masters", nargs=2, metavar=("OLD", "NEW"),
                   help="the masters (or their manifest.json) the device's files and the export came from: "
                        "rename or move a device file instead of uploading it again, when both name the same sample")
    p.add_argument("--moves-from", metavar="OLD_EXPORT",
                   help="the export the device's files were synced from: a device file whose name is once in the new "
                        "export and whose old file has the same bytes is moved, not uploaded again (needs --used)")
    p.add_argument("--out", required=True, help="plan CSV to write")

    p = add(sub, "plan-edit", cmd_plan_edit,
            "turn plan rows off or back on by id (the row's number in the plan CSV)", dry=True)
    p.add_argument("plan", help="plan CSV from `plan`; rewritten in place")
    p.add_argument("--exclude", type=int, nargs="+", metavar="ID", help="upload or delete rows to skip")
    p.add_argument("--include", type=int, nargs="+", metavar="ID", help="excluded rows to turn back on")

    p = add(sub, "sync", cmd_sync, "carry out a plan on the device (resumable)", dry=True)
    p.add_argument("--plan", required=True, help="plan CSV from `plan`")
    p.add_argument("--used", help="CSV from `projects used`; every delete is checked against it again")
    p.add_argument("--log", help="log CSV (default: <plan>-log.csv); a rerun skips what it lists as done")
    p.add_argument("--yes", action="store_true", help="go ahead with the plan's deletes")
    p.add_argument("--no-delete", action="store_true", help="only upload")

    vo = sub.add_parser("volca", help="Korg Volca Sample 2: numbered slots, no folders").add_subparsers(dest="sub", required=True)
    add(vo, "ls", cmd_volca_ls, "list the Volca's filled slots and free memory")
    p = add(vo, "upload", cmd_volca_upload,
            "upload WAVs into the Volca's empty slots, lowest first; never replaces a filled slot", dry=True)
    p.add_argument("inputs", nargs="+", metavar="INPUT",
                   help="WAV files, folders of them (searched recursively), or CSVs with a 'path' column")

    add(sub, "tools", cmd_tools, "show which helper tools (elektroid-cli, fourier) are installed")

    ev = sub.add_parser("eval", help="measure category sorting against hand-labeled samples").add_subparsers(dest="sub", required=True)
    p = add(ev, "categories", cmd_eval_categories,
            "score baselines and real systems (e.g. a Fourier manifest) on a label set (reads only)", dry=True)
    p.add_argument("--labels", help="label CSV: path,category,provenance,note (default: the bundled seed set)")
    p.add_argument("--predictions", nargs="+", metavar="FILE",
                   help="a system's output: a Fourier master folder or manifest.json, or a path,category CSV")
    p.add_argument("--baselines", nargs="*", metavar="NAME",
                   help="baselines to run: majority name folder rules (default: all; none: --baselines)")
    p.add_argument("--provenance", nargs="+", help="only labels from these sources (e.g. listened rated-keep)")
    p.add_argument("--detail", help="system to break down by category (default: the last one)")
    p.add_argument("--show", type=int, default=20, help="errors to print")
    p.add_argument("--json", help="also write the full results here")
    p.add_argument("--fail-under", nargs="+", metavar="SYSTEM=ACC",
                   help="exit 1 if a system's accuracy is below this, e.g. rules=0.8 (for CI)")
    p = add(ev, "import-ratings", cmd_eval_import,
            "add labels from your Fourier ratings (ratings.json or a review CSV): Keep and Misfiled rows", dry=True)
    p.add_argument("ratings", help="$FOURIER_HOME/ratings.json, or a path,rating,category CSV")
    p.add_argument("--labels", required=True, help="label CSV to add to (created if missing)")
    p.add_argument("--root", help="the library root the rated paths start with (they're stored relative to it)")
    p.add_argument("--show", type=int, default=10, help="skipped rows to print")
    p = add(ev, "sample", cmd_eval_sample,
            "write a labeling sheet: random samples from each category of a master, category left blank", dry=True)
    p.add_argument("manifest", help="a Fourier master folder or its manifest.json (read only)")
    p.add_argument("--out", required=True, help="CSV to write; fill in category after listening")
    p.add_argument("--per-category", type=int, default=10)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--labels", help="already-labeled paths to leave out (default: the bundled seed set)")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    if not a.json_events:
        a.events = events.Events()
        return _run(a)
    with events.json_mode() as ev:
        a.events = ev
        ev.emit("start", cmd=" ".join(x for x in (a.cmd, getattr(a, "sub", None)) if x),
                dry_run=bool(getattr(a, "dry_run", False)))
        code = _run(a)
        if not a.error:
            ev.emit("result", ok=code == 0, exit=code, summary=ev.summary)
        return code


def _fail(a, code: str, msg: str, exit: int) -> int:
    _err(msg)
    a.error = code
    a.events.emit("error", code=code, msg=msg, exit=exit)
    return exit


def _run(a) -> int:
    a.error = None
    try:
        cfg = load_config(a)
        return a.fn(cfg, a) or 0
    except DeviceBusy as e:
        return _fail(a, "device_busy", f"error: {e}", 2)
    except (UserError, FileNotFoundError, ValueError) as e:
        return _fail(a, "user_error", f"error: {e}", 2)
    except (KeyboardInterrupt, StopRequested):
        return _fail(a, "stopped", "stopped. Logged work is kept; rerun to resume.", 130)
    except BrokenPipeError:          # output piped into `head` etc.
        import os
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except Exception as e:  # device errors etc.
        from sample_shepherd.sync.device import DeviceError
        if isinstance(e, DeviceError):
            return _fail(a, "device_error", f"device error: {e}", 3)
        # A bug: tell the app the run is over, then let the traceback go to stderr.
        a.error = "internal"
        a.events.emit("error", code="internal", msg=f"{type(e).__name__}: {e}", exit=1)
        raise
