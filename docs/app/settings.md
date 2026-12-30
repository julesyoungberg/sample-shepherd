# Pick a look and see your paths with the Settings screen

The Settings screen sets the app's look and shows the paths the CLI uses, read from your
config file. It doesn't change the config.

![The Settings screen](images/settings.png)

The picture shows a recorded config.

## Pick a look

Under **Look**, click **Console** (dark, the default) or **Paper** (light). The app switches
at once and keeps your pick the next time it opens.

## See your paths

Under **Paths**, the screen runs `sample-shepherd config show`
([`config`](../cli/commands.md#config)) and lists:

- **Work folder**: where backups go when a command isn't given a path.
- **elektroid-cli** and **Fourier**: the commands it runs for the device and for sorting.
- **Profile folders**: where your own device profiles live, besides the bundled ones.
- **Never deleted on the device**: device folders `plan` never deletes from.

To change a path, edit the config file the screen names, then reopen Settings. With no
config file yet, the screen shows the defaults; `sample-shepherd config init` writes a file
to edit. Every setting is described in [Configuration](../cli/configuration.md).

## Keyboard shortcuts

The last section lists the app's shortcuts. Today they're all on the Library screen:

- **Space**: play or stop the selected sample.
- **Up** and **Down**: select the sample above or below and play it.
