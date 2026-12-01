import { runCli } from '$lib/sidecar';
import recorded from '$lib/fixtures/tools.jsonl?raw';

export const load = () => runCli('tools', recorded);
