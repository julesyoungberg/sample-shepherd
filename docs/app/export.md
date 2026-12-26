# Check a render with Export check

A render is the copy of the master that `export render` writes in one device's format. A
profile sets its folder depth, files per folder, sample rate and bit depth.
The Export check screen reads a render and lists anything that device would refuse or hide,
before you upload it.

![The Export check screen listing a render's issues](images/export.png)

## Check a render

1. Render the master on the command line first, for example
   `sample-shepherd export render digitakt_2_50_4 --out ~/sample-shepherd/renders/digitakt`
   ([getting started](../cli/getting-started.md#2-export-render-the-master-for-each-target)).
2. Type the **Render folder**, or click **Choose** in the desktop window to pick it.
3. Type the **Profile** the render was made with, such as `digitakt_2_50_4`.
   `sample-shepherd export profiles` lists them.
4. Click **Check**. Nothing is written. Both fields are kept for next time, so after a fix you
   only click Check again.

## Read the result

The header shows how many files and folders the render has and how many issues it found.
Each issue is one row: the file or folder, and what's wrong with it.

- **N files, profile allows M**: the folder has more files than the device shows in one folder.
- **N folder levels, profile allows M**: the folder is nested deeper than the device goes.
- **Sample rate or bit depth**: the file isn't in the format the profile wants.
- **Name is N characters; the device keeps 32**: the device cuts the name. This check runs
  for Elektron profiles (Digitakt, Analog Rytm, Model:Samples), whose limit is 32 characters
  whatever the profile says.
- **Same first 32 characters as NAME**: two files in one folder would show the same name on
  the device.
- **Not a readable WAV**: the file is broken or isn't a WAV.

What to do:

- Folder size, depth, sample rate or bit depth: the render is out of date or was made with
  another profile. Render again with the right one and check again.
- Long or clashing names: rename the source file in the master's sources and build again, or
  rename the file in the render. Fourier doesn't shorten names.
- A broken WAV: replace or remove the source file. Rendering again copies the same broken file.

"No issues" means the device takes the render as it is.

The command line does the same with `sample-shepherd export check RENDER --profile P`
([commands](../cli/commands.md#export)).

## Notes

- In a plain browser (`pnpm dev` in `app/`) Check shows a recorded check of a Digitakt render
  with 9 issues, whatever folder you type.
