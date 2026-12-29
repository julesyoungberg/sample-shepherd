# Send a plan to the device with the Sync screen

The Sync screen carries out the plan you made on the [Plan screen](plan.md): it uploads each
file the plan uploads and shows how far it got. It's the only screen that writes to the
device. It runs the plan as it is, so check the plan first; the plan is the dry run.

![The Sync screen with a stopped run](images/sync.png)

The picture shows a recorded run stopped after 5 of its 12 uploads.

## Run a sync

1. Make a plan on the [Plan screen](plan.md). With no plan yet, the Sync screen says so and
   links there.
2. Connect the device over USB and close Elektroid, or anything else using it.
3. Open the **Sync** screen and click **Sync**. It runs `sample-shepherd sync --plan` on the
   plan the Plan screen last made, skipping the rows you turned off there.
4. The bar fills as files go up. Under it: files sent of the total, bytes sent and about how
   long is left. You can leave the screen while it runs; the run and its **Stop** button are
   still there when you come back.
5. When it ends, the screen lists what happened: files uploaded, deleted, already on the
   device, deletes refused, failed, and done in an earlier run, then the path of the log.

Uploads never overwrite: a file whose name is already in its device folder is skipped.

## Stop and resume

- Click **Stop**. The file being sent finishes first, so stopping can take as long as one
  transfer (a minute of 24-bit stereo takes about 4 minutes).
- If the CLI hasn't stopped within 5 minutes, the app ends it and says so. The file in
  flight still finishes on the device.
- Click **Sync again** to resume. Each step is logged, so files already sent are skipped.
  Making a new plan starts a new log.

## Deletes

When the plan deletes files, the screen asks you to type their number before you sync. Type
it to delete them too; leave it empty to only upload. Deletes run last, only after every
upload worked, and the CLI checks each one again against the **Used samples CSV** from the
Plan screen, so it never deletes a sample a project uses.

The Plan screen plans uploads only, so in the desktop window this question doesn't come up
yet. For deletes and renames, plan and sync on the command line
([`sync`](../cli/commands.md#sync)).

## Notes

- If the device isn't found, or another command holds it, the CLI's error shows in red.
- In a plain browser (`pnpm dev` in `app/`) the screen shows the recorded stopped run and has
  no **Sync** button, since there is no device to send to.
