# Sort the library with Organize

The Organize screen runs Fourier to sort your source folders into a master (the sorted
library folder Fourier writes), then shows what a build moved.

![The Organize screen after a dry run and a comparison](images/organize.png)

## Build the master

1. Tick **Ingested loops** to build the stems and loops `ingest` wrote into their own master
   instead of the main library. Leave it off for the source folders in your config.
2. Click **Dry run**. Fourier's output shows what the build would write. Nothing is written.
3. Click **Build**. It stays off until a dry run of the same kind (with or without Ingested
   loops) finished without errors.

A build can take a long time. **Stop** is safe: the master only changes at the end of a
build, and the next build finishes one that stopped while replacing it. Leaving the screen
doesn't stop a build, and the buttons stay off until it ends.

If Fourier isn't found, run `sample-shepherd organize doctor` to see why.

## See what a build changed

The comparison reads each master's `manifest.json`, so keep a copy of the old master's
manifest (or the whole folder) from before the build.

1. Type or **Choose** the **Old master** and the **New master**. Both are kept for next time.
2. Click **Compare**. Nothing is written.

The screen shows:

- The counts: samples moved (another category or file name), added, removed and unchanged.
- **Samples per category** before and after. Categories whose count changed are highlighted.
- **Changes**: each sample that moved, was added or was removed, with its path in each master.
  Click a path under **After** to open that sample in the [Library](library.md). That works
  when the Library indexes the new master.

The command line does the same with `sample-shepherd organize build` and
`sample-shepherd organize diff OLD NEW` ([commands](../cli/commands.md)).

## Notes

- In a plain browser (`pnpm dev` in `app/`) the screen shows a recorded dry run and
  comparison, and Build doesn't write anything.
