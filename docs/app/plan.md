# Plan a sync with the Plan screen

A plan is the list of what a sync would do on the device: each file to upload, and each
file it leaves alone, with the reason. The Plan screen makes one from an export folder and
the device's listing, and lets you turn single rows off before you sync. Nothing touches the
device.

![The Plan screen with a plan's flow and rows](images/plan.png)

The picture shows a recorded plan made on the command line with `--prune`, so it has deletes
and kept files. A plan made on this screen only has uploads and files already on the device.

## Make a plan

1. Open the **Device** screen first. It reads the device and saves its listing, which the plan
   compares with.
2. Type the **Export folder**, or click **Choose** in the desktop window to pick it: the render
   you checked on the [Export check](export.md) screen, such as
   `~/sample-shepherd/renders/digitakt`.
3. Click **Make plan**. Both fields are kept for next time.

The Plan screen plans uploads only: a file in the export whose device path (folder plus name,
no extension) isn't on the device is uploaded, and one that is stays as it is. It never plans
a delete or a rename. For those, make the plan on the command line: deletes need `--prune` or
`--replace`, renames need `--masters`, and both need `--used`
([how `plan` decides](../cli/commands.md#how-plan-decides)). The **Used samples
CSV** field (from `sample-shepherd projects used`) is optional and changes nothing in an
upload-only plan.

A new plan starts a new sync log, so the Sync screen doesn't skip any of its uploads.

## Read the plan

- The header sums it up: files and size to upload, into how many folders, what's deleted and
  excluded, and about how long the transfer takes.
- The flow has a band per action, as wide as its bytes: **Export to device** (`upload`,
  `excluded-upload`, `skip-exists`) and **On the device** (`rename`, `excluded-rename`,
  `delete`, `excluded-delete`, `keep-used`, `keep-protected`). Click a band to show only its rows; click it again to show all.
- Each row has an id, the action, the device path, the size and the reason. Hover a row that comes
  from the export (an upload, rename or `skip-exists`) to see its export file.
- **See it on the Device screen** marks this plan's files on the +Drive map.

## Turn rows off

Untick **Sync** on an `upload` row to leave it out: it becomes `excluded-upload` and the sync
skips it. Tick it again to put it back. Each click rewrites the plan file (`plan-edit`), and
the rows and header follow. If an edit fails, the error shows and the row stays as it was.
Only rows the plan chose can be turned off, so editing can drop work but never add it.

When the plan looks right, run it from the Sync screen.

## Notes

- In a plain browser (`pnpm dev` in `app/`) Make plan shows a recorded plan, made on the
  command line with deletes, whatever folder you type. Ticking a box there changes nothing.
