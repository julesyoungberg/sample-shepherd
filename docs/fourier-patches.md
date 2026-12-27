# Our patches to Fourier Samples

sample-shepherd's `organize` layer is [Fourier Samples](https://github.com/bvk7787/fourier-samples)
(Apache-2.0), run as the separate `fourier` command. Fourier has no Python API or plugin hook
for curation rules, so our changes to it are kept as `git format-patch` files in
[config/patches](../config/patches), not as a fork or vendored copy.

- **Base:** `bvk7787/fourier-samples` at `131ee62` (v0.1.2, still upstream `main` on 2026-11-07).
- **Branch name used locally:** `local/adaptive-folders`.
- **All 19 apply cleanly** to the base with `git am`, and Fourier's own suite passes (checked 2026-12-27).

## Install the patched build

```bash
sample-shepherd organize install-fourier --dir ~/opt/fourier-samples --dry-run   # shows the steps
sample-shepherd organize install-fourier --dir ~/opt/fourier-samples
```

That clones the base, creates the branch, runs `git am` on the patches (git needs your
`user.name` and `user.email`), and `uv sync --frozen --extra clap` into `<dir>/.venv`. Then set
`[fourier] command = "~/opt/fourier-samples/.venv/bin/fourier"` in your config.

Stock Fourier from PyPI (`pip install 'sample-shepherd[organize]'`) works for Fourier's own
profiles, but rejects our overlay (`unknown tunable 'FOLDER_ADAPTIVE'`) and has no
three-level folders, so our `*_3` profiles need the patched build.

## Refresh the patches

After changing the local branch, or rebasing it onto a newer upstream:

```bash
cd <fourier checkout>
git rebase <new upstream commit> local/adaptive-folders      # only when moving the base
.venv/bin/python -m pytest -n auto -q                         # Fourier's own suite
git format-patch -o <sample-shepherd>/config/patches <base>..local/adaptive-folders
```

Then update the base commit here and in `src/sample_shepherd/organize/fourier.py`
(`FOURIER_BASE`).

## What each patch does

| Patch | What | Our config needs it? | Fit for upstream |
|---|---|---|---|
| 0001 | A vendor's `SD_` name prefix ("SD_Falcon_Kick") is a prefix, not "snare drum" | Changes classification of such packs | Generic. Good candidate |
| 0002 | Lets `SD_<word>` names through the KICKS name filter | With 0001 | Same |
| 0003 | The folder overrules an `SD_` name only when the name names no drum | With 0001 | Same |
| 0004 | Adaptive folder counts (`FOLDER_ADAPTIVE`, `DIR_CAPS`) and a third folder level (`folder_depth: 3`, groups from `FOLDER_GROUPS`) | **Yes:** `config/overlay.yaml` and the `*_3` profiles | Largest (~1.7k lines). Needs an issue and the maintainer's go-ahead first |
| 0005 | A one-tempo family name ("140bpm-clean") counts as its tempo for groups | Changes output | Generic |
| 0006 | Groups FX foley folders by the material in their name | Changes output | Generic |
| 0007 | Keeps a phrase's drum word out of a tonal folder's name (fixes a verify failure) | Changes output | Generic |
| 0008 | Finer groups: foley by its files' names, closed hats by folder words | Changes output | Generic |
| 0009 | Section folders above the categories at four levels (`CATEGORY_SECTIONS`: DRUMS, LOOPS, TONAL, VOX, FX) | **Yes:** the `*_4` profiles | Generic; builds on 0004 |
| 0010 | Nested groups: a group named `electronic/punchy` is two folders when the profile has the levels (else `electronic-punchy`); an `any` rule ends a category's rules; a family folder under a group drops the words the group already says (`808-tonal-long-tail` under `808` is `tonal-long-tail`) | **Yes:** the `*_5` profiles, and 0011 | Generic; builds on 0004 |
| 0011 | Drum groups: kind first (808, machine, breaks-lofi, rim), then character under `electronic/`; closed hats under `closed/`; PERC as instruments (hand-drums, shakers, blocks-claves, bells-cowbells, electronic). Shakers and tambourines are PERC only, snaps CLAPS only | Changes output | Our taste, not upstream |
| 0012 | Ordered favor: with several `sources.favor` patterns, a file gets the nudge of the first one it matches, full for the first and 1/n less for each place after (`FAVORED_ORDER`). One pattern works as before | Only with a `favor` list | Generic. Small, good candidate |
| 0013 | Adaptive folders split by the files the budget gives a group, not its pool, and the largest folders give way when floors add up to more than the budget. Fixes verify failures (over budget, too many folders) with a `size` budget far under the pool ([#66](https://github.com/julesyoungberg/sample-shepherd/issues/66)) | **Yes:** with 0004, under a `size` budget | Fix to 0004; goes up with it |
| 0014 | Note and key tags: in `NAME_NOTE_CATS` a file whose name names no note, chord or key gets one at its end ("Kick_Deep_03_F#", "Bass_Loop_124_Dm"). A one-shot's is the note it plays once retuned, else a steady pYIN pitch that agrees with any root it has (a root alone never tags; a noisy snare gets none); a loop's only the key its pack states. A middle cut to the name limit keeps it, and a clash's `_2` goes before it | **Yes:** `config/overlay.yaml` | Generic, off by default. Good candidate |
| 0015 | `fourier search --json` prints a JSON line per query (`{query, results: [{path, sim}]}`), and with `--json`, `--like-file` can be given more than once: one run, the CLAP model loaded once | **Yes:** `export song-kits` | Generic. Small, good candidate |
| 0016 | Loop tempo in names: in `NAME_NOTE_CATS` a loop whose name has no tempo-like number gets its whole BPM, the tempo it is filed at (folded), before its key ("Bass_Loop_03_124_Dm"). Not with `names = "keep"`, which adds its own | **Yes:** `config/overlay.yaml` (DRUMLOOPS, PHRASES) | Builds on 0014 |
| 0017 | Under a group, a family folder also drops its category's name and its one label (VOX: "vocal"), singular and plural alike (`vocal-chop-short` under `VOX/chops` is `short`, `lead-bright` under `SYNTH/lead` is `bright`). A hyphenated trait goes only whole, so `long-tail` never becomes `tail` | Changes output, with 0010 | Generic; fix to 0010 |
| 0018 | Loops by sound, not tempo: `LOOP_TEMPO_LEAD` off leaves the tempo out of loop folder names (`bass-acid-bassline`, not `bass-120-140bpm-acid-bassline`); DRUMLOOPS families with no tempo in their names group by style (percussion, electronic, breaks, live) | **Yes:** `config/overlay.yaml` (with one wide tempo band, so file names keep each loop's BPM) | Generic, off by default |
| 0019 | At four levels, a category named like its section goes straight in the section folder: `VOX/chops/...` and `FX/impacts/...`, not `VOX/19_VOX/...` and `FX/17_FX/...`. Other categories in that section stay numbered beside its folders (`FX/18_BLIPS`) | **Yes:** the `*_4` and `*_5` profiles | Generic; builds on 0009 |

## Offering them upstream

Not done yet. Fourier's CONTRIBUTING asks for an
issue and a maintainer's go-ahead before a PR, tests with invented names (Acme, Northwind)
rather than real pack sample names (0001–0003's tests use names like `SD_Falcon_Kick`, so
rename those first), the synthetic golden re-run (`tests/golden/synthetic_build.py --check`),
and a `config/tunables.yaml` entry for each new tunable. A sensible order: 0001–0003 as one
small issue, then 0007, then 0004 with a design discussion.
