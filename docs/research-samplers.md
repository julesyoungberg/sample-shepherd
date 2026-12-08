# Exporting to more sampler hardware

Which samplers sample-shepherd could export to, and how samples get onto each (researched
December 2026). Facts marked *unverified* come from retailer pages or forums, not a manual;
TE's own guides weren't read.

## What the TE "riddim" is

- **EP-40 riddim** (Teenage Engineering, Nov 2025): a reggae/dub version of the EP-133 K.O. II.
  Same hardware, different OS and sounds, plus a "Supertone" synth and a Loop sound mode.
- Sold with or beside the **EP-2350 ting**, a handheld mic with effects. Not a sampler target.
- Limits: **999 sample slots, 128 MB** shared with the factory sounds (retailers). Native rate
  is **46,875 Hz, 16-bit**, mono or stereo (community tools). Stereo uses twice the memory.
- Transfer: TE's **EP Sample Tool** (a web app over USB MIDI). No disk mode, no folders: a
  sample lives in a numbered slot, like the Volca Sample.
- Community tools that talk to it directly (all MIT, reverse-engineered, unofficial):
  - [kmorrill/ep-series-sysex](https://github.com/kmorrill/ep-series-sysex): Python, tested on
    **both EP-133 and EP-40** (OS 2.5.1). `sound_tool.py` lists, uploads, downloads, deletes
    slots. Overwriting a used slot needs an explicit acknowledgement. Young (3 commits).
  - [icherniukh/ep133-krate](https://github.com/icherniukh/ep133-krate): Python CLI + TUI
    (`ls`, `put`, `rm`, ...). EP-133 only as far as it says.
  - [yggi/ep133-sysex](https://github.com/yggi/ep133-sysex): TypeScript library.

## Top samplers by how samples get onto them

| Group | Devices | How we'd support it |
|---|---|---|
| Elektroid (+Drive, USB) | Digitakt I/II, Analog Rytm, Model:Samples, Volca Sample 2 | Already built (Digitakt sync, `volca upload`). Rytm and Model:Samples need only a profile. |
| Card or USB disk with folders | Akai MPC (One, Live, Key), Octatrack (CF card, `AUDIO/`), Polyend Tracker (FAT32 SD, 44.1 kHz/16-bit, splits folders over 100 files), Synthstrom Deluge, 1010music Blackbox, Dirtywave M8, TE OP-1 field and OP-XY (USB disk, 20 s per sample) | A Fourier profile YAML each, then copy the render folder. Fourier already ships `m8_tracker` and `generic_sd_card`. |
| Slots over MIDI SysEx | **EP-40 riddim**, EP-133 K.O. II | New: a profile for the render, plus an upload command that fills empty slots (the Volca pattern). |
| Vendor app only | Roland SP-404MKII (SD import or its app), Ableton Move (Move Manager, 800 MB of samples per Set) | Export a ready folder; the user imports it with the vendor's app. |

## Picking samples for a small device

- A Fourier profile sets the format: `audio.sample_rate`, `channels: mono`,
  `max_duration_s`. Its `storage_mb` only makes the render warn when it's bigger.
- The `ep_40_riddim` profile: 46,875 Hz, 16-bit, mono, `storage_mb` 64 (leaving the factory
  sounds and room to sample).
- `fourier render --max-mb` cuts the render in path order, so it fills the first categories
  and drops the last ones. A small device needs its own pick instead: for example, take
  samples from each category in turn until the free slots or memory run out.
- One sample per slot means no folders. The EP groups slots by kind (kicks, snares, hats, ...)
  in its factory layout (*unverified* ranges), so the upload could place each category in its
  slot range.

## Sources

- [MusicRadar: EP-40 riddim launch](https://www.musicradar.com/music-tech/teenage-engineering-launches-ep-40-riddim-a-spin-on-its-ep-133-sampler-deeply-inspired-by-reggae-dancehall-and-sound-system-culture)
- [MusicTech: riddim and ting](https://musictech.com/news/gear/teenage-engineering-riddim-sampler-ting-microphone)
- [Reverb: EP-40 specs](https://reverb.com/en-pl/p/teenage-engineering-ep-40-riddim-sampler), [Guitar Center: EP Sample Tool import](https://www.guitarcenter.com/teenage-engineering/EP-40-riddim-Supertone-Original-Layering-Machine-1500000467630.gc)
- [Thomann: EP-133 128 MB, 999 slots](https://www.thomannmusic.com/teenage_engineering_ep_133_ko_ii_128mb.htm)
- [TE OP-XY sample guide (20 s limit)](https://teenage.engineering/guides/op-xy/sample)
- [Ableton Move release notes (800 MB per Set)](https://www.ableton.com/en/release-notes/move-1/)
- [Polyend: SD card format](https://backstage.polyend.com/t/what-capacity-sd-cards-can-be-used-and-whats-the-file-partition-format-used/277)
- Fourier 0.2.0 profile loader and bundled profiles (`fourier/_config/devices/`)
