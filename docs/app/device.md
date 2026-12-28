# See what's on the +Drive with the Device screen

The +Drive is the device's sample storage. The Device screen reads it and draws a map: one
bar per top-level folder, one cell per sample, so you can see what takes the space before
you plan a sync. It only reads the device; it never changes anything on it.

![The Device screen with a +Drive map](images/device.png)

The picture shows a recorded listing, with the marks of a recorded plan made on the command
line with `--prune`.

## Read the +Drive

1. Connect the device over USB and close Elektroid, or anything else using it.
2. Open the **Device** screen. It runs `sample-shepherd device listing`, then
   `sample-shepherd device info`, one after the other, since the device only takes one
   command at a time.
3. While it reads, the screen counts folders read and bytes listed so far. Click **Stop** to
   end the listing; the CLI gets 10 seconds to stop before it's ended.

The listing is saved in the app's data folder. The [Plan screen](plan.md) compares an export
with that saved listing, so open this screen before you make a plan.

## Read the map

- The header shows how many files the +Drive holds and their size, then the space used,
  the drive's size and what's free.
- The thin strip under it is the whole drive: each folder's share, then free space as an
  empty band. Hover a folder's band for its name and size.
- Below, each folder gets a bar as long as its bytes compared with the largest folder. Each
  cell in a bar is one sample, as wide as its bytes. A bar takes the color of its folder's
  category (`01_KICKS` is kicks); a folder that isn't a category, such as `recorded`, is grey.
  Hover a cell for its path and size.
- A cell with an outline is a sample a project uses (`keep-used` in the plan). A hatched
  cell is one the plan deletes (`delete`).

The marks come from the last plan made on the Plan screen since the app opened. That screen
plans uploads only, so in the desktop window the map shows no marks yet. The app can't open a
plan made on the command line; the picture's marks come from the recorded plan a plain
browser shows.

## Notes

- If the device isn't found, or another command holds it, the error shows in red under the
  header.
- In a plain browser (`pnpm dev` in `app/`) the screen shows a recorded listing of 12 files
  on a 4 MiB drive, whatever is connected. Make a plan first to see its marks.
