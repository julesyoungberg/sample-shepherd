import { runCli } from '$lib/sidecar';
import recorded from '$lib/fixtures/config-show.jsonl?raw';

export const load = () => runCli('config_show', recorded);
