# sample-shepherd documentation

Start with the [README](../README.md): what sample-shepherd is, the safety rules, and how to
install it. These pages go further.

## Using the command line

1. [Getting started](cli/getting-started.md): from sample packs to a synced Digitakt II, one
   step at a time.
2. [Configuration](cli/configuration.md): the config file, where it's looked up, and every
   setting.
3. [Commands](cli/commands.md): what each command is for, what it reads and writes, and how
   it keeps your device and projects safe.
4. [Ingesting purchased tracks](cli/ingest.md): bought tracks to stems and loops on the
   Digitakt, under their own top-level folder.
5. [New recordings from the device](cli/recordings.md): copy what you record on the Digitakt
   to the computer, then sort it into category folders on the device.
6. [Command reference](cli/reference.md): every command and flag, generated from the code.

## Desktop app

In progress; the plan is in [desktop-app-plan.md](desktop-app-plan.md). The frontend and its
style sheet page are in `app/` ([app/README.md](../app/README.md)). Guides go in `docs/app/`,
one page per task, with screenshots in `docs/app/images/` from `pnpm docs:screenshots`.

1. [Find a sample in the Library](app/library.md): index a master, filter, and audition samples.
2. [Sort the library with Organize](app/organize.md): build the master with Fourier and see what a build changed.
3. [Check a render with Export check](app/export.md): find what a device would refuse or hide before you upload.
4. [Plan a sync with the Plan screen](app/plan.md): see what a sync would upload and turn single files off.
5. [See what's on the +Drive with the Device screen](app/device.md): map each folder and sample by size before you plan.
6. [Send a plan to the device with the Sync screen](app/sync.md): upload what the plan lists, stop and resume.
7. [Check your tools with the Setup screen](app/setup.md): see whether `elektroid-cli` and Fourier are found.
8. [Pick a look and see your paths with the Settings screen](app/settings.md): switch theme and read the config in use.

## Plans

- [Roadmap](roadmap.md): what's planned next, including the landing page in `site/`
  and publishing.
- [Releasing to PyPI](releasing.md): build, check and publish the package.

## Extending it

- [Adding a device profile](adding-a-profile.md): render for a sampler or layout we don't ship.
- [Adding a device family](adding-a-device.md): sync to something other than Elektron.
- [Our patches to Fourier](fourier-patches.md): what each does and whether it can go upstream.

## Next device session

- [Device session 1 checklist](device-session-1-checklist.md): the steps for the first
  hands-on sync with the Digitakt II.

## Background

How the first library was built, and the research behind the design. Useful for history,
not needed to use the tool.

- [Fourier and Elektroid research](research-fourier-elektroid.md)
- [history/](history/): working notes, phase reports and plans from the first library
  build. Start with [the working notes](history/working-notes.md).
