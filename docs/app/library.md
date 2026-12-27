# Find a sample in the Library

The Library screen lists every sample in your library folder (a Fourier master), so you can
find one, hear it and check where it sits before it goes to the sampler.

![The Library screen with the kicks folder open and one kick picked](images/library.png)

## Index the library first

The screen lists what the library index holds. The index is an SQLite file the CLI keeps with each
sample's path, length, channels, size, rating and tags. Make or refresh it after
each `organize build`:

1. Type the master's path in **Library folder**, or click **Choose** to pick it.
2. Click **Index**. The screen counts the files read so far. The library folder is only read.
3. **Stop** ends it early. The files read so far are kept, and the next **Index** goes on
   from there.

The folder is kept for next time. The command line does the same with
`sample-shepherd library index <folder>` ([commands](../cli/commands.md)).

## Narrow the list

These combine, and the count on the right says how many samples match:

- **Filter**: part of a name or path, such as `kick` or `acoustic`.
- **Category**, **Channels** (mono or stereo) and **Rating** (your keep, drop or misfiled verdict from Fourier's review).
- **Tags**: type a tag, such as `sound:808` or `genre:DEEP DUBSTEP`, and press Enter. Case doesn't
  matter, and `808` also matches `sound:808`. A sample must have every tag listed. Click a tag's × to remove it.
- **Folders** on the left: a folder shows its own samples and its subfolders'.
- The **terrain** above the table: each band is a folder, as wide as its share of the
  samples and colored by category. Click a band to show that folder; click it again to show
  all.

The table shows the first 500 matches. Filter further to see the rest.

## Hear and inspect a sample

Click a sample's name. The inspector on the right shows its folder, waveform, length,
sample rate, channels, rating, size and tags.

- **Play** or Space plays or stops it.
- Up and Down pick the sample above or below and play it, so you can walk through a folder
  by ear.
- Click a tag in the inspector to add it to the filter and find samples like it.

The waveform reads WAV files only. Play reads WAV, AIFF and FLAC.

## Notes

- In a plain browser (`pnpm dev` in `app/`) the screen shows a recorded run of 24 demo
  samples, with no Index, waveform or Play.
- Pictures on these pages come from `pnpm docs:screenshots` in `app/`, which takes them from
  the same recorded runs the app's tests use.
