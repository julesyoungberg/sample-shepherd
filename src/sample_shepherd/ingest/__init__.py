"""`ingest`: purchased tracks to stems and loops, ready for a Fourier build of their own.

Each source file runs these stages, and each stage's result is saved before the next starts,
so a rerun picks up where a crash left off (pipeline.py):

  identify   tags, then Chromaprint/AcoustID, then Discogs (identify.py)
  analyze    BPM, key and loudness (analyze.py)
  split      Demucs, here or on a Modal GPU (split.py)
  slice      4- and 8-bar loops on the beat grid, silent ones dropped (slicing.py)
  file       <stems_dir>/<genre>/<Artist - Title [BPM Key]>/ with tags and meta.json

The heavy libraries live in the optional `[ingest]` extra and are only imported by the real
tools (pipeline.real_tools), so the rest of the CLI and the tests don't need them.
"""
