# Check your tools with the Setup screen

Some commands need other programs: `elektroid-cli` to talk to the device and Fourier to sort
samples. The Setup screen shows whether the app can find each one, so you know what works
before you start. It only looks; it never runs `elektroid-cli`, so it can't disturb a
connected device.

![The Setup screen with one tool missing](images/setup.png)

The picture shows a recorded check where `elektroid-cli` is found and Fourier isn't.

## Check your tools

1. Open the **Setup** screen. It runs `sample-shepherd tools`
   ([`tools`](../cli/commands.md#tools)).
2. Each tool shows **found** or **Not found**, its path, Fourier's version, and the commands
   that need it (**Needed for**).
3. The header sums it up: **every tool found**, or how many are missing.

## When a tool is missing

- The commands listed under **Needed for** won't run until it's installed.
- Install it with the steps in the README's
  [Prerequisites](../../README.md#prerequisites). Our device profiles need our patched
  Fourier build: run `sample-shepherd organize install-fourier --dir <path>`, then set
  `[fourier] command` to `<path>/.venv/bin/fourier`.
- If it's installed but not found, point the config at it (`[elektroid] cli` or `[fourier] command`
  in [Configuration](../cli/configuration.md)). The [Settings screen](settings.md) shows the
  paths in use.
- Reopen the Setup screen to check again.

## Notes

- `export check`, `plan` and `projects used` need neither tool: they read files only
  (`projects used` reads backups, not the device).
- In a plain browser (`pnpm dev` in `app/`) the screen shows the recorded check.
