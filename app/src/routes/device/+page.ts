import { runCli } from '$lib/sidecar';
import listing from '$lib/fixtures/device-listing.jsonl?raw';
import info from '$lib/fixtures/device-info.jsonl?raw';

export const load = async () => {
  // One after the other: the CLI holds a device lock, so a second command started meanwhile is refused.
  // shortcut: the screen shows nothing until both finish, which on a full drive is minutes; stream progress events (run_cli in docs/desktop-app-plan.md) when that bites.
  const l = await runCli('device_listing', listing);
  const i = await runCli('device_info', info);
  return { listing: l.text, info: i.text, errors: [l.error, i.error].filter((e) => e !== null) };
};
