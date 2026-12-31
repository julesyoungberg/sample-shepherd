# New recordings from the device

Samples you record or resample on the Digitakt land in one folder on the +Drive. Two commands
look after them:

- `recordings copy` copies each new recording to your computer. It only reads the device, so
  it's safe to run on a timer.
- `recordings sort` moves the copied recordings on the device into category folders, using the
  categories a Fourier build gave the copies. It needs `--yes`.

## Set up

Add a `[recordings]` section to your config ([all settings](configuration.md)):

```toml
[recordings]
device_dir = "/recorded"                     # where the device saves new recordings
local_dir = "~/Music/Digitakt Recordings"    # where the copies go
sorted_dir = "/RECORDINGS"                   # where `sort` moves them on the device (the default)
```

- `device_dir` is the folder the device saves recordings to. Check it with
  `sample-shepherd device ls` and `device listing`. It can't be the root (`/`), because
  everything on the +Drive would count as a recording, and it can't be inside `sorted_dir`.
- `local_dir` is an ordinary folder. Add it to your Fourier config as a library folder, so
  the next `organize build` sorts the recordings with everything else.

## Copy

```sh
sample-shepherd recordings copy --dry-run   # what's new
sample-shepherd recordings copy
```

- The dry run gives the count, total size and a time estimate.
- Each recording becomes `<local_dir>/<name>.wav`. If that name is taken (the device reuses a
  name once the first recording has moved away), it becomes `<name> <hash>.wav`.
- `<local_dir>/recordings.csv` lists every copy: device path, the device's content hash, size,
  file and when it was copied. A recording is copied once, by its hash and size, even after it
  moves.
- A recording the device lists without a content hash is skipped and counted.
- Each download goes into a fresh hidden folder first and is renamed into place, so a stopped
  copy never leaves half a file under a real name.

### Copying when you plug in

`--if-connected` exits quietly when the device isn't connected or another sample-shepherd
command is using it, so `copy` can run every minute. On a Mac, a launchd agent does that.
Save this as `~/Library/LaunchAgents/com.lightlands.sampleshepherd.recordings.plist`, with the
path to your `sample-shepherd`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.lightlands.sampleshepherd.recordings</string>
  <key>ProgramArguments</key>
  <array>
    <string>/path/to/sample-shepherd</string>
    <string>recordings</string><string>copy</string><string>--if-connected</string>
  </array>
  <key>StartInterval</key><integer>60</integer>
  <key>StandardOutPath</key><string>/tmp/sample-shepherd-recordings.log</string>
  <key>StandardErrorPath</key><string>/tmp/sample-shepherd-recordings.log</string>
</dict>
</plist>
```

Then `launchctl load ~/Library/LaunchAgents/com.lightlands.sampleshepherd.recordings.plist`.
`launchctl unload` with the same path stops it.

The lock only sees sample-shepherd. Elektron Transfer or the Elektroid app talking to the
device at the same moment could spoil a transfer, so unload the agent while you use them.

## Sort

```sh
sample-shepherd recordings sort --master ~/sample-work/master --dry-run
sample-shepherd projects backup --out ~/sample-work/backups/today
sample-shepherd recordings sort --master ~/sample-work/master --yes --backups ~/sample-work/backups/today
```

- `--yes` also needs `--backups DIR`: a complete `projects backup` (every slot, nothing
  half-downloaded) made in the last day. `sort` refuses to move anything without one.

- `--master` is a Fourier master built with `local_dir` as a library folder. Each recording
  still in `device_dir` is looked up there by its copy, and moves under the same name to
  `<sorted_dir>/<CATEGORY>/<folders>/`, for example `/RECORDINGS/KICKS/punchy/SAMPLE 12`.
- A recording stays where it is, with the reason printed, when it hasn't been copied yet, when
  the master didn't take it (Fourier curates, and leaves out loops over its length limit), or
  when a file with its name is already at the target.
- `sort` only makes folders and moves files. It never uploads, renames or deletes.

### Projects that use a recording

The Digitakt finds a project's samples by their content, not their folder, so a moved sample
should still load. That comes from other users' reports, not from Elektron. Deleting a sample
does break the projects that use it, which is why `sort` never deletes and wants a fresh
backup. After a sort, open a project that uses a moved recording to check it.
